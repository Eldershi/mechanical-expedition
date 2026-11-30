"""Build a world datapack that isolates The Other from NeoTerraForged density overrides."""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


DENSITY_DIRECTORY = "worldgen/density_function"
SETTINGS_FILE = "data/allthemodium/worldgen/noise_settings/the_other.json"
NAMESPACE = "expedition_other_terrain"


def density_functions(archive, namespace):
    prefix = f"data/{namespace}/{DENSITY_DIRECTORY}/"
    return {
        f"{namespace}:{name.removeprefix(prefix).removesuffix('.json')}": json.loads(archive.read(name))
        for name in archive.namelist()
        if name.startswith(prefix) and name.endswith(".json")
    }


def build_pack(vanilla_path, allthemodium_path, preset_path, output_path):
    with ZipFile(vanilla_path) as vanilla, ZipFile(allthemodium_path) as allthemodium, ZipFile(preset_path) as preset:
        original = density_functions(vanilla, "minecraft") | density_functions(allthemodium, "allthemodium")
        overrides = density_functions(preset, "minecraft")
        settings = json.loads(allthemodium.read(SETTINGS_FILE))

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
            namespace, name = value.split(":", 1)
            name = f"{namespace}/{name}"
            files[f"data/{NAMESPACE}/{DENSITY_DIRECTORY}/{name}.json"] = converted
            resolved[value] = f"{NAMESPACE}:{name}"
        else:
            resolved[value] = value
        return resolved[value]

    converted_router = convert(settings["noise_router"])
    if not files:
        raise ValueError("The Other does not reference any density functions overridden by this preset")
    settings["noise_router"] = converted_router
    files[SETTINGS_FILE] = settings
    files["pack.mcmeta"] = {"pack": {"pack_format": 48, "description": "Expedition: The Other terrain compatibility"}}

    with ZipFile(output_path, "x") as output:
        for name, value in sorted(files.items()):
            entry = ZipInfo(name)
            output.writestr(entry, json.dumps(value, ensure_ascii=False, indent=2) + "\n", ZIP_DEFLATED)
    print(f"Wrote {len(files) - 2} isolated density functions to {output_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vanilla", type=Path, required=True, help="Minecraft 1.21.1 server resources JAR")
    parser.add_argument("--allthemodium", type=Path, required=True, help="Allthemodium JAR used by this world")
    parser.add_argument("--preset", type=Path, required=True, help="NeoTerraForged preset ZIP installed in this world")
    parser.add_argument("--output", type=Path, required=True, help="New compatibility datapack ZIP")
    args = parser.parse_args()
    build_pack(args.vanilla, args.allthemodium, args.preset, args.output)


if __name__ == "__main__":
    main()
