#!/usr/bin/env python3
"""Re-anchor the upstream SUSFS hook patch onto the current LTS tree.

The 5.10.276 LTS merge added an error guard to vfs_statx():

    error = vfs_getattr(&path, stat, request_mask, flags);
    if (error)
        goto out_path;

The upstream patch for gki-android12-5.10 inserts its SUS_KSTAT bypass right
after the vfs_getattr() call, so its hunk context no longer matches and
git apply -C1 still refuses. Adding the two guard lines as context keeps the
hook after the guard, and recomputing the hunk headers keeps git apply happy.
"""
import re
import sys


def main(path):
    text = open(path, encoding="utf-8", errors="surrogateescape").read()
    if " \tif (error)\n \t\tgoto out_path;" in text:
        print("patch already carries the vfs_statx guard; nothing to do")
        return 0

    lines = text.split("\n")
    needle = "\terror = vfs_getattr(&path, stat, request_mask, flags);"
    inserted = 0
    out = []
    for i, line in enumerate(lines):
        out.append(line)
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if line == " " + needle and nxt.startswith("+#ifdef CONFIG_KSU_SUSFS"):
            out.append(" \tif (error)")
            out.append(" \t\tgoto out_path;")
            inserted += 1

    if inserted != 1:
        print("expected exactly 1 vfs_statx hunk, found %d; leaving patch untouched" % inserted)
        return 0

    fixed = []
    k = 0
    while k < len(out):
        m = re.match(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)$", out[k])
        if not m:
            fixed.append(out[k])
            k += 1
            continue
        body = []
        j = k + 1
        while j < len(out) and out[j][:1] in (" ", "+", "-", "\\"):
            body.append(out[j])
            j += 1
        old = sum(1 for b in body if b[0] in " -")
        new = sum(1 for b in body if b[0] in " +")
        fixed.append("@@ -%s,%d +%s,%d @@%s" % (m.group(1), old, m.group(3), new, m.group(5)))
        fixed.extend(body)
        k = j

    open(path, "w", encoding="utf-8", errors="surrogateescape").write("\n".join(fixed))
    print("re-anchored %s: guard added as context, hunk headers recomputed" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
