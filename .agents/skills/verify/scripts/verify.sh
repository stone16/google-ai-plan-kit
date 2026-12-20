#!/bin/bash
# Verification harness for stone16/google-ai-plan-kit (aistudio-credit-keeper).
# Compatible with macOS default /bin/bash 3.2.
# Safe by construction: isolated temp dirs, synthetic fixtures, local loopback stub only.

set -u

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DEFAULT_REPO_ROOT="$(cd "$SCRIPT_DIR/../../../.." && pwd)"

REPO_ROOT="$DEFAULT_REPO_ROOT"
PYTHON_BIN="python3"
EVIDENCE_DIR=""
DOCTOR_ONLY=0
SKIP_ALL=0
ONLY_LIST=""
ONLY_SET=0
ALL_CASES="unit-baseline ledger-lifecycle check-and-reminders page-open schedule-rendering"

usage() {
  cat <<'EOF'
Usage: /bin/bash .agents/skills/verify/scripts/verify.sh [options]

Options:
  --doctor              Run read-only preflight checks and exit.
  --only <case_id>      Run only the named case (repeatable or comma-separated).
                        Cases: unit-baseline, ledger-lifecycle, check-and-reminders,
                               page-open, schedule-rendering
  --skip-all            Skip all cases (exits 2 / unverified).
  --evidence-dir <dir>  Directory for preserved proof artifacts.
  --repo-root <dir>     Repository root override (default: enclosing repo).
  --python <bin>        Python executable (default: python3).
  -h, --help            Show this help message.
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --doctor)
      DOCTOR_ONLY=1
      shift
      ;;
    --only)
      if [ "$#" -lt 2 ]; then
        echo "Missing argument for --only" >&2
        exit 1
      fi
      if [ -z "$2" ]; then
        echo "Empty case ID in --only" >&2
        exit 1
      fi
      ONLY_SET=1
      if [ -z "$ONLY_LIST" ]; then
        ONLY_LIST="$2"
      else
        ONLY_LIST="$ONLY_LIST,$2"
      fi
      shift 2
      ;;
    --skip-all)
      SKIP_ALL=1
      shift
      ;;
    --evidence-dir)
      if [ "$#" -lt 2 ]; then
        echo "Missing argument for --evidence-dir" >&2
        exit 1
      fi
      EVIDENCE_DIR="$2"
      shift 2
      ;;
    --repo-root)
      if [ "$#" -lt 2 ]; then
        echo "Missing argument for --repo-root" >&2
        exit 1
      fi
      REPO_ROOT="$2"
      shift 2
      ;;
    --python)
      if [ "$#" -lt 2 ]; then
        echo "Missing argument for --python" >&2
        exit 1
      fi
      PYTHON_BIN="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

RUN_SCRATCH=""
STUB_PID=""

cleanup() {
  if [ -n "$STUB_PID" ]; then
    kill "$STUB_PID" >/dev/null 2>&1 || true
    wait "$STUB_PID" >/dev/null 2>&1 || true
    STUB_PID=""
  fi
  if [ -n "$RUN_SCRATCH" ] && [ -d "$RUN_SCRATCH" ]; then
    rm -rf "$RUN_SCRATCH"
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Isolate environment so real user config, webhooks, proxies, bytecode, or browsers are never touched.
unset AISTUDIO_WEBHOOK_URL
unset AISTUDIO_CREDIT_KEEPER_DIR
unset http_proxy https_proxy all_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY
export NO_PROXY="127.0.0.1,localhost"
export no_proxy="127.0.0.1,localhost"
export PYTHONDONTWRITEBYTECODE=1

validate_only_list() {
  local raw="$1"
  local rest="$raw"
  local token=""
  local known=""
  local matched=0

  if [ "$ONLY_SET" -eq 0 ]; then
    return 0
  fi
  case ",$raw," in
    *",,"*)
      echo "Empty case ID in --only: '$raw'" >&2
      return 1
      ;;
  esac
  while :; do
    case "$rest" in
      *,*)
        token="${rest%%,*}"
        rest="${rest#*,}"
        ;;
      *)
        token="$rest"
        rest=""
        ;;
    esac
    matched=0
    for known in $ALL_CASES; do
      if [ "$token" = "$known" ]; then
        matched=1
        break
      fi
    done
    if [ "$matched" -ne 1 ]; then
      echo "Unknown case ID in --only: $token (valid: $ALL_CASES)" >&2
      return 1
    fi
    if [ -z "$rest" ]; then
      break
    fi
  done
  return 0
}

