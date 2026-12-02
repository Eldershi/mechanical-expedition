#!/usr/bin/env python3
"""Install matching Earth–Moon and industrial facilities in test instances."""

import argparse
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from build_structures import build

HERE = Path(__file__).resolve().parent
INDUSTRY = HERE.parent / "brass-industry"
FACTORY = HERE.parents[1] / "industry"


def install(client, server, java):
    if not (client / "mods/adastra-1.21.1-1.16.26-neoforge.jar").is_file():
        raise ValueError("Client does not match the 1.21.1 space baseline")
    if not (server / "libraries/net/neoforged/neoforge/21.1.267/unix_args.txt").is_file():
        raise ValueError("Server does not match NeoForge 21.1.267")
    if not (server / "mods/adastra-1.21.1-1.16.26-neoforge.jar").is_file():
        raise ValueError("Server does not match the 1.21.1 space baseline")
    production = runpy.run_path(str(FACTORY.parent / "release/production_overlay.py"))
    install_production_files = production["install_files"]
    materials = FACTORY.parent / "cmi-materials"
    retire_items = runpy.run_path(str(materials / "build_registrations.py"))["retire_items"]
    with tempfile.TemporaryDirectory() as directory:
        staged = Path(directory)
        overlay = staged / "overlay"
        build(overlay)
        shutil.copytree(HERE / "overlay", overlay, dirs_exist_ok=True)
        subprocess.run([sys.executable, str(INDUSTRY / "build.py"), str(overlay)], check=True)
        shutil.copytree(INDUSTRY / "overlay", overlay, dirs_exist_ok=True)
        for path in (
            "kubejs/server_scripts/ExpeditionNetherProgression.js",
            "kubejs/server_scripts/ExpeditionSeaWater.js",
        ):
            target = overlay / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(FACTORY / path, target)
        production["install_progression_downloads"](client, server)
        subprocess.run([sys.executable, str(HERE.parent / "build.py"), "--java", str(java),
                        "--server", str(server), "--output", str(staged), "space", "item-compatibility",
                        "rock-generator", "alloy-furnace", "sift-compat"], check=True)
        adapter = staged / production["SPACE_MOD"]
        with ZipFile(adapter) as archive:
            if b"expedition_space_acceptance" in archive.read("META-INF/neoforge.mods.toml"):
                raise ValueError("Acceptance mod may only be installed in a disposable verification instance")
        for instance in (client, server):
            retire_items(instance)
            shutil.copytree(overlay, instance, dirs_exist_ok=True)
            install_production_files(instance, client=instance == client)
            for filename in production["SPACE_INSTALL_ADAPTERS"]:
                shutil.copy2(staged / filename, instance / "mods")
            (instance / "mods/expedition-space-neoforge-1.0.0.jar").unlink(missing_ok=True)
        client_scripts = client / "kubejs/client_scripts"
        client_scripts.mkdir(parents=True, exist_ok=True)
        shutil.copy2(FACTORY / "kubejs/client_scripts/ExpeditionMechanismLanguage.js", client_scripts)
        subprocess.run([sys.executable, str(FACTORY / "seared-materials/install.py"),
                        "--client", str(client), "--server", str(server)], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", type=Path, required=True)
    parser.add_argument("--server", type=Path, required=True)
    parser.add_argument("--java", type=Path, required=True)
    options = parser.parse_args()
    install(options.client.resolve(), options.server.resolve(), options.java.resolve())
