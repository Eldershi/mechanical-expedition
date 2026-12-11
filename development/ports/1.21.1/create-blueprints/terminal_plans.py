"""Build terminal schematics from the MBD2 layouts and the survey balloon hull."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from build import encode, palette_entry, solid_structure

ROOT = Path(__file__).resolve().parent
INDUSTRY = ROOT.parent / "world-server/brass-industry"
sys.path.insert(0, str(INDUSTRY.parent / "space"))
from build_structures import build_layouts, property_pairs


def standard_machines():
    layouts = json.loads((INDUSTRY / "structures.json").read_text())
    # These controllers have their own construction geometry in build.py.
    for key in ("electrolytic_cell", "hydropress", "shaft_furnace", "trading_station"):
        del layouts[key]
    alternatives = json.loads((INDUSTRY / "structure-alternatives.json").read_text())
    with TemporaryDirectory() as temp:
        fixtures = build_layouts(Path(temp), "expedition_industry", layouts, lambda *_: None, alternatives)
    for name, cells in fixtures.items():
        layers = layouts[name]["layout"]
        size = len(layers[0][0]), len(layers), len(layers[0])
        blocks = []
        for x, y, z, state in cells:
            block, props = property_pairs(state)
            if block == "expedition_industry:" + name:
                props["facing"] = "north"
            blocks.append(((x, y, z), palette_entry(block, props)))
        yield name, solid_structure(size, blocks)


def survey_balloon():
    """Construction plan. Super-glue, assembly and burner tuning happen in-world."""
    blocks = {}

    def place(x, y, z, name, **properties):
        pos = (x + 4, y, z + 4)
        if pos in blocks:
            raise ValueError(f"Overlapping balloon blocks at {pos}")
        blocks[pos] = palette_entry(name, properties)

    for x in range(-2, 3):
        for z in range(-1, 2):
            place(x, 0, z, "minecraft:spruce_planks")
    for x in (-2, 2):
        for z in (-1, 1):
            for y in range(1, 4):
                place(x, y, z, "minecraft:spruce_fence")
        place(x, 1, 0, "minecraft:spruce_fence")
    for x in (-1, 1):
        place(x, 1, 0, "create:red_seat")
    place(0, 1, 0, "aeronautics:adjustable_burner", powered="false", variant="fire")
    place(0, 1, 1, "create:analog_lever", face="floor", facing="south")
    place(0, 1, -1, "simulated:physics_assembler", face="floor", facing="north")

    # Take the exterior of a stepped octagonal volume, keeping a central inlet
    # directly above the burner and solid contact with all four suspension posts.
    volume = set()
    for y, radius in enumerate((2, 3, 4, 4, 4, 4, 3, 2), start=4):
        for x in range(-radius, radius + 1):
            for z in range(-radius, radius + 1):
                if abs(x) + abs(z) <= radius + (radius + 1) // 2:
                    volume.add((x, y, z))
    for x, y, z in sorted(volume):
        if (x, y, z) == (0, 4, 0):
            continue
        if all((x + dx, y + dy, z + dz) in volume
               for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)):
            continue
        color = "orange" if y in (4, 11) or x == 0 or z == 0 else "white"
        place(x, y, z, f"aeronautics:{color}_envelope")
    return solid_structure((9, 12, 9), blocks.items())


if __name__ == "__main__":
    destination = ROOT / "schematics"
    for name, template in [*standard_machines(), ("survey_balloon", survey_balloon())]:
        (destination / f"Expedition_CMI_{name}.nbt").write_bytes(encode(template))