run_doctor() {
  local ok=1
  local py_ver=""
  local cli_ver=""
  local git_sha="unknown"

  echo "doctor: bash_version=${BASH_VERSION:-unknown}"
  echo "doctor: repo_root=$REPO_ROOT"

  if [ ! -d "$REPO_ROOT/src/aistudio_credit_keeper" ]; then
    echo "doctor: FAIL missing src/aistudio_credit_keeper under $REPO_ROOT" >&2
    ok=0
  fi
  if [ ! -d "$REPO_ROOT/tests" ]; then
    echo "doctor: FAIL missing tests/ under $REPO_ROOT" >&2
    ok=0
  fi

  if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    echo "doctor: FAIL python executable not found: $PYTHON_BIN" >&2
    ok=0
  else
    py_ver="$("$PYTHON_BIN" --version 2>&1)"
    echo "doctor: python_version=$py_ver"
    if ! "$PYTHON_BIN" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)'; then
      echo "doctor: FAIL requires Python >= 3.9" >&2
      ok=0
    fi
  fi

  if [ "$ok" -eq 1 ]; then
    cli_ver="$(PYTHONPATH="$REPO_ROOT/src" "$PYTHON_BIN" -m aistudio_credit_keeper --version 2>&1)"
    if [ "$?" -ne 0 ] || [ -z "$cli_ver" ]; then
      echo "doctor: FAIL CLI --version failed: $cli_ver" >&2
      ok=0
    else
      echo "doctor: cli_version=$cli_ver"
    fi
  fi

  if command -v git >/dev/null 2>&1 && git -C "$REPO_ROOT" rev-parse --short HEAD >/dev/null 2>&1; then
    git_sha="$(git -C "$REPO_ROOT" rev-parse HEAD)"
  fi
  echo "doctor: git_head=$git_sha"
  echo "doctor: isolation=isolated temp HOME and --data-dir; no real browser, Keychain, or Google network calls"

  if [ "$ok" -eq 1 ]; then
    echo "doctor: status=ok"
    return 0
  fi
  echo "doctor: status=failed" >&2
  return 1
}

if [ "$DOCTOR_ONLY" -eq 1 ]; then
  run_doctor
  exit $?
fi

if ! validate_only_list "$ONLY_LIST"; then
  exit 1
fi

RUN_SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/google-ai-plan-kit-verify.XXXXXX")"
if [ -z "$RUN_SCRATCH" ] || [ ! -d "$RUN_SCRATCH" ]; then
  echo "Failed to create isolated scratch directory." >&2
  exit 1
fi

ISOLATED_HOME="$RUN_SCRATCH/home"
mkdir -p "$ISOLATED_HOME"
export HOME="$ISOLATED_HOME"

if [ -z "$EVIDENCE_DIR" ]; then
  EVIDENCE_DIR="${TMPDIR:-/tmp}/google-ai-plan-kit-verify-evidence-$(date +%Y%m%dT%H%M%S)-$$"
fi
mkdir -p "$EVIDENCE_DIR"
# Clear stale artifacts from prior runs in a reused evidence directory without touching unrelated files.
rm -f \
  "$EVIDENCE_DIR/cases.log" \
  "$EVIDENCE_DIR/summary.txt" \
  "$EVIDENCE_DIR/unit-baseline.txt" \
  "$EVIDENCE_DIR/ledger-snapshot.json" \
  "$EVIDENCE_DIR/webhook-requests.jsonl"
CASES_LOG="$EVIDENCE_DIR/cases.log"
: > "$CASES_LOG"

log_line() {
  printf '%s\n' "$1" | tee -a "$CASES_LOG"
}

should_run_case() {
  local cid="$1"
  if [ "$SKIP_ALL" -eq 1 ]; then
    return 1
  fi
  if [ -z "$ONLY_LIST" ]; then
    return 0
  fi
  case ",$ONLY_LIST," in
    *",$cid,"*) return 0 ;;
    *) return 1 ;;
  esac
}

run_cli() {
  PYTHONPATH="$REPO_ROOT/src" "$PYTHON_BIN" -m aistudio_credit_keeper "$@"
}

EXECUTED=0
PASSED=0
FAILED=0
SKIPPED=0

