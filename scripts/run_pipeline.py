"""
End-to-end pipeline runner: [generate ->] ingest bronze -> silver -> gold,
for one date or a range of dates. Stops on the first failure (like a real
scheduler would) and prints a summary.

Usage:
    python scripts/run_pipeline.py --start 2026-12-03 --generate
    python scripts/run_pipeline.py --start 2026-12-03 --end 2026-12-07 --generate
    python scripts/run_pipeline.py --start 2026-12-04              (CSV already exists)
"""
import argparse
import logging
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("pipeline")


def run_step(name, args):
    start = time.time()
    log.info(">>> %s", name)
    result = subprocess.run([sys.executable, *args], cwd=ROOT)
    dur = time.time() - start
    if result.returncode != 0:
        log.error("STEP FAILED: %s (exit code %s)", name, result.returncode)
        return False, dur
    return True, dur


def daterange(start, end):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--start", required=True)
    p.add_argument("--end", help="defaults to --start")
    p.add_argument("--txns", type=int, default=5000)
    p.add_argument("--generate", action="store_true", help="generate CSVs before loading")
    args = p.parse_args()

    start = datetime.strptime(args.start, "%Y-%m-%d").date()
    end = datetime.strptime(args.end or args.start, "%Y-%m-%d").date()

    summary = []
    for d in daterange(start, end):
        ds = d.isoformat()
        log.info("=" * 60)
        log.info("PIPELINE RUN FOR %s", ds)
        steps = []
        if args.generate:
            steps.append(("generate", ["scripts/generate_data.py", "--date", ds, "--txns", str(args.txns)]))
        steps += [
            ("bronze", ["scripts/ingest_bronze.py", "--date", ds]),
            ("silver", ["scripts/run_silver.py", "--date", ds]),
            ("gold", ["scripts/run_gold.py", "--date", ds]),
        ]
        total = 0.0
        for name, a in steps:
            ok, dur = run_step(f"{name} [{ds}]", a)
            total += dur
            if not ok:
                summary.append((ds, f"FAILED at {name}", total))
                break
        else:
            summary.append((ds, "SUCCESS", total))
            continue
        break  # stop on first failed day

    log.info("=" * 60)
    for ds, status, dur in summary:
        log.info("%s  %-20s %.1fs", ds, status, dur)
    if any(s[1] != "SUCCESS" for s in summary):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
