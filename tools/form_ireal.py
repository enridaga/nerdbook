#!/usr/bin/env python3
"""iReal Pro charts for every tune, derived from its form grid (tunes/<name>/form.tex).

The form is the only source of the chords: Roman numerals are converted to chord
names in the tune's first key. Main changes -> "main changes" and "all keys" charts;
if the form has a grey row of alternative changes (\\alt{...}), a "secondary
changes" chart too. Repeats with 1st/2nd endings are written out in full.
Optional settings in tune.tex, as comments:  % ireal-style: Ballad
Run by make.sh; writes ireal/*.html and tunes/<name>/ireal-files.tex (see ireal.py).
"""
import os, re, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ireal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7}
SECTION_MARKS = {"A", "B", "C", "D"}

def groups(s, i, n):
    """n brace groups starting at s[i] (after optional spaces); returns (list, end)."""
    out = []
    for _ in range(n):
        while s[i] == " ": i += 1
        assert s[i] == "{", s[i:i+30]
        d = 0; j = i
        while True:
            if s[j] == "{": d += 1
            elif s[j] == "}":
                d -= 1
                if d == 0: break
            j += 1
        out.append(s[i+1:j]); i = j + 1
    return out, i

def split_top(s, sep):
    """Split s on sep outside braces."""
    parts, d, cur, i = [], 0, "", 0
    while i < len(s):
        c = s[i]
        if c == "{": d += 1
        elif c == "}": d -= 1
        if d == 0 and s.startswith(sep, i):
            parts.append(cur); cur = ""; i += len(sep); continue
        cur += c; i += 1
    parts.append(cur)
    return parts

def quality(q, minor):
    q = q.replace(r"\text{\o}", "h").replace(r"\circ", "o").replace(r"\Delta", "^") \
         .replace(r"\flat", "b").replace(r"\sharp", "#").replace(" ", "") \
         .replace("(", "").replace(")", "")
    if q.startswith(("h", "o")): return q
    if not minor: return q
    return "-" + q

def chords_in(cell, skip_paren):
    """Chords (degree, quality[, bass]) in a cell. skip_paren: leave out chords in ( )."""
    out, depth, i = [], 0, 0
    while i < len(cell):
        c = cell[i]
        if c == "(": depth += 1
        elif c == ")": depth -= 1
        m = re.match(r"\\chx?(?![a-zA-Z])", cell[i:])
        if m:
            (rn, q), j = groups(cell, i + m.end(), 2)
            acc = "b" if r"\flat" in rn else "#" if r"\sharp" in rn else ""
            r = re.sub(r"\\(flat|sharp)", "", rn).strip()
            ch = [acc + str(ROMAN[r.lower()]), quality(q, r.islower())]
            b = re.match(r"/(\$\\natural\$|\$\\flat\$|\$\\sharp\$)?(\d)", cell[j:])
            if b:   # bass: interval above the chord root (7 = minor 7th, natural 7 = major 7th)
                n = int(b.group(2)); acc_b = b.group(1) or ""
                semis = ireal.MAJOR[n - 1] + {"$\\flat$": -1, "$\\sharp$": 1}.get(acc_b, 0)
                if n == 7 and "natural" not in acc_b: semis -= 1
                if n == 3 and r.islower(): semis -= 1
                rn_ = ROMAN[r.lower()]
                step = (rn_ - 1 + n - 1) % 7 + 1
                tot = ireal.MAJOR[rn_ - 1] + (acc == "#") - (acc == "b") + semis
                d = (tot - ireal.MAJOR[step - 1] + 6) % 12 - 6
                ch.append(("#" * d if d > 0 else "b" * -d) + str(step)); j += b.end()
            if not (skip_paren and depth > 0): out.append(tuple(ch))
            i = j; continue
        i += 1
    if skip_paren and not out:            # only bracketed chords: take them
        return chords_in(cell, False)
    return out

