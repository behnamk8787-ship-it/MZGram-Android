#!/usr/bin/env python3
"""Rebrand the MZGram fork for BnamGram.

Runs inside the build workflow, before Gradle compiles resources.
Only visible brand text is changed. Resource names stay the same, so the
manifest reference @string/MZGram keeps working.
"""
import glob
import re

OLD = "MZGram"
NEW = "BnamGram"
ROOT = "TMessagesProj/src/main/res"


def rebrand_xml(path):
    with open(path, "r", encoding="utf-8") as f:
        src = f.read()
    changed = 0

    def fix_line(line):
        nonlocal changed
        # Keep resource keys (name="...") untouched, rebrand only the values.
        keys = []

        def keep(m):
            keys.append(m.group(0))
            return f"@@KEY{len(keys) - 1}@@"

        protected = re.sub(r'name="[^"]*"', keep, line)
        if OLD in protected:
            protected = protected.replace(OLD, NEW)
            changed += 1
        for i, k in enumerate(keys):
            protected = protected.replace(f"@@KEY{i}@@", k)
        return protected

    out = "\n".join(fix_line(l) for l in src.split("\n"))
    if changed:
        with open(path, "w", encoding="utf-8") as f:
            f.write(out)
    return changed


def main():
    files = sorted(glob.glob(f"{ROOT}/values*/mzgram_strings.xml"))
    if not files:
        raise SystemExit("No mzgram_strings.xml files found")
    total = 0
    for p in files:
        n = rebrand_xml(p)
        total += n
        print(f"{p}: {n} lines rebranded")
    if total == 0:
        raise SystemExit("Nothing was rebranded; brand script did nothing")
    print(f"Branding done: {total} lines")


if __name__ == "__main__":
    main()