record_result() {
  local cid="$1"
  local rc="$2"
  local detail="$3"
  EXECUTED=$((EXECUTED + 1))
  if [ "$rc" -eq 0 ]; then
    PASSED=$((PASSED + 1))
    log_line "PASS [$cid] $detail"
  else
    FAILED=$((FAILED + 1))
    log_line "FAIL [$cid] $detail"
  fi
}

case_unit_baseline() {
  local out_file="$RUN_SCRATCH/unit-baseline.out"
  local rc=0
  PYTHONPATH="$REPO_ROOT/src" "$PYTHON_BIN" -m unittest discover -s "$REPO_ROOT/tests" -v >"$out_file" 2>&1
  rc=$?
  cp "$out_file" "$EVIDENCE_DIR/unit-baseline.txt"
  if [ "$rc" -ne 0 ]; then
    cat "$out_file" >&2
    return 1
  fi
  local ran_line
  ran_line="$(grep -E '^Ran [0-9]+ tests? in ' "$out_file" | tail -n 1)"
  if [ -z "$ran_line" ]; then
    echo "Missing unittest summary line" >&2
    return 1
  fi
  local test_count
  test_count="$(printf '%s' "$ran_line" | awk '{print $2}')"
  if [ -z "$test_count" ] || [ "$test_count" -le 0 ]; then
    echo "Expected >0 baseline unit tests, got: $ran_line" >&2
    return 1
  fi
  if ! grep -q '^OK$' "$out_file"; then
    echo "Unittest output did not end with OK" >&2
    return 1
  fi
  log_line "  evidence: $ran_line (OK)"
  return 0
}

