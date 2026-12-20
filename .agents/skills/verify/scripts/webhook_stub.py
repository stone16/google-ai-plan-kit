#!/usr/bin/env python3
"""Local loopback HTTP stub for verifying webhook delivery and failure redaction."""

import argparse
import json
import os
import signal
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


def make_handler(log_path: Path):
    class StubHandler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw) if raw else None
            except ValueError:
                parsed = None
            entry = {
                "method": "POST",
                "path": self.path,
                "content_type": self.headers.get("Content-Type", ""),
                "body": parsed if parsed is not None else raw,
            }
            with log_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
                handle.flush()

            if self.path.startswith("/fail"):
                status = 500
                payload = b'{"ok":false,"error":"synthetic_failure"}'
            else:
                status = 200
                payload = b'{"ok":true}'

            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format, *args):
            return

    return StubHandler


def main():
    parser = argparse.ArgumentParser(description="Loopback webhook stub for verification.")
    parser.add_argument("--ready-file", required=True, help="Write JSON readiness metadata here.")
    parser.add_argument("--log", required=True, help="Append received requests as NDJSON here.")
    args = parser.parse_args()

    ready_path = Path(args.ready_file)
    log_path = Path(args.log)
    ready_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    server = HTTPServer(("127.0.0.1", 0), make_handler(log_path))
    port = server.server_address[1]

    def _stop(_signum, _frame):
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    tmp_ready = ready_path.with_suffix(".tmp")
    tmp_ready.write_text(
        json.dumps(
            {
                "pid": os.getpid(),
                "host": "127.0.0.1",
                "port": port,
                "url": f"http://127.0.0.1:{port}/webhook",
                "fail_url": f"http://127.0.0.1:{port}/fail/synthetic-secret-do-not-echo",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    os.replace(tmp_ready, ready_path)

    try:
        server.serve_forever(poll_interval=0.1)
    except SystemExit:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    sys.exit(main() or 0)
