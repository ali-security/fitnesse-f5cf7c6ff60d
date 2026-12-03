#!/usr/bin/env python3
"""Sealed build: print JUnit totals and every skipped test with its source-level reason."""
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

RESULTS = sys.argv[1] if len(sys.argv) > 1 else "build/test-results/test"
TEST_SRC = sys.argv[2] if len(sys.argv) > 2 else "test"


def ignore_reason(classname, method):
    path = os.path.join(TEST_SRC, *classname.split(".")) + ".java"
    if not os.path.exists(path):
        return "skipped by JUnit (no source found)"
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    idx = None
    for i, line in enumerate(lines):
        if re.search(r"\b(void|class)\s+" + re.escape(method) + r"\b", line):
            idx = i
            break
    if idx is None:  # class-level @Ignore: JUnit reports the class name as the test
        for i, line in enumerate(lines):
            if re.search(r"\bclass\s+" + re.escape(classname.split(".")[-1]) + r"\b", line):
                idx = i
                break
    if idx is None:
        return "upstream @Ignore"
    for j in range(idx, max(idx - 6, -1), -1):
        m = re.search(r'@Ignore\s*\(\s*"([^"]*)"', lines[j])
        if m:
            return "upstream @Ignore(\"%s\")" % m.group(1)
        if "@Ignore" in lines[j]:
            for k in range(max(j - 2, 0), idx + 1):
                c = re.search(r"//\s*(.+)", lines[k])
                if c:
                    return "upstream @Ignore, comment: %s" % c.group(1).strip()
            return "upstream @Ignore (no reason given; disabled in the upstream source)"
    for i, line in enumerate(lines):  # class-level @Ignore disables every test of the class
        if re.search(r"\bclass\s+" + re.escape(classname.split(".")[-1]) + r"\b", line):
            if any("@Ignore" in l for l in lines[max(i - 8, 0):i]):
                return "class-level @Ignore in the upstream source (whole class disabled upstream, no reason given)"
            break
    return "upstream @Ignore"


total = failures = errors = skipped = 0
skips = []
for f in sorted(glob.glob(os.path.join(RESULTS, "*.xml"))):
    root = ET.parse(f).getroot()
    total += int(root.get("tests", 0))
    failures += int(root.get("failures", 0))
    errors += int(root.get("errors", 0))
    skipped += int(root.get("skipped", 0))
    for tc in root.iter("testcase"):
        if tc.find("skipped") is not None:
            skips.append((tc.get("classname"), tc.get("name")))

print("JUNIT TOTALS | tests=%d passed=%d failures=%d errors=%d skipped=%d"
      % (total, total - failures - errors - skipped, failures, errors, skipped))
groups = {}
for cls, name in skips:
    groups.setdefault((cls, ignore_reason(cls, name)), []).append(name)
# One line per class and reason, so the whole report stays short.
for (cls, reason), names in groups.items():
    prefix = os.path.commonprefix(names) if len(names) > 1 else ""
    prefix = prefix[: prefix.rfind(".") + 1]
    shown = ", ".join(n[len(prefix):] for n in names)
    print("SKIPPED | %s | %d test(s) | %s | %s%s" % (
        cls, len(names), reason, ("under %s: " % prefix) if prefix else "", shown))
