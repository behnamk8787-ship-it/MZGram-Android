#!/usr/bin/env python3
"""Rebrand the MZGram fork for BDtel.

Runs inside the build workflow, before Gradle compiles resources.
Only visible brand text is changed. Resource names stay the same, so the
manifest reference @string/MZGram keeps working.
Also raises the account limit to 6 (Java and native side), points the
brand and update checker to this fork, and hooks the remote settings class.
"""
import glob
import re

OLD = "MZGram"
NEW = "BDtel"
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


def replace_once(path, old, new):
    with open(path, "r", encoding="utf-8") as f:
        s = f.read()
    if old not in s:
        raise SystemExit(f"patch target not found in {path}: {old[:60]}")
    if s.count(old) != 1:
        raise SystemExit(f"patch target not unique in {path}: {old[:60]}")
    with open(path, "w", encoding="utf-8") as f:
        f.write(s.replace(old, new, 1))


def set_account_limit():
    """Six accounts for everyone: Java constant, default count and native side."""
    p = "TMessagesProj/src/main/java/org/telegram/messenger/UserConfig.java"
    with open(p, "r", encoding="utf-8") as f:
        s = f.read()
    s2, n1 = re.subn(r"MAX_ACCOUNT_DEFAULT_COUNT = \d+;", "MAX_ACCOUNT_DEFAULT_COUNT = 6;", s)
    s2, n2 = re.subn(r"MAX_ACCOUNT_COUNT = \d+;", "MAX_ACCOUNT_COUNT = 6;", s2)
    if n1 != 1 or n2 != 1:
        raise SystemExit(f"account patch failed in UserConfig.java (n1={n1}, n2={n2})")
    with open(p, "w", encoding="utf-8") as f:
        f.write(s2)

    h = "TMessagesProj/jni/tgnet/Defines.h"
    with open(h, "r", encoding="utf-8") as f:
        t = f.read()
    t2, n3 = re.subn(r"#define MAX_ACCOUNT_COUNT \d+", "#define MAX_ACCOUNT_COUNT 6", t)
    if n3 != 1:
        raise SystemExit(f"account patch failed in Defines.h (n3={n3})")
    with open(h, "w", encoding="utf-8") as f:
        f.write(t2)
    print("Account limit set to 6 (Java + native)")


def patch_code_branding():
    """In-code brand name, fork links and the remote settings hook."""
    replace_once(
        "TMessagesProj/src/main/java/org/telegram/messenger/mzgram/MZGramBranding.java",
        'public static final String APP_NAME = "MZGram";',
        'public static final String APP_NAME = "BDtel";',
    )
    replace_once(
        "TMessagesProj/src/main/java/org/telegram/messenger/mzgram/MZGramBranding.java",
        'REPOSITORY_URL = "https://github.com/dmytrokurochkin/MZGram-Android";',
        'REPOSITORY_URL = "https://github.com/behnamk8787-ship-it/MZGram-Android";',
    )
    replace_once(
        "TMessagesProj/src/main/java/org/telegram/messenger/mzgram/MZGramUpdateChecker.java",
        'public static final String REPOSITORY = "dmytrokurochkin/MZGram-Android";',
        'public static final String REPOSITORY = "behnamk8787-ship-it/MZGram-Android";',
    )
    replace_once(
        "TMessagesProj/src/main/java/org/telegram/messenger/ApplicationLoader.java",
        "        ProxyRotationController.init();\n",
        "        ProxyRotationController.init();\n"
        "        org.telegram.messenger.mzgram.BDtelRemote.refresh();\n",
    )
    print("Code branding patched (APP_NAME, links, remote hook)")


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
    set_account_limit()
    patch_code_branding()


if __name__ == "__main__":
    main()
