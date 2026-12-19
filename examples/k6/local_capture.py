# SPDX-License-Identifier: Apache-2.0
"""Collect one new synthetic k6 run in a new directory. Loopback only."""
import argparse
import csv
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import uuid

HERE = Path(__file__).resolve().parent

class Echo(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/work":
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


def capture(binary, output, *, single=False):
    path = shutil.which(binary)
    if not path:
        raise SystemExit("Supply --k6 with the path to Grafana k6, or use the offline sample.")
    binary = str(Path(path).resolve())
    if output.exists():
        raise SystemExit("Choose a new directory. Existing runs are preserved.")
    plan = json.loads((HERE / "sample/plan.json").read_text(encoding="utf-8"))
    plan["run"] = "lab-" + uuid.uuid4().hex[:16]
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        (scratch / "plan.json").write_text(json.dumps(plan, indent=2)+"\n", encoding="utf-8")
        (scratch / "settings.json").write_text("{}", encoding="utf-8")
        for script in ("probe.js", "deadline.js"):
            shutil.copyfile(HERE / script, scratch / script)
        with ThreadingHTTPServer(("127.0.0.1", 0), Echo) as httpd:
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                subprocess.run([binary, "run", "--quiet", "--no-usage-report",
                                "--config", "settings.json", "--include-system-env-vars=false",
                                "-e", f"DWA_PORT={httpd.server_port}",
                                "-e", f"DWA_SINGLE={int(single)}", "--out", "json=raw.ndjson",
                                "probe.js"], env={"HOME": str(scratch), "NO_PROXY": "127.0.0.1"},
                               cwd=scratch, check=True, timeout=30)
            finally:
                httpd.shutdown()
                thread.join()
        files = ["plan.json", "raw.ndjson"]
        if not single:
            # Nothing in this three-copy rehearsal starts or routes to spare capacity.
            with (scratch / "actions.csv").open("w", newline="", encoding="utf-8") as fp:
                writer = csv.writer(fp, lineterminator="\n")
                writer.writerow("run workload group policy warning_ns ready_ns first_send_ns occupied_ns canceled stopped".split())
                for w in plan["workloads"]:
                    for policy in ("reactive", "upstream"):
                        writer.writerow([plan["run"], w["workload"], w["group"], policy] + [""] * 6)
            files.append("actions.csv")
        output.mkdir()
        for name in files:
            shutil.copyfile(scratch / name, output / name)
    print(f"Saved local inputs in {output}. Keep raw exports private.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--k6", default="k6")
    parser.add_argument("--single", action="store_true", help="capture each planned request once")
    args = parser.parse_args()
    capture(args.k6, args.output, single=args.single)
