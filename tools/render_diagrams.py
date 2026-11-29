"""Render every docs/diagrams/*.puml to PNG through the Kroki web service.

Usage: python tools/render_diagrams.py [name ...]
Only the diagram text is sent; the shared look is added here so the .puml files stay short.
"""
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "diagrams"
OUT = SRC / "png"

STYLE = """
skinparam backgroundColor white
skinparam dpi 160
skinparam defaultFontName Arial
skinparam defaultFontSize 12
skinparam shadowing false
skinparam roundCorner 6
skinparam ArrowColor #5C5650
skinparam ClassBorderColor #161412
skinparam ClassBackgroundColor #FFFFFF
skinparam ClassHeaderBackgroundColor #F7F5F2
skinparam EntityBorderColor #161412
skinparam EntityBackgroundColor #FFFFFF
skinparam StateBorderColor #161412
skinparam StateBackgroundColor #F7F5F2
skinparam UsecaseBorderColor #B42318
skinparam UsecaseBackgroundColor #FFFFFF
skinparam ActorBorderColor #161412
skinparam PackageBorderColor #8C857E
skinparam ComponentBorderColor #161412
skinparam ComponentBackgroundColor #FFFFFF
skinparam DatabaseBorderColor #161412
skinparam SequenceLifeLineBorderColor #8C857E
skinparam SequenceParticipantBorderColor #161412
skinparam SequenceParticipantBackgroundColor #F7F5F2
skinparam SequenceGroupBorderColor #B42318
skinparam NoteBackgroundColor #FEF3D6
skinparam NoteBorderColor #FDB022
skinparam TitleFontSize 14
"""


def render(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    text = "\n".join([lines[0], STYLE] + lines[1:])
    req = urllib.request.Request("https://kroki.io/plantuml/png", data=text.encode("utf-8"),
                                 headers={"Content-Type": "text/plain", "User-Agent": "diagram-render"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
    (OUT / (path.stem + ".png")).write_bytes(data)
    return len(data)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    names = sys.argv[1:]
    for p in sorted(SRC.glob("*.puml")):
        if names and p.stem not in names:
            continue
        try:
            print("%-30s %7d bytes" % (p.stem, render(p)))
        except Exception as e:  # keep going, show which one failed
            print("%-30s FAILED %s" % (p.stem, e))
