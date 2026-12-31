"""Limit a NeoTerraForged preset to the Overworld.

A preset replaces vanilla density functions for every dimension. Other dimensions then
request NeoTerraForged data that exists only in the Overworld, and generating a chunk stops
the server. This tool moves the preset's functions to a private namespace that only its
Overworld noise settings use. Overworld terrain stays the same.
"""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


DENSITY_DIRECTORY = "worldgen/density_function"
SETTINGS_FILE = "data/minecraft/worldgen/noise_settings/overworld.json"
NAMESPACE = "expedition_overworld_terrain"


def density_functions(archive, namespace):
    prefix = f"data/{namespace}/{DENSITY_DIRECTORY}/"
    return {
        f"{namespace}:{name.removeprefix(prefix).removesuffix('.json')}": json.loads(archive.read(name))
        for name in archive.namelist()
        if name.startswith(prefix) and name.endswith(".json")
    }


def isolate(router, original, overrides, namespace):
    """Point a noise router at private copies of the overridden density functions it uses."""
    files = {}
    resolved = {}

    def convert(value):
        if isinstance(value, dict):
            return {key: convert(child) for key, child in value.items()}
        if isinstance(value, list):
            return [convert(child) for child in value]
        if not isinstance(value, str) or value not in original:
            return value
        if value in resolved:
            return resolved[value]

        definition = original[value]
        converted = convert(definition)
        if value in overrides or converted != definition:
            name = value.replace(":", "/", 1)
            files[f"data/{namespace}/{DENSITY_DIRECTORY}/{name}.json"] = converted
            resolved[value] = f"{namespace}:{name}"
        else:
            resolved[value] = value
        return resolved[value]

    return convert(router), files


def scope_preset(vanilla_path, preset_path, output_path):
    with ZipFile(vanilla_path) as vanilla, ZipFile(preset_path) as preset:
        overrides = density_functions(preset, "minecraft")
        if not overrides:
            raise ValueError("The preset does not override any vanilla density functions")
        original = density_functions(vanilla, "minecraft") | overrides
        settings = json.loads(preset.read(SETTINGS_FILE))
        settings["noise_router"], files = isolate(settings["noise_router"], original, overrides, NAMESPACE)
        moved = {f"data/minecraft/{DENSITY_DIRECTORY}/{name.split(':', 1)[1]}.json" for name in overrides}

        for name in preset.namelist():
            if name.endswith(".json") and name not in moved and name != SETTINGS_FILE:
                payload = preset.read(name).decode("utf-8")
                if any(f'"{function}"' in payload for function in overrides):
                    raise ValueError(f"{name} also uses a density function that the preset overrides")

        with ZipFile(output_path, "x") as output:
            for entry in preset.infolist():
                if entry.filename in moved:
                    continue
                payload = preset.read(entry.filename)
                if entry.filename == SETTINGS_FILE:
                    payload = json.dumps(settings, ensure_ascii=False, indent=2) + "\n"
                output.writestr(entry, payload, ZIP_DEFLATED)
            for name, value in sorted(files.items()):
                output.writestr(ZipInfo(name), json.dumps(value, ensure_ascii=False, indent=2) + "\n", ZIP_DEFLATED)
    print(f"Moved {len(moved)} density functions out of the vanilla namespace in {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--vanilla", type=Path, required=True, help="Minecraft 1.21.1 server resources JAR")
    parser.add_argument("--preset", type=Path, required=True, help="NeoTerraForged preset ZIP installed in this world")
    parser.add_argument("--output", type=Path, required=True, help="New preset ZIP")
    args = parser.parse_args()
    scope_preset(args.vanilla, args.preset, args.output)
