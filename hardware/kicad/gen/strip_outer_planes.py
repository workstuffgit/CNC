"""Remove the F.Cu / B.Cu pour planes from a Specctra DSN, keeping the inner-layer planes.

The outer GND pours are refilled after routing; as planes they would block the router.
Usage: strip_outer_planes.py board.dsn
"""
import sys

path = sys.argv[1]
s = open(path).read()
out, i, removed = [], 0, 0
while True:
    j = s.find("(plane ", i)
    if j < 0:
        out.append(s[i:])
        break
    depth, k = 0, j
    while True:
        if s[k] == "(":
            depth += 1
        elif s[k] == ")":
            depth -= 1
            if depth == 0:
                break
        k += 1
    block = s[j:k + 1]
    if "(polygon F.Cu" in block or "(polygon B.Cu" in block:
        out.append(s[i:j]); removed += 1
    else:
        out.append(s[i:k + 1])
    i = k + 1
s = "".join(out)
open(path, "w").write(s)
print(f"removed {removed} outer planes; inner planes left: {s.count('(plane ')}")