case_ledger_lifecycle() {
  local data_dir="$RUN_SCRATCH/ledger-data"
  local bad_dir="$RUN_SCRATCH/malformed-data"
  local out err rc

  # 1. Negative path: record before init must fail and create no files
  out="$RUN_SCRATCH/rec_before_init.out"
  err="$RUN_SCRATCH/rec_before_init.err"
  run_cli --data-dir "$data_dir" record --date 2026-03-15 >"$out" 2>"$err"
  rc=$?
  if [ "$rc" -ne 1 ] || ! grep -q "Ledger not found" "$err" || [ -e "$data_dir" ]; then
    echo "record-before-init check failed (rc=$rc)" >&2
    return 1
  fi

  # 2. Init ultra-5x plan
  out="$RUN_SCRATCH/init.out"
  run_cli --data-dir "$data_dir" init --plan ultra-5x --renewal-day 15 --expiring-days 30 >"$out" 2>&1
  rc=$?
  if [ "$rc" -ne 0 ] || ! grep -q 'Saved ultra-5x plan (\$40.00 per month).' "$out" || [ ! -f "$data_dir/ledger.json" ]; then
    echo "init check failed (rc=$rc)" >&2
    return 1
  fi

  # 3. Strict status on unclaimed month must exit 2
  out="$RUN_SCRATCH/status_unclaimed.json"
  run_cli --data-dir "$data_dir" status --month 2026-03 --today 2026-03-15 --strict --json >"$out" 2>&1
  rc=$?
  if [ "$rc" -ne 2 ]; then
    echo "strict unclaimed status expected exit 2, got $rc" >&2
    return 1
  fi
  "$PYTHON_BIN" - "$out" <<'PY' || return 1
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
assert data["claimed"] is False, data
assert data["plan"] == "ultra-5x", data
assert data["monthly_amount"] == "40.00", data
assert data["active_total"] == "0.00", data
assert data["renewal_date"] == "2026-03-15", data
PY

  # 4. Record synthetic grant
  out="$RUN_SCRATCH/record.out"
  run_cli --data-dir "$data_dir" record --date 2026-03-15 --month 2026-03 --note "synthetic-mar-grant" >"$out" 2>&1
  rc=$?
  if [ "$rc" -ne 0 ] || ! grep -q 'Recorded \$40.00 for 2026-03. Expires on 2027-03-15.' "$out"; then
    echo "record check failed (rc=$rc)" >&2
    return 1
  fi

  # 5. Strict status on claimed month must exit 0 with updated total
  out="$RUN_SCRATCH/status_claimed.json"
  run_cli --data-dir "$data_dir" status --month 2026-03 --today 2026-03-15 --strict --json >"$out" 2>&1
  rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "strict claimed status expected exit 0, got $rc" >&2
    return 1
  fi
  "$PYTHON_BIN" - "$out" <<'PY' || return 1
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
assert data["claimed"] is True, data
assert data["active_total"] == "40.00", data
PY

  # 6. Duplicate month rejected
  err="$RUN_SCRATCH/dup.err"
  run_cli --data-dir "$data_dir" record --date 2026-03-16 --month 2026-03 >/dev/null 2>"$err"
  rc=$?
  if [ "$rc" -ne 1 ] || ! grep -q "already recorded" "$err"; then
    echo "duplicate month check failed (rc=$rc)" >&2
    return 1
  fi

  # 7. Invalid amount and invalid date rejected
  err="$RUN_SCRATCH/bad_amount.err"
  run_cli --data-dir "$data_dir" init --plan custom --amount -5 >/dev/null 2>"$err"
  rc=$?
  if [ "$rc" -ne 1 ] || ! grep -q "Amount must be a positive USD value" "$err"; then
    echo "invalid amount check failed (rc=$rc)" >&2
    return 1
  fi

  err="$RUN_SCRATCH/bad_date.err"
  run_cli --data-dir "$data_dir" record --date 2026-02-30 >/dev/null 2>"$err"
  rc=$?
  if [ "$rc" -ne 1 ] || ! grep -q "YYYY-MM-DD" "$err"; then
    echo "invalid date check failed (rc=$rc)" >&2
    return 1
  fi

  # 8. Plan update preserves existing claims
  run_cli --data-dir "$data_dir" init --plan pro --renewal-day 1 >/dev/null 2>&1
  rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "plan update failed (rc=$rc)" >&2
    return 1
  fi
  out="$RUN_SCRATCH/ledger_all.json"
  run_cli --data-dir "$data_dir" ledger --all --json >"$out" 2>&1
  rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "ledger --all --json failed (rc=$rc)" >&2
    return 1
  fi
  "$PYTHON_BIN" - "$out" <<'PY' || return 1
import json, sys
rows = json.load(open(sys.argv[1], encoding="utf-8"))
assert len(rows) == 1, rows
assert rows[0]["month"] == "2026-03", rows
assert rows[0]["amount"] == "40.00", rows
assert rows[0]["note"] == "synthetic-mar-grant", rows
PY

  cp "$data_dir/ledger.json" "$EVIDENCE_DIR/ledger-snapshot.json"

  # 9. Malformed ledger fails safely and preserves file contents
  mkdir -p "$bad_dir"
  printf '{corrupt-json' > "$bad_dir/ledger.json"
  err="$RUN_SCRATCH/malformed.err"
  run_cli --data-dir "$bad_dir" status >/dev/null 2>"$err"
  rc=$?
  if [ "$rc" -ne 1 ] || ! grep -q "Invalid ledger data" "$err"; then
    echo "malformed ledger check failed (rc=$rc)" >&2
    return 1
  fi
  if [ "$(cat "$bad_dir/ledger.json")" != "{corrupt-json" ]; then
    echo "malformed ledger file was modified" >&2
    return 1
  fi

  return 0
}

