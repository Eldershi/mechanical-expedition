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


def plan_color(name):
    colors = {
        "light_gray": "a0a49b", "light_blue": "58b7dc", "gray": "595e65", "black": "373442",
        "dark_oak": "68472d", "spruce": "97683d", "acacia": "bf6642", "oak": "c19a60",
        "birch": "ded098", "white": "eee8db", "pink": "ed99af", "brown": "906042",
        "purple": "9651c0", "magenta": "b054b6", "cyan": "328d9a", "red": "b34135",
        "orange": "e68436", "yellow": "f1be37", "lime": "8db947", "green": "62743d",
        "blue": "475697", "cherry": "dca19b", "deepslate": "555765", "blackstone": "493d4d",
        "brick": "aa6251", "sandstone": "dac895", "quartz": "efe8df", "terracotta": "b3684b",
        "water": "5299c9", "grass": "83a24a", "dirt": "94684d", "lantern": "ffc664",
        "railway_casing": "5a5758", "industrial_iron": "64676d", "andesite_casing": "a89c8d",
        "brass_casing": "c89143", "copycat": "99beb6", "stone": "959699",
    }
    block = name.partition(":")[2]
    if "leaves" in block:
        return (233, 172, 189) if "cherry" in block else (92, 141, 62)
    if "glass" in block:
        return (151, 204, 218)
    for token, color in colors.items():
        if block.startswith(token) or ("_" + token) in block:
            return tuple(bytes.fromhex(color))
    return material(name)


def diagram(row, plans=PLANS):
    data = nbtlib.load(plans / row["schematic"])
    assert list(data["size"]) == row["bounds"]
    cells = {}
    for b in data["blocks"]:
        name = str(data["palette"][int(b["state"])]["Name"])
        if name not in ("minecraft:air", "minecraft:structure_void"):
            if row.get("localPlan") and "nbt" in b:
                finish = b["nbt"]
                name = str(finish.get("Material", {}).get("Name", name))
                for part in finish.get("material_data", {}).values():
                    if "material" in part:
                        name = str(part["material"].get("Name", name))
                        break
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

    tint = plan_color if row.get("localPlan") else material
    palette = {name: tint(name) for name in set(cells.values())}
    out = Image.new("RGBA", size)
    draw = ImageDraw.Draw(out)
    for (x,y,z),name in sorted(cells.items(),key=lambda e:e[0][0]+e[0][1]-e[0][2]):
        col = palette[name]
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
        if not row.get("localPlan"):
            export.png(namespace, f"gui/works/plans/{name}", diagram(row))
        rules.append(f".trade-plan .trade-plan-{name} {{ background: "
                     f"sprite({namespace}:textures/gui/works/plans/{name}.png); }}")
    return "\n".join(rules) + "\n"
