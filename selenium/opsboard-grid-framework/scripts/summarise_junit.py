#!/usr/bin/env python3
"""Summarise pytest JUnit XML reports; --strict exits 1 on any failure/error."""
import argparse
import sys
import xml.etree.ElementTree as ET


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("reports", nargs="+")
    args = ap.parse_args()

    bad = 0
    for path in args.reports:
        root = ET.parse(path).getroot()
        suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
        for s in suites:
            failures = int(s.get("failures", 0))
            errors = int(s.get("errors", 0))
            skipped = int(s.get("skipped", 0))
            tests = int(s.get("tests", 0))
            elapsed = float(s.get("time", 0))
            bad += failures + errors
            print(
                f"{path}: tests={tests} failures={failures} errors={errors} "
                f"skipped={skipped} time={elapsed:.1f}s"
            )
            cases = sorted(
                s.iter("testcase"),
                key=lambda c: float(c.get("time", 0)),
                reverse=True,
            )
            for c in cases[:3]:
                case_t = float(c.get("time", 0))
                print(f"  slowest: {c.get('classname')}::{c.get('name')} {case_t:.2f}s")

    return 1 if (args.strict and bad) else 0


if __name__ == "__main__":
    sys.exit(main())