def parse(form):
    """Bars of a form environment: list of dicts with chords, alt, label, markers."""
    bars = []
    for system in split_top(form, r"\hline"):
        rows = [r for r in split_top(system, r"\\") if r.strip()]
        mel = chd = alt = None
        for row in rows:
            cells = split_top(row, "&")
            if r"\multicolumn" in row:
                lab = cells[0].strip()
                m = re.search(r"as first (\w)", row)
                if m: bars.append({"copy": m.group(1), "label": lab})
                continue
            if len(cells) != 5: continue
            if r"\mel" in row and mel is None: mel = cells
            elif r"\alt" in row: alt = cells
            elif r"\ch" in row and chd is None: chd = cells
        if chd is None and mel is None: continue
        label = (mel or chd)[0].strip()
        for k in range(1, 5):
            mc = mel[k] if mel else ""; cc = chd[k] if chd else ""
            ac = alt[k] if alt else ""
            if not (mc.strip() or cc.strip() or ac.strip()): continue   # placeholder (endings row)
            both = mc + cc
            first_alt = split_top(ac, r"\newline")[0]
            bars.append({
                "label": label if k == 1 else "",
                "chords": chords_in(cc, False),
                "alt": chords_in(first_alt, True) if first_alt.strip() else None,
                "end1": "1.}" in both, "end2": "2.}" in both,
                "repeat": r":$\|$" in both,
                "start_repeat": r"\|:" in both or r"$\|$:" in both})
            label = ""
    return bars

def unroll(bars):
    """Write out the 1st/2nd endings; copy sections given as 'as first A'."""
    e1 = next((i for i, b in enumerate(bars) if b.get("end1")), None)
    e2 = next((i for i, b in enumerate(bars) if b.get("end2")), None)
    r = next((i for i, b in enumerate(bars) if b.get("repeat")), None)
    if e1 is not None and e2 is not None and r is not None:
        rs = next((i for i, b in enumerate(bars) if b.get("start_repeat")), 0)
        bars = bars[:r+1] + bars[rs:e1] + bars[e2:]
    out = []
    for b in bars:
        if "copy" in b:
            start = next(i for i, x in enumerate(out) if x["label"] == b["copy"])
            end = next((i for i in range(start + 1, len(out)) if out[i]["label"]), len(out))
            seg = [dict(x) for x in out[start:end]]
            seg[0]["label"] = b["label"]
            out += seg
        else:
            out.append(b)
    return out

def tune_info(name):
    tex = open(os.path.join(ROOT, "tunes", name, "tune.tex")).read()
    i = tex.index(r"\tune{") + 5
    (title, authors, year, keys, form), _ = groups(tex, i, 5)
    title = title.replace(r"\ldots", "").strip()
    first = re.split(r"\s*\(|,| and ", authors)[0].strip().split()
    composer = " ".join(first[-1:] + first[:-1])
    k = keys.split(",")[0].replace(r"$\flat$", "b").replace(r"$\sharp$", "#").strip()
    minor = "minor" in k
    key = k.split()[0]
    m = re.search(r"%\s*ireal-style:\s*(.+)", tex)
    style = m.group(1).strip() if m else "Medium Swing"
    return title, composer, key, key + ("-" if minor else ""), style

def build(name):
    d = os.path.join(ROOT, "tunes", name)
    src = open(os.path.join(d, "form.tex")).read()
    forms = re.findall(r"\\begin\{form\}(.*?)\\end\{form\}", src, re.S)
    if not forms: return []
    bars = unroll(parse(forms[0]))          # first form only (a coda form is left out)
    main, alt, prev = [], {}, None
    for n, b in enumerate(bars, 1):
        ch = b["chords"] or prev
        if not ch: raise SystemExit(f"{name}: bar {n} has no chord")
        main.append(ch); prev = ch
        if b["alt"]: alt[n] = b["alt"]
    sections, cur = [], None
    for b in bars:
        lab = b["label"] if b["label"] in SECTION_MARKS else ("" if b["label"] else None)
        if lab is not None or not sections: sections.append([lab or "", 0])
        sections[-1][1] += 1
    title, composer, key, ikey, style = tune_info(name)
    ex = ["all-keys", "main"] + (["secondary"] if alt else [])
    return ireal.build(d, title, composer, style, key, main, alt,
                       [tuple(s) for s in sections], ex, ireal_key=ikey)

def main():
    names = re.findall(r"^\\tuneinclude\{([^}]+)\}", open(os.path.join(ROOT, "tunes.tex")).read(), re.M)
    for n in names:
        files = build(n)
        print(n, len(files), "files")

if __name__ == "__main__":
    main()
