#!/usr/bin/env python3
"""Generate guitar tabs for the pattern book.

Reads every \\patterntab[key]{degrees} in patterns/*.tex and writes a TikZ tab
to patterns/tabs/<pattern>-<n>.tex (and every \\tunetab in tunes/<name>/practice.tex
to tunes/<name>/tabs/tab-<n>.tex), plus patterns/tabs/list.tex (all patterns,
used by patternbook.tex). Same for the technique part: every \\techtab in technique/*.tex
to technique/tabs/<id>-<n>.tex, and technique/tabs/list.tex. Degrees: [#|b]N with ' (octave up) or , (octave down);
| is a bar line. Default reference key: G (1 = G on the 3rd string, open/fret 0).
Chords above the tab: a token [ii-7] (Roman numeral and quality in ASCII: -7, 7, maj7,
h7 = half-diminished, o7, 7b9, 6, ...) before the note where the chord starts; the chord
name in the tab's key is printed under it.
Optional explicit string per note: 1,@6 = degree 1, octave down, on the 6th (low E) string;
give it for every note of a line or for none. '' and ,, are two octaves up/down.
Fingering (without @): the lowest position from the 2nd fret up (4-fret box, one-fret stretch) that plays
every note; within it, each note takes the string whose fret is nearest the box centre.
"""
import os, re, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAT = os.path.join(ROOT, "patterns"); OUT = os.path.join(PAT, "tabs")
TECH = os.path.join(ROOT, "technique")
OPEN = [64, 59, 55, 50, 45, 40]           # strings 1..6 (high E .. low E), MIDI
NAMES = ["e", "B", "G", "D", "A", "E"]
MAJOR = [0, 2, 4, 5, 7, 9, 11]
PC = {"C":0,"D":2,"E":4,"F":5,"G":7,"A":9,"B":11}
TOK = re.compile(r"([#b]*)(\d)('*|,*)(?:@([1-6]))?$")

def tonic(key):
    pc = (PC[key[0]] + key[1:].count('#') - key[1:].count('b')) % 12
    m = 48 + pc
    return m + 12 if m < 52 else m       # 1 between E3 and D#4

CHORD = re.compile(r"\[([b#]?)([ivIV]+)([^\]]*)\]$")
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7}
LETTERS = "CDEFGAB"

def quality(q):
    """Chord quality in ASCII (-7, 7, maj7, h7, o7, 7b9, 6, ...) as TeX."""
    for a, b in [("maj", r"\Delta"), ("o", r"\circ"), ("h", r"\text{\o}"),
                 ("b", r"\flat "), ("#", r"\sharp ")]:
        q = q.replace(a, b)
    return q

def chord_label(acc, rn, q, key):
    r"""[ii-7] -> Roman numeral (\ch) and the chord name in the tab's key (e.g. A-7)."""
    deg = ROMAN[rn.lower()]
    k = LETTERS.index(key[0]); letter = LETTERS[(k + deg - 1) % 7]
    pc = (PC[key[0]] + key[1:].count('#') - key[1:].count('b') + MAJOR[deg - 1]
          + acc.count('#') - acc.count('b')) % 12
    diff = (pc - PC[letter] + 6) % 12 - 6
    name = letter + {-2: r"$\flat\flat$", -1: r"$\flat$", 0: "", 1: r"$\sharp$", 2: r"$\sharp\sharp$"}[diff]
    roman = (r"\flat " if acc == "b" else r"\sharp " if acc == "#" else "") + rn
    tq = quality(q)
    rq = quality(q[1:] if q.startswith("-") else q)   # lower case numeral = minor: no minus sign
    return (rf"{{\renewcommand{{\chsize}}{{\scriptsize}}\ch{{{roman}}}{{{rq}}}}}",
            rf"{{\scriptsize\color{{black!55}}{name}$^{{{tq}}}$}}")

def function(semis, rn, q):
    """Name of an interval (semitones above the chord root) as a chord function."""
    minor = rn.islower() or q.startswith(("h", "o"))
    ext = any(c.isdigit() and c != "6" for c in q)          # 7th chord or extensions
    names = {0: "1", 1: "b9", 2: "9", 3: "b3" if minor else "#9", 4: "3",
             5: "11", 6: "b5" if q.startswith(("h", "o")) else "#11", 7: "5",
             8: "#5" if "+" in q else "b13", 9: ("13" if ext else "6") if not q.startswith("o") else "bb7",
             10: "b7", 11: "7"}
    n = names[semis % 12]
    return n.replace("b", r"$\flat$").replace("#", r"$\sharp$")

