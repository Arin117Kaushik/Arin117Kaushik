"""Paints the repo of the latest public commit on the airship's banner inside town.svg. Standard library only.

python last_commit.py [town.svg]   asks GitHub and rewrites the banner in place.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

USER = "Arin117Kaushik"
OPEN, CLOSE = "<!--banner-->", "<!--/banner-->"

# 5x7 capitals, one hex digit pair per row, low bit on the right
BIG = {k: [int(v[i:i + 2], 16) for i in range(0, 14, 2)] for k, v in zip(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.",
    """0E11111F111111 1E11111E11111E 0E11101010110E 1E11111111111E 1F10101E10101F 1F10101E101010 0E11101711110F 1111111F111111
    07020202020207 0702020202120C 11121418141211 1010101010101F 111B1515111111 11111915131111 0E11111111110E 1E11111E101010
    0E11111115120D 1E11111E141211 0F10100E01011E 1F040404040404 1111111111110E 11111111110A04 11111115151B11 11110A040A1111
    11110A04040404 1F01020408101F 0E11131519110E 040C040404040E 0E11010204081F 1F02040201110E 02060A121F0202 1F101E0101110E
    0608101E11110E 1F010204080808 0E11110E11110E 0E11110F01020C 0000000E000000 0000000000001F 00000000000C0C""".split())}
SMALL = dict(L="44447", A="25755", S="34216", T="72222", C="34443", O="25552", M="57755", I="72227")
SMALL = {k: [int(c, 16) for c in v] for k, v in SMALL.items()}


def letters(text, font, gap=3):
    """Set pixels of a proportional line of text, its width, and where each letter starts."""
    out, x, starts = set(), 0, []
    for ch in text:
        if ch == " ":
            x += gap
            continue
        rows = font[ch]
        bits = max(rows + [0]).bit_length()
        low = min((r & -r).bit_length() for r in rows if r) - 1
        for y, r in enumerate(rows):
            out |= {(x + bits - 1 - b, y) for b in range(low, bits) if r >> b & 1}
        starts.append(x)
        x += bits - low + 1
    return out, x - 1, starts


def banner(repo):
    """Cloth strip towed behind the airship. The origin is the tail; the strip runs left from there."""
    name, wide, cuts = letters(repo.upper()[:26], BIG)
    label, lw, small = letters("LAST COMMIT", SMALL)
    w, h, tail = lw + wide + 19, 13, 7
    px = {}
    for x in range(w):
        for y in range(h):
            if x < tail and abs(y - 6) < 6 - x:                # swallowtail
                continue
            px[x, y] = "#a8452f" if y in (0, h - 1) else "#e0ba82" if y == h - 2 else "#fbe6b0"
    px |= {(x + 9, y + 4): "#923431" for x, y in label} | {(x + lw + 14, y + 3): "#2a1b30" for x, y in name}
    out = ['<path fill="none" stroke="#3a2a42" d="M-10 1L2 6M-10 11L2 7"/><path fill="#56313a" d="M-11-1h1v15h-1z"/>']
    # the cloth ripples in slices cut between letters, each a beat behind the last, so no letter is ever torn
    at = [0, 4] + [x + 9 for x in small] + [lw + 9] + [x + lw + 14 for x in cuts] + [w - 4, w]
    for x0, x1 in zip(at, at[1:]):
        runs = {}
        for y in range(h):
            x = x0
            while x < x1:
                c, n = px.get((x, y)), 1
                while x + n < x1 and px.get((x + n, y)) == c:
                    n += 1
                if c:
                    runs.setdefault(c, []).append(f"M{x - w - 11} {y}h{n}v1h-{n}z")
                x += n
        out.append(f'<g class="w" style="animation-delay:-{(w - x0) * 0.045:.1f}s">' + "".join(f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in runs.items()) + "</g>")
    return "".join(out)


def latest():
    """Repo of USER's newest public commit, leaving out the profile repo this job commits to."""
    def get(path):
        req = urllib.request.Request("https://api.github.com/" + path, headers={"User-Agent": "readme-town"})
        if os.environ.get("GITHUB_TOKEN"):
            req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    found = []
    for repo in get(f"users/{USER}/repos?sort=pushed&per_page=8"):
        if repo["name"] == USER:
            continue
        try:
            for c in get(f"repos/{repo['full_name']}/commits?author={USER}&per_page=1"):
                found.append((c["commit"]["committer"]["date"], repo["name"]))
        except urllib.error.HTTPError as e:
            if e.code != 409:                                  # 409 is a repo with no commits yet
                raise
    return max(found)[1]


def paint(svg, repo):
    new, n = re.subn(f"{OPEN}.*?{CLOSE}", lambda _: OPEN + banner(repo) + CLOSE, svg, flags=re.S)
    assert n == 1, "town.svg should hold exactly one banner"
    return new


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "town.svg"
    with open(path, encoding="utf-8") as f:
        old = f.read()
    repo = latest()
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(paint(old, repo))
    print(repo)
