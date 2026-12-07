"""Add slide transitions and staggered entrance builds to the ScanShield deck.

pptxgenjs writes neither, and python-pptx has no API for either, so this works on the
packed XML directly: both <p:transition> and <p:timing> are children of <p:sld> that sit
after <p:clrMapOvr>, so each can be appended just before the closing tag. Text insertion
rather than an XML round-trip, because re-serialising OOXML rewrites namespace prefixes
and PowerPoint then refuses the file.

Shapes are grouped for the build by the gNN_ prefix the generator put in their names: one
step per group, so a card's panel, icon, heading and body arrive together rather than as
four separate clicks. Anything without that prefix — titles, footers, slide numbers — is
on the slide from the moment it appears, which is what you want for a title.

Usage:  python animate.py deck.pptx
"""
import re
import shutil
import sys
import zipfile
from collections import OrderedDict
from pathlib import Path

# Transitions, cycled across the deck. Section dividers get the showy ones; content
# slides get quieter ones so the build is what draws the eye.
CONTENT_TRANS = [
    '<p:fade/>', '<p:push dir="u"/>', '<p:wipe dir="d"/>', '<p:fade/>',
    '<p:push dir="l"/>', '<p:wipe dir="r"/>', '<p:fade/>', '<p:cover dir="u"/>',
]
SECTION_TRANS = '<p:zoom dir="in"/>'
TITLE_TRANS = '<p:fade/>'

# Entrance effects, cycled within a slide so a long build does not look mechanical.
FILTERS = ["fade", "wipe(up)", "fade", "wipe(right)", "fade", "barn(inVertical)"]

STEP_MS = 320          # gap between build steps
EFFECT_MS = 450        # how long each element takes to arrive
MAX_STEPS = 14         # past this the build outlasts the sentence it illustrates


def shapes_by_group(xml):
    """Ordered {group number: [shape ids]} from the gNN_ names the generator wrote."""
    groups = OrderedDict()
    for sid, name in re.findall(r'<p:cNvPr id="(\d+)" name="([^"]*)"', xml):
        m = re.match(r"^g(\d+)_", name)
        if not m:
            continue
        groups.setdefault(int(m.group(1)), []).append(sid)
    return OrderedDict(sorted(groups.items()))


def build_timing(groups):
    """One <p:par> per group, the first on slide entry and the rest after the previous."""
    if not groups:
        return ""
    cid = [9]                                   # ids 1-8 are used by the frame below

    def nid():
        cid[0] += 1
        return cid[0]

    steps, blds, order = [], [], 0
    for gi, (_, ids) in enumerate(groups.items()):
        if gi >= MAX_STEPS:
            break
        filt = FILTERS[gi % len(FILTERS)]
        delay = 0 if gi == 0 else STEP_MS
        node = "afterEffect" if gi else "withEffect"
        inner = []
        for sid in ids:
            inner.append(
                f'<p:par><p:cTn id="{nid()}" presetID="10" presetClass="entr" '
                f'presetSubtype="0" fill="hold" grpId="0" nodeType="withEffect">'
                f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                f'<p:set><p:cBhvr><p:cTn id="{nid()}" dur="1" fill="hold">'
                f'<p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
                f'<p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl>'
                f'<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>'
                f'</p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
                f'<p:animEffect transition="in" filter="{filt}"><p:cBhvr>'
                f'<p:cTn id="{nid()}" dur="{EFFECT_MS}"/>'
                f'<p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
                f'</p:childTnLst></p:cTn></p:par>')
            blds.append(f'<p:bldP spid="{sid}" grpId="0"/>')
        steps.append(
            f'<p:par><p:cTn id="{nid()}" fill="hold">'
            f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst>'
            f'<p:childTnLst><p:par><p:cTn id="{nid()}" fill="hold" nodeType="{node}">'
            f'<p:stCondLst><p:cond delay="0"/></p:stCondLst>'
            f'<p:childTnLst>{"".join(inner)}</p:childTnLst></p:cTn></p:par>'
            f'</p:childTnLst></p:cTn></p:par>')
        order += 1

    return (
        '<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" '
        'nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek">'
        '<p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
        f'{"".join(steps)}'
        '</p:childTnLst></p:cTn>'
        '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl>'
        '</p:cond></p:prevCondLst>'
        '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl>'
        '</p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>'
        f'<p:bldLst>{"".join(blds)}</p:bldLst></p:timing>')


def main():
    deck = Path(sys.argv[1])
    work = deck.parent / "_anim_tmp"
    if work.exists():
        shutil.rmtree(work)
    with zipfile.ZipFile(deck) as z:
        names = z.namelist()
        z.extractall(work)

    slide_files = sorted(
        (work / "ppt" / "slides").glob("slide*.xml"),
        key=lambda p: int(re.search(r"\d+", p.name).group()))
    report = []
    for i, f in enumerate(slide_files):
        xml = f.read_text(encoding="utf-8")
        if "<p:transition" in xml:
            continue
        is_section = "SECTION" in xml or re.search(r'name="g0\d_secnum', xml) is not None
        if i == 0:
            trans = TITLE_TRANS
        elif is_section:
            trans = SECTION_TRANS
        else:
            trans = CONTENT_TRANS[i % len(CONTENT_TRANS)]
        groups = shapes_by_group(xml)
        block = (f'<p:transition spd="med" advClick="1">{trans}</p:transition>'
                 + build_timing(groups))
        xml = xml.replace("</p:sld>", block + "</p:sld>")
        f.write_text(xml, encoding="utf-8")
        report.append((f.name, trans.strip("<>/ ").split()[0].lstrip("p:"),
                       min(len(groups), MAX_STEPS)))

    out = deck.with_suffix(".tmp.pptx")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:                           # keep the original part order
            z.write(work / n, n)
    out.replace(deck)
    shutil.rmtree(work)
    for name, t, n in report:
        print(f"  {name:<14} transition={t:<6} build steps={n}")
    print(f"animated {len(report)} slides")


if __name__ == "__main__":
    main()