def parse(line, key, fns=False):
    out = []; cur = None
    kpc = PC[key[0]] + key[1:].count('#') - key[1:].count('b')
    for t in line.split():
        if t == "|": out.append("|"); continue
        c = CHORD.match(t)
        if c:
            acc, rn, q = c.groups()
            cur = (kpc + MAJOR[ROMAN[rn.lower()] - 1] + acc.count('#') - acc.count('b'), rn, q)
            out.append(("chord",) + chord_label(*c.groups(), key)); continue
        a, n, o, st = TOK.match(t).groups()
        midi = tonic(key) + MAJOR[int(n)-1] + a.count('#') - a.count('b') \
               + 12 * (o.count("'") - o.count(","))
        d = n
        for _ in range(o.count("'")): d = r"\hi{" + d + "}"
        for _ in range(o.count(",")): d = r"\lo{" + d + "}"
        label = r"\mel{" + a.replace('#', r'\sharp').replace('b', r'\flat') + d + "}"
        fn = function(midi - cur[0], cur[1], cur[2]) if (fns and cur) else None
        out.append((midi, label, int(st) - 1 if st else None, fn))
    return out

def finger(notes):
    notes = [n for n in notes if n != "|"]
    if notes and all(n[2] is not None for n in notes):     # explicit strings: 1@6 = on string 6
        res = [(n[2], n[0] - OPEN[n[2]]) for n in notes]
        bad = [r for r in res if r[1] < 0 or r[1] > 22]
        if bad: raise ValueError("note not playable on the given string: %r" % (bad,))
        return res
    if any(n[2] is not None for n in notes):
        raise ValueError("give a string (@s) for every note of the line, or for none")
    pitches = [n[0] for n in notes]
    for lo in list(range(2, 13)) + [1, 0]:        # box: frets lo..lo+3 (+1 stretch); avoid open strings
        hi = lo + 4; centre = lo + 1.5; res = []; ok = True
        for m in pitches:
            opts = [(s, m - OPEN[s]) for s in range(6) if lo <= m - OPEN[s] <= hi]
            if not opts: ok = False; break
            res.append(min(opts, key=lambda x: (abs(x[1] - centre), x[0])))
        if ok: return res
    raise ValueError("cannot finger %r" % pitches)

def tikz(line, key, fns=False, label=True):
    notes = parse(line, key, fns)
    pos = iter(finger([n for n in notes if n == "|" or n[0] != "chord"])); x = 0.6; items = []
    for n in notes:
        if n == "|": items.append(("bar", x)); x += 0.5; continue
        if n[0] == "chord": items.append(("chord", x, n[1], n[2])); continue
        s, f = next(pos); items.append(("note", x, s, f, n[1], n[3])); x += 0.8
    w = x + 0.1
    t = [r"\begin{tikzpicture}[x=1cm,y=0.28cm]"]
    for i in range(6):
        t.append(rf"\draw[black!40] (0,{-i}) -- ({w:.2f},{-i});")
        t.append(rf"\node[left,font=\tiny] at (0,{-i}) {{{NAMES[i]}}};")
    t.append(r"\draw[black!60] (0,0) -- (0,-5);" + rf"\draw[black!60] ({w:.2f},0) -- ({w:.2f},-5);")
    for it in items:
        if it[0] == "bar": t.append(rf"\draw[black!60] ({it[1]:.2f},0) -- ({it[1]:.2f},-5);")
        elif it[0] == "chord":
            t.append(rf"\node[anchor=south west,inner sep=0] at ({it[1] - 0.2:.2f},2.7) {{{it[2]}}};")
            t.append(rf"\node[anchor=south west,inner sep=0] at ({it[1] - 0.2:.2f},0.8) {{{it[3]}}};")
        else:
            _, xx, s, f, lab, fn = it
            if fn: t.append(rf"\node[font=\scriptsize\itshape] at ({xx:.2f},-8.0) {{{fn}}};")
            t.append(rf"\node[fill=white,inner sep=1pt,font=\footnotesize\bfseries] at ({xx:.2f},{-s}) {{{f}}};")
            t.append(rf"\node[font=\scriptsize] at ({xx:.2f},-6.4) {{{lab}}};")
    if fns:
        t.append(r"\node[left,font=\tiny\itshape,black!55] at (0,-6.4) {key};")
        t.append(r"\node[left,font=\tiny\itshape,black!55] at (0,-8.0) {chord};")
    t.append(r"\end{tikzpicture}")
    head = rf"{{\footnotesize\textit{{Guitar, key of {key}:}}}}\\[2pt]" + "\n" if label else ""
    return "% Generated by tools/tabs.py -- do not edit\n" + head + "\n".join(t) + "\n"

def write_tabs(src, cmd, path):
    """Write the tabs of every \\<cmd>[key]{...} in src to path(n). The "Guitar, key of ..."
    label is printed on the first tab of a box only, and again only if the key changes."""
    prev = None
    for i, m in enumerate(re.finditer(r"\\" + cmd + r"(?:\[(\w+)\])?\{([^}]*)\}", src), 1):
        key = m.group(1) or "G"
        open(path(i), "w").write(tikz(m.group(2), key, label=(key != prev))); prev = key

# Harmonic groups of the pattern book, in order: (id used in "% group: <id>", title)
GROUPS = [
    ("ii-v-i-major", r"Major ii--V--I"),
    ("ii-v-i-minor", r"Minor ii--V--i"),
    ("secondary-dominants", r"Secondary dominants"),
    ("chromatic", r"Chromatic motion and substitutions"),
    ("one-chord", r"Over one chord"),
    ("riffs", r"Riffs and phrases"),
]