case_check_and_reminders() {
  local data_dir="$RUN_SCRATCH/check-data"
  local ready_file="$RUN_SCRATCH/stub.ready.json"
  local stub_log="$RUN_SCRATCH/webhook-requests.jsonl"
  local out err rc

  run_cli --data-dir "$data_dir" init --plan pro --renewal-day 1 --expiring-days 30 >/dev/null 2>&1 || return 1

  "$PYTHON_BIN" "$SCRIPT_DIR/webhook_stub.py" --ready-file "$ready_file" --log "$stub_log" >/dev/null 2>&1 &
  STUB_PID=$!

  local tries=0
  while [ ! -f "$ready_file" ] && [ "$tries" -lt 50 ]; do
    sleep 0.1
    tries=$((tries + 1))
  done
  if [ ! -f "$ready_file" ]; then
    echo "webhook_stub did not become ready" >&2
    return 1
  fi

  local stub_url fail_url
  stub_url="$("$PYTHON_BIN" -c 'import json, sys; print(json.load(open(sys.argv[1]))["url"])' "$ready_file")"
  fail_url="$("$PYTHON_BIN" -c 'import json, sys; print(json.load(open(sys.argv[1]))["fail_url"])' "$ready_file")"

  # 1. Unclaimed month triggers local webhook stub
  out="$RUN_SCRATCH/check_unclaimed.json"
  run_cli --data-dir "$data_dir" check --webhook-url "$stub_url" --json >"$out" 2>&1
  rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "check unclaimed webhook failed (rc=$rc)" >&2
    return 1
  fi
  "$PYTHON_BIN" - "$out" "$stub_log" <<'PY' || return 1
import json, sys
res = json.load(open(sys.argv[1], encoding="utf-8"))
assert res["claimed"] is False, res
assert res["notifications"] == {"webhook": "sent"}, res
lines = [json.loads(line) for line in open(sys.argv[2], encoding="utf-8") if line.strip()]
assert len(lines) == 1, lines
assert lines[0]["path"] == "/webhook", lines
assert lines[0]["body"]["status"] == "unclaimed", lines
assert "https://me.developers.google.com/benefits" in lines[0]["body"]["text"], lines
PY

  # 2. Failing webhook returns exit 1 and redacts secret URL segment
  out="$RUN_SCRATCH/check_fail.json"
  err="$RUN_SCRATCH/check_fail.err"
  run_cli --data-dir "$data_dir" check --webhook-url "$fail_url" --json >"$out" 2>"$err"
  rc=$?
  if [ "$rc" -ne 1 ]; then
    echo "failing webhook expected exit 1, got $rc" >&2
    return 1
  fi
  if ! grep -q "Webhook delivery failed" "$err"; then
    echo "failing webhook stderr missing error message" >&2
    return 1
  fi
  if grep -q "synthetic-secret-do-not-echo" "$err" || grep -q "synthetic-secret-do-not-echo" "$out"; then
    echo "failing webhook leaked secret URL" >&2
    return 1
  fi

  # 3. Claim current month -> check stays quiet (no new webhook POST)
  run_cli --data-dir "$data_dir" record --note "synthetic-current-month" >/dev/null 2>&1 || return 1
  out="$RUN_SCRATCH/check_claimed.json"
  run_cli --data-dir "$data_dir" check --webhook-url "$stub_url" --json >"$out" 2>&1
  rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "check claimed failed (rc=$rc)" >&2
    return 1
  fi
  "$PYTHON_BIN" - "$out" "$stub_log" <<'PY' || return 1
import json, sys
res = json.load(open(sys.argv[1], encoding="utf-8"))
assert res["claimed"] is True, res
assert res["notifications"] == {}, res
lines = [json.loads(line) for line in open(sys.argv[2], encoding="utf-8") if line.strip()]
assert len(lines) == 2, f"expected 2 total stub hits (unclaimed + fail), got {len(lines)}"
PY

  # 4. Unreachable CDP endpoint returns safe hint without touching a real browser
  out="$RUN_SCRATCH/check_cdp.json"
  run_cli --data-dir "$data_dir" check --cdp-url "http://127.0.0.1:1" --json >"$out" 2>&1
  rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "check --cdp-url fallback failed (rc=$rc)" >&2
    return 1
  fi
  "$PYTHON_BIN" - "$out" <<'PY' || return 1
import json, sys
res = json.load(open(sys.argv[1], encoding="utf-8"))
assert res["browser"] is not None, res
assert res["browser"]["status"] == "unknown", res
assert res["browser"].get("hint"), res
PY

  cp "$stub_log" "$EVIDENCE_DIR/webhook-requests.jsonl"

  kill "$STUB_PID" >/dev/null 2>&1 || true
  wait "$STUB_PID" >/dev/null 2>&1 || true
  STUB_PID=""
  return 0
}

case_page_open() {
  local target url expected
  for target in benefits billing home program; do
    url="$(run_cli open --target "$target" --no-browser 2>&1)"
    if [ "$?" -ne 0 ]; then
      echo "open --target $target --no-browser failed" >&2
      return 1
    fi
    case "$target" in
      benefits) expected="https://me.developers.google.com/benefits" ;;
      billing)  expected="https://aistudio.google.com/billing" ;;
      home)     expected="https://aistudio.google.com/" ;;
      program)  expected="https://developers.google.com/program" ;;
    esac
    if [ "$url" != "$expected" ]; then
      echo "open target $target mismatch: got '$url', expected '$expected'" >&2
      return 1
    fi
  done

  # Negative path: invalid target
  run_cli open --target nonexistent-target --no-browser >/dev/null 2>&1
  if [ "$?" -eq 0 ]; then
    echo "invalid open target unexpectedly succeeded" >&2
    return 1
  fi
  return 0
}

