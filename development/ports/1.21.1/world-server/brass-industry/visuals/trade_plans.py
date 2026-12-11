"""Orthographic preview of the actual blocks in each sold Create schematic."""
import json
from pathlib import Path

import nbtlib
from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parents[1]
PLANS = BASE.parents[1] / "create-blueprints/schematics"
TRADE = BASE / "overlay/kubejs/data/expedition_industry/trade"


def material(name):
    if name.startswith("expedition_industry:"):
        return (96, 221, 211)
    for token, color in (
        ("white_envelope", (251, 242, 210)), ("orange_envelope", (235, 131, 58)),
        ("seat", (190, 70, 44)), ("spruce", (172, 121, 70)), ("copper", (213, 123, 77)),
        ("scoria", (150, 103, 100)), ("brass", (246, 195, 97)), ("burner", (255, 160, 78)),
        ("glass", (170, 224, 240)), ("fluid", (150, 193, 210)), ("pipe", (227, 143, 94)),
        ("tank", (94, 143, 170)), ("green", (103, 162, 122)), ("casing", (182, 175, 151)),
        ("girder", (131, 148, 157)), ("plating", (173, 184, 184)), ("shaft", (190, 199, 202)),
    ):
        if token in name:
            return color
    return (156, 166, 171)


def diagram(row):
    data = nbtlib.load(PLANS / row["schematic"])
    assert list(data["size"]) == row["bounds"]
    cells = {}
    for b in data["blocks"]:
        name = str(data["palette"][int(b["state"])]["Name"])
        if name not in ("minecraft:air", "minecraft:structure_void"):
            cells[tuple(int(x) for x in b["pos"])] = name
    # Front is north. Sort by depth, then omit shared interior faces.
    def project(x, y, z):
        return (x + z, (x - z) * .5 - y * 1.12)

    size = 150, 78
    points = [project(x+i, y+j, z+k) for x,y,z in cells for i in (0,1) for j in (0,1) for k in (0,1)]
    left, top = map(min, zip(*points))
    right, bottom = map(max, zip(*points))
    scale = min(128 / (right-left), 69 / (bottom-top))
    def screen(x, y, z):
        a,b = project(x,y,z)
        return (round(75+(a-(left+right)/2)*scale),round(39+(b-(top+bottom)/2)*scale))

    out = Image.new("RGBA", size)
    draw = ImageDraw.Draw(out)
    for (x,y,z),name in sorted(cells.items(),key=lambda e:e[0][0]+e[0][1]-e[0][2]):
        col = material(name)
        for normal,light,corners in (
            ((0,0,-1),.86,((0,0,0),(1,0,0),(1,1,0),(0,1,0))),
            ((1,0,0),.64,((1,0,0),(1,0,1),(1,1,1),(1,1,0))),
            ((0,1,0),1.12,((0,1,0),(1,1,0),(1,1,1),(0,1,1))),
        ):
            if (x+normal[0],y+normal[1],z+normal[2]) in cells:
                continue
            face = [screen(x+i,y+j,z+k) for i,j,k in corners]
            ink = tuple(min(255, round(c*light)) for c in col)
            draw.polygon(face, ink, outline=tuple(round(c*.64) for c in ink) if scale>=3.9 else None)
    return out


def add_plan_art(export, namespace):
    rows = json.loads((TRADE / "catalog.json").read_text())
    rules = []
    for row in rows:
        if "schematic" not in row:
            continue
        name = row["key"]
        export.png(namespace, f"gui/works/plans/{name}", diagram(row))
        rules.append(f".trade-plan .trade-plan-{name} {{ background: "
                     f"sprite({namespace}:textures/gui/works/plans/{name}.png); }}")
    return "\n".join(rules) + "\n"