# Groups of the technique part (technique/*.tex), in order
TECH_GROUPS = [
    ("scales-arpeggios", r"Scales and arpeggios"),
    ("progressions", r"Scales over progressions"),
]

def box_title(src, env):
    """Title (first argument) of \\begin{env}{...} in a pattern or technique file."""
    return re.search(r"\\begin\{" + env + r"\}\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}", src).group(1)

def technique():
    """Tabs of technique/*.tex and technique/tabs/list.tex (by group, alphabetical)."""
    out = os.path.join(TECH, "tabs"); os.makedirs(out, exist_ok=True); info = {}
    for p in sorted(glob.glob(os.path.join(TECH, "*.tex"))):
        tid = os.path.basename(p)[:-4]; src = open(p).read()
        write_tabs(src, "techtab", lambda i: os.path.join(out, f"{tid}-{i}.tex"))
        g = re.search(r"^% group: (\S+)", src, re.M)
        if not g or g.group(1) not in dict(TECH_GROUPS):
            raise SystemExit(f"technique/{tid}.tex: missing or unknown '% group:' line "
                             f"(one of: {', '.join(k for k, _ in TECH_GROUPS)})")
        info[tid] = (g.group(1), sortkey(box_title(src, "techbox")))
    with open(os.path.join(out, "list.tex"), "w") as f:
        f.write("% Generated by tools/tabs.py -- technique by group, alphabetical\n")
        for gid, gtitle in TECH_GROUPS:
            members = sorted((t for t in info if info[t][0] == gid), key=lambda t: info[t][1])
            if not members: continue
            f.write(f"\\techgroup{{{gtitle}}}\n")
            for tid in members: f.write(f"\\technique{{{tid}}}\n")
    return len(info)

def sortkey(title):
    """Plain-text sort key of a TeX title."""
    t = re.sub(r"\\[a-zA-Z]+", "", title)
    return re.sub(r"[^a-z0-9 ]", "", t.lower()).strip()

def main():
    os.makedirs(OUT, exist_ok=True)
    ids = []
    for p in sorted(glob.glob(os.path.join(PAT, "*.tex"))):
        pid = os.path.basename(p)[:-4]; ids.append(pid)
        write_tabs(open(p).read(), "patterntab", lambda i: os.path.join(OUT, f"{pid}-{i}.tex"))
    # Tabs in a tune's own exercises: \tunetab in tunes/<name>/practice.tex
    for p in sorted(glob.glob(os.path.join(ROOT, "tunes", "*", "practice.tex"))):
        tabs = list(re.finditer(r"\\tunetab(?:\[(\w+)\])?\{([^}]*)\}", open(p).read()))
        if not tabs: continue
        d = os.path.join(os.path.dirname(p), "tabs"); os.makedirs(d, exist_ok=True)
        for i, m in enumerate(tabs, 1):
            open(os.path.join(d, f"tab-{i}.tex"), "w").write(tikz(m.group(2), m.group(1) or "G", fns=True))
    # Pattern book: one chapter per harmonic group (GROUPS order), patterns alphabetical
    # by title inside each group; plus an alphabetical index of all patterns.
    info = {}
    for pid in ids:
        src = open(os.path.join(PAT, pid + ".tex")).read()
        g = re.search(r"^% group: (\S+)", src, re.M)
        if not g or g.group(1) not in dict(GROUPS):
            raise SystemExit(f"patterns/{pid}.tex: missing or unknown '% group:' line "
                             f"(one of: {', '.join(k for k, _ in GROUPS)})")
        title = box_title(src, "patternbox")
        info[pid] = (g.group(1), title, sortkey(title))
    with open(os.path.join(OUT, "list.tex"), "w") as f:
        f.write("% Generated by tools/tabs.py -- patterns by harmonic group, alphabetical\n")
        for gid, gtitle in GROUPS:
            members = sorted((p for p in ids if info[p][0] == gid), key=lambda p: info[p][2])
            if not members: continue
            f.write(f"\\patterngroup{{{gtitle}}}\n")
            for pid in members: f.write(f"\\pattern{{{pid}}}\n")
    with open(os.path.join(OUT, "index.tex"), "w") as f:
        f.write("% Generated by tools/tabs.py -- alphabetical index of patterns\n")
        f.write("\\chapter*{Index of patterns}\n\\addcontentsline{toc}{chapter}{Index of patterns}\n"
                "\\markboth{Index of patterns}{Index of patterns}\n\\begingroup\\parindent=0pt\n")
        for pid in sorted(ids, key=lambda p: info[p][2]):
            g, title, _ = info[pid]
            f.write(f"{title} {{\\footnotesize\\textit{{({dict(GROUPS)[g]})}}}}"
                    f"\\dotfill\\ \\pageref{{pat:{pid}}}\\par\\smallskip\n")
        f.write("\\endgroup\n")
    print(len(ids), "patterns,", technique(), "technique")

if __name__ == "__main__":
    main()