case_schedule_rendering() {
  local data_dir="$RUN_SCRATCH/sched-data"
  local gh_out="$RUN_SCRATCH/workflow.yml"
  local plist_out="$RUN_SCRATCH/launchd.plist"
  local cron_out="$RUN_SCRATCH/cron.txt"
  local err="$RUN_SCRATCH/sched_err.txt"
  local rc

  # 1. github-actions matches template
  run_cli schedule --format github-actions >"$gh_out" 2>&1 || return 1
  if ! diff -u "$REPO_ROOT/templates/github-actions-reminder.yml" "$gh_out" >/dev/null 2>&1; then
    echo "github-actions schedule drifted from templates/github-actions-reminder.yml" >&2
    return 1
  fi

  # 2. launchd renders valid plist
  run_cli --data-dir "$data_dir" schedule --format launchd --day 5 --hour 8 --minute 30 >"$plist_out" 2>&1 || return 1
  "$PYTHON_BIN" - "$plist_out" "$data_dir" <<'PY' || return 1
import plistlib, sys
from pathlib import Path
data = plistlib.loads(Path(sys.argv[1]).read_bytes())
assert data["Label"] == "org.aistudio-credit-keeper.reminder", data
assert data["StartCalendarInterval"] == {"Day": 5, "Hour": 8, "Minute": 30}, data
assert str(Path(sys.argv[2]).absolute()) in data["ProgramArguments"], data
PY

  # 3. cron renders expected schedule and flags
  run_cli --data-dir "$data_dir" schedule --format cron --day 5 --hour 8 --minute 30 >"$cron_out" 2>&1 || return 1
  if ! grep -q '^30 8 5 \* \* ' "$cron_out" || ! grep -q 'check --notify' "$cron_out"; then
    echo "cron schedule output unexpected: $(cat "$cron_out")" >&2
    return 1
  fi

  # 4. Negative path: out-of-range hour
  run_cli schedule --format cron --hour 25 >/dev/null 2>"$err"
  rc=$?
  if [ "$rc" -ne 1 ] || ! grep -q "hour 0" "$err"; then
    echo "invalid schedule hour check failed (rc=$rc)" >&2
    return 1
  fi
  return 0
}

# Run doctor first
if ! run_doctor >>"$CASES_LOG" 2>&1; then
  log_line "FAIL [doctor] preflight failed"
  cat "$CASES_LOG" >&2
  exit 1
fi

for cid in $ALL_CASES; do
  if ! should_run_case "$cid"; then
    SKIPPED=$((SKIPPED + 1))
    log_line "SKIP [$cid]"
    continue
  fi

  rc=0
  case "$cid" in
    unit-baseline)
      case_unit_baseline
      rc=$?
      record_result "$cid" "$rc" "baseline unittest suite"
      ;;
    ledger-lifecycle)
      case_ledger_lifecycle
      rc=$?
      record_result "$cid" "$rc" "init, strict status, record, ledger, error paths"
      ;;
    check-and-reminders)
      case_check_and_reminders
      rc=$?
      record_result "$cid" "$rc" "loopback webhook delivery, redaction, quiet mode, cdp fallback"
      ;;
    page-open)
      case_page_open
      rc=$?
      record_result "$cid" "$rc" "official URLs with --no-browser and invalid target rejection"
      ;;
    schedule-rendering)
      case_schedule_rendering
      rc=$?
      record_result "$cid" "$rc" "github-actions parity, launchd plist, cron, invalid range rejection"
      ;;
  esac
done

STATUS="verified"
EXIT_CODE=0
if [ "$FAILED" -gt 0 ]; then
  STATUS="failed"
  EXIT_CODE=1
elif [ "$EXECUTED" -eq 0 ]; then
  STATUS="unverified"
  EXIT_CODE=2
fi

PY_VER="$("$PYTHON_BIN" --version 2>&1)"
SUMMARY_FILE="$EVIDENCE_DIR/summary.txt"
{
  echo "bash_version=${BASH_VERSION:-unknown}"
  echo "python_version=$PY_VER"
  echo "repo_root=$REPO_ROOT"
  echo "evidence_dir=$EVIDENCE_DIR"
  echo "executed=$EXECUTED passed=$PASSED failed=$FAILED skipped=$SKIPPED"
  echo "status=$STATUS"
} | tee "$SUMMARY_FILE"

exit "$EXIT_CODE"
