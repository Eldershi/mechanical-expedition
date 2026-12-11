#!/usr/bin/env python3
"""Generate the NeoForge industrial structure and recipe-type definitions."""

import argparse
import copy
import json
from pathlib import Path
import sys

from nbtlib import Byte, Compound, Int, List, String

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "space"))
from build_structures import MACHINES, build_layouts, predicate_for, write
import alloy_furnace
from hydropress import pattern as hydropress
from worksites import pattern as worksites
sys.path.insert(0, str(HERE.parent))
from recipe_ui import recipe_ui
from visuals.configure import MACHINES as STYLED_MACHINES, TRADE_SLOT_COUNT, configure_visuals, jei_ui

NAMESPACE = "expedition_industry"
FLUID_INPUT = {"alloy_furnace", "electro_hydro_resonant_tower", "electrolytic_cell",
               "huge_crusher", "hydropress", "infinity_fetching_pool", "large_difference_engine", "shaft_furnace"}
FLUID_OUTPUT = {"alloy_furnace", "condenser", "electro_hydro_resonant_tower", "electrolytic_cell",
                "infinity_fetching_pool", "shaft_furnace"}


def node(kind, data, index):
    return Compound({"type": String(kind), "index": Int(index), "data": Compound(data)})


def row(template, item_counts, kind):
    indexed = [f"ui:{name}_{i}" for name, count in item_counts for i in range(count)]
    children = List[Compound]([node(kind, {"id": String(name)}, i) for i, name in enumerate(indexed)])
    return node("element", {"children": children, "classes": List[String]([String("radar-slots")])},
                len(template["children"]))


def configure(machine_name, definition):
    settings = definition["recipeLogicSettings"]
    settings["recipeType"] = String(f"{NAMESPACE}:{machine_name}")
    settings["consumeInputsAfterWorking"] = Byte(1)
    machine = definition["machineSettings"]
    originals = {str(t["name"]): t for t in machine["traitDefinitions"]}
    item_count = TRADE_SLOT_COUNT if machine_name == "trading_station" else 4
    rows = [("item_input", item_count), ("item_output", item_count)]
    for name, count in rows:
        originals[name]["slotSize"] = Int(count)
        originals[name]["slotLimit"] = Int(64)
    energy = originals["forge_energy_storage"]
    energy["capacity"] = Int(256_000)
    energy["maxReceive"] = Int(8_000)
    traits = [originals[name] for name, _ in rows] + [energy]
    fluids = []
    for suffix, io, names in (("input", "IN", FLUID_INPUT), ("output", "OUT", FLUID_OUTPUT)):
        if machine_name in names:
            name = f"fluid_{suffix}"
            fluids.append((name, 2))
            traits.append(Compound({
                "type": String("fluid_tank"), "name": String(name), "tankSize": Int(2),
                "capacity": Int(16_000), "allowSameFluids": Byte(0),
                "guiIO": String("BOTH" if suffix == "input" else "OUT"),
                "recipeHandlerIO": String(io),
                "capabilityIO": Compound({face: String(io) for face in energy["capabilityIO"]}),
            }))
    machine["traitDefinitions"] = List[Compound](traits)
    machine["hasUI"] = Byte(1)
    template = machine["uiTemplate"]["template"]
    children = template["children"]
    del children[1]
    children.insert(1, row(template, rows, "item-slot"))
    if fluids:
        children.insert(2, row(template, fluids, "fluid-slot"))
    for i, child in enumerate(children):
        child["index"] = Int(i)
    children[0]["data"]["text"]["translate"] = String(f"block.{NAMESPACE}.{machine_name}")
    definition["itemProperties"]["creativeTab"]["enable"] = Byte(0)
    if machine_name in STYLED_MACHINES:
        configure_visuals(machine_name, definition, machine_name in FLUID_INPUT, machine_name in FLUID_OUTPUT)


def build(output):
    layouts = json.loads((HERE / "structures.json").read_text())
    alternatives = json.loads((HERE / "structure-alternatives.json").read_text())
    pattern, controller_boxes = alloy_furnace.layout_entry(layouts)
    press_pattern, press_boxes = hydropress.layout_entry(layouts)
    sites = worksites.prepare(layouts)
    for name in layouts:
        definition = Compound({
            "registryName": String(f"{NAMESPACE}:{name}"), "requireFuelForWorking": Byte(0),
            "isXEIVisible": Byte(1), "isProxyRecipeXEIVisible": Byte(0),
            "builtinRecipes": Compound(), "icon": Compound({
                "type": String("item"), "items": List[Compound]([
                    Compound({"id": String(f"{NAMESPACE}:{name}"), "count": Int(1)})
                ])
            }),
        })
        ui = recipe_ui(fluid_in=2 if name in FLUID_INPUT else 0,
                       fluid_out=2 if name in FLUID_OUTPUT else 0)
        if name in STYLED_MACHINES:
            ui = jei_ui(name, ui, 2 if name in FLUID_INPUT else 0, 2 if name in FLUID_OUTPUT else 0)
        write(output, MACHINES.parent / "recipe_type" / f"expedition_{name}.rt",
              {"data": Compound({"recipe_type": definition, "ui": ui})})
    def configure_definition(name, definition):
        configure(name, definition)
        if name == alloy_furnace.MACHINE:
            alloy_furnace.configure_controller(definition, controller_boxes)
        if name == hydropress.MACHINE:
            hydropress.configure_controller(definition, press_boxes)
        if name in sites:
            worksites.configure_controller(name, definition, sites[name][1])

    fixtures = build_layouts(output, NAMESPACE, layouts, configure_definition, alternatives)
    alloy_furnace.apply_pattern(output, MACHINES / "alloy_furnace.mb", pattern, predicate_for, write)
    hydropress.apply_pattern(output, MACHINES / "hydropress.mb", press_pattern, predicate_for, write)
    for name, (config, _) in sites.items():
        worksites.apply_pattern(output, MACHINES / f"{name}.mb", config, predicate_for, write)
    return fixtures


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("output", type=Path)
    args.add_argument("--fixtures", type=Path)
    options = args.parse_args()
    result = build(options.output)
    if options.fixtures:
        options.fixtures.write_text(json.dumps(result, indent=2) + "\n")
