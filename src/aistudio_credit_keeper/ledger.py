import json
import os
import re
import tempfile
from calendar import monthrange
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path


PLAN_AMOUNTS = {"pro": "10", "ultra-5x": "40", "ultra-20x": "100", "custom": None}
CENT = Decimal("0.01")


def ledger_path(data_dir=None):
    directory = data_dir or os.environ.get("AISTUDIO_CREDIT_KEEPER_DIR")
    if directory:
        return Path(directory).expanduser() / "ledger.json"
    return Path.home() / ".config" / "aistudio-credit-keeper" / "ledger.json"


def parse_amount(value):
    try:
        amount = Decimal(str(value))
        if amount.is_finite() and amount > 0 and amount == amount.quantize(CENT):
            return amount.quantize(CENT)
    except InvalidOperation:
        pass
    raise ValueError("Amount must be a positive USD value with at most two decimal places.")


def parse_date(value):
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    raise ValueError("Date must be a valid YYYY-MM-DD.")


def parse_month(value):
    try:
        return parse_date(value + "-01")
    except ValueError:
        raise ValueError("Month must be a valid YYYY-MM.") from None


def expiry_date(issued_on):
    next_year = issued_on.year + 1
    if next_year > date.max.year:
        raise ValueError("Issuance year is too late to calculate expiration.")
    day = min(issued_on.day, monthrange(next_year, issued_on.month)[1])
    return issued_on.replace(year=next_year, day=day)


@dataclass(frozen=True)
class Config:
    plan: str
    amount: Decimal
    renewal_day: int = 1
    expiring_days: int = 30

    @classmethod
    def for_plan(cls, plan, amount=None, renewal_day=1, expiring_days=30):
        if plan not in PLAN_AMOUNTS:
            raise ValueError("Unknown plan.")
        if type(renewal_day) is not int or not 1 <= renewal_day <= 31:
            raise ValueError("Renewal day must be between 1 and 31.")
        if type(expiring_days) is not int or expiring_days < 0:
            raise ValueError("Expiring days must be a non-negative integer.")
        return cls(plan, parse_amount(PLAN_AMOUNTS[plan] if amount is None else amount),
                   renewal_day, expiring_days)


@dataclass(frozen=True)
class Claim:
    month: str
    issued_on: date
    amount: Decimal
    note: str = ""

    @property
    def expires_on(self):
        return expiry_date(self.issued_on)

    def state(self, today, expiring_days):
        days_left = (self.expires_on - today).days
        if days_left <= 0:
            return "expired"
        if days_left <= expiring_days:
            return "expiring-soon"
        return "active"

    def as_row(self, today, expiring_days):
        return {
            "month": self.month, "issued_on": self.issued_on.isoformat(),
            "expires_on": self.expires_on.isoformat(), "amount": format(self.amount, ".2f"),
            "days_left": (self.expires_on - today).days,
            "status": self.state(today, expiring_days), "note": self.note,
        }


@contextmanager
def _write_lock(path):
    path.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
    # Reuse one lock file. Locking the replaced ledger inode would race with later readers.
    with path.with_name(".ledger.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        yield


@dataclass
class Ledger:
    config: Config
    claims: list[Claim] = field(default_factory=list)

    @classmethod
    def load(cls, path):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["version"] != 1:
                raise ValueError("Unsupported ledger version.")
            config = Config.for_plan(**data["config"])
            claims = []
            months = set()
            for row in data["claims"]:
                month = row["month"]
                parse_month(month)
                issued = parse_date(row["issued_on"])
                expiry_date(issued)
                note = row.get("note", "")
                if month in months or not isinstance(note, str):
                    raise ValueError("Duplicate month or invalid note.")
                months.add(month)
                claims.append(Claim(month, issued, parse_amount(row["amount"]), note))
            return cls(config, claims)
        except (KeyError, TypeError, ValueError, AttributeError):
            raise ValueError("Invalid ledger data. Restore a readable ledger before writing.") from None

    @classmethod
    def initialize(cls, path, config):
        with _write_lock(path):
            try:
                claims = cls.load(path).claims
            except FileNotFoundError:
                claims = []
            cls(config, claims)._save(path)

    @classmethod
    def record(cls, path, month, issued_on, amount=None, note=""):
        parse_month(month)
        expiry_date(issued_on)
        path.stat()  # Fail before creating the lock file if the ledger is missing.
        with _write_lock(path):
            ledger = cls.load(path)
            if any(claim.month == month for claim in ledger.claims):
                raise ValueError(f"A claim for {month} is already recorded.")
            claim = Claim(month, issued_on, ledger.config.amount if amount is None else parse_amount(amount), note)
            ledger.claims.append(claim)
            ledger._save(path)
            return claim

    def _save(self, path):
        payload = {
            "version": 1,
            "config": {
                "plan": self.config.plan, "amount": format(self.config.amount, ".2f"),
                "renewal_day": self.config.renewal_day, "expiring_days": self.config.expiring_days,
            },
            "claims": [
                {"month": claim.month, "issued_on": claim.issued_on.isoformat(),
                 "amount": format(claim.amount, ".2f"), "note": claim.note}
                for claim in self.claims
            ],
        }
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=path.parent, prefix=".ledger-", delete=False
            ) as output:
                temporary = Path(output.name)
                json.dump(payload, output, ensure_ascii=False, indent=2)
                output.write("\n")
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def rows(self, today, active_only=False):
        claims = sorted(self.claims, key=lambda claim: claim.month)
        return [
            claim.as_row(today, self.config.expiring_days)
            for claim in claims
            if not active_only or claim.issued_on <= today < claim.expires_on
        ]

    def summary(self, month, today):
        start = parse_month(month)
        renewal_day = min(self.config.renewal_day, monthrange(start.year, start.month)[1])
        active = self.rows(today, active_only=True)
        expiring = sorted(
            (row for row in active if row["status"] == "expiring-soon"),
            key=lambda row: row["expires_on"],
        )
        total = sum((Decimal(row["amount"]) for row in active), Decimal(0))
        return {
            "month": month, "today": today.isoformat(), "plan": self.config.plan,
            "monthly_amount": format(self.config.amount, ".2f"),
            "renewal_date": start.replace(day=renewal_day).isoformat(),
            "claimed": any(claim.month == month and claim.issued_on <= today for claim in self.claims),
            "active_total": format(total, ".2f"), "expiring_days": self.config.expiring_days,
            "expiring_soon": expiring,
        }
