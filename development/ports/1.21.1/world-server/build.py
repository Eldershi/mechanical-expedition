#!/usr/bin/env python3
"""Build the server adapters against a NeoForge 1.21.1 installation."""

import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


HERE = Path(__file__).resolve().parent
MOTION = HERE.parents[2] / "tools/player-motion-guard"
MODULES = {
    "alloy-furnace": ("expedition_alloy_furnace", "1.0.0", "Expedition Alloy Furnace",
                     "expedition.alloyfurnace.mixin", ["ControllerCapabilityMixin", "AlloyAssemblyMixin", "HydraulicPressMotionMixin"]),
    "alpine": ("expedition_alpine_climate", "1.0.0", "Expedition Local Alpine Climate",
               "expedition.alpine.mixin", ["BiomeTemperatureMixin", "BiomeTemperatureAccess", "SurfaceSystemMixin"]),
    "backup-retention": ("expedition_backup_retention", "1.0.0", "Expedition Backup Retention",
                         "expedition.backup.mixin", ["BackupThreadMixin"]),
    "beyond-compat": ("expedition_beyond_compat", "1.0.0", "Expedition Beyond Compatibility",
                      "expedition.beyondcompat.mixin", ["AuroraciteFloorMixin"]),
    "block-catalog": ("expedition_block_catalog", "1.0.0", "Expedition Migration Block Catalog", "", []),
    "create-logistics": ("expedition_create_logistics", "1.0.0", "Expedition Create Logistics", "", []),
    "curse-rules": ("expedition_curse_rules", "1.0.1", "Expedition Curse Rules",
                    "expedition.curserules.mixin", ["CurseRingMixin", "FlyAttachmentsMixin", "FourthCurseMixin"]),
    "equipment": ("expedition_equipment_rules", "1.0.0", "Expedition Curios Equipment", "", []),
    "guide-tome": ("expedition_guide_tome", "1.0.0", "Expedition Guide Tome", "", []),
    "ie-machine": ("expedition_ie_machine_compat", "1.0.0", "Expedition IE Machine Compatibility",
                   "expedition.iemachines.mixin", ["CokeOvenCapacityMixin", "FluidPipeConnectionMixin"]),
    "island-rail": ("expedition_island_rail_transfer", "1.1.0", "Expedition Island Rail Transfer", "", []),
    "item-compatibility": ("expedition_item_compatibility", "1.0.0", "Expedition Recipe Item Compatibility",
                           "expedition.itemcompat.mixin", ["RecipeManagerMixin", "ReloadableServerResourcesMixin",
                                                            "FastSuiteRecipeManagerMixin"]),
    "motion-guard": ("expedition_player_motion_guard", "1.1.0", "Expedition Player Motion Guard",
                     "expedition.motionguard.mixin", ["PlayerMotionMixin", "TeleportObservationMixin"]),
    "raids-compat": ("expedition_raids_compat", "1.0.0", "Expedition Raid Claim Protection", "", []),
    "railway": ("expedition_railway_avoidance", "1.0.0", "Expedition Railway Avoidance",
                "expedition.railway.mixin", ["StructureStageMixin", "StructureCandidateMixin", "RailwayPlannerMixin"]),
    "teleport": ("expedition_teleport_fix", "1.0.0", "Expedition Async Teleport",
                 "expedition.teleport.mixin", ["TeleportCommandMixin"]),
    "rock-generator": ("expedition_rock_generator", "1.0.0", "Expedition Igneous Extruder", "", []),
    "sift-compat": ("expedition_sift_compat", "1.0.0", "Expedition Sift Compatibility",
                    "expedition.siftcompat.mixin", ["CivilMapMixin"]),
    "space": ("expedition_space", "1.0.1", "Expedition Earth–Moon Logistics",
              "expedition.space.mixin", ["BreathingReserveMixin", "OtherPadMixin", "EndStoneCrushingMixin",
                                         "PendingMiningProcessMixin", "FluidLogisticsBasinMixin",
                                         "BreezeBasinCoolingMixin", "AirCurrentCoolingMixin",
                                         "GasInjectionFanFilterMixin"]),
    "structure-lookup": ("expedition_structure_lookup", "1.0.0", "Expedition Worldgen Structure Lookup",
                         "expedition.structurelookup.mixin", ["FeatureDependenciesMixin",
                                                               "WorldGenRegionAccess", "InStructurePredicateMixin"]),
    "tick-stalls": ("expedition_tick_stalls", "1.0.0", "Expedition Tick Stall Fixes",
                    "expedition.tickstalls.mixin", ["IdlePhysicsMixin", "VariantSyncMixin"]),
    "twilight": ("expedition_worldgen_compat", "1.1.1", "Expedition Twilight Landmarks",
                 "expedition.twilight.mixin", ["MagicMapMixin", "LocateMixin"]),
    "village-tree-lookup": ("expedition_village_tree_lookup", "1.0.0", "Expedition Village Tree Lookup",
                            "expedition.villagetreelookup.mixin", ["TreeFeatureMixin", "StructureManagerMixin"]),
    "world-rules": ("expedition_world_rules", "1.0.0", "Expedition World Rules", "", []),
}
COMMON_DIAGNOSTICS = ("BoundedRing", "DiagnosticsConfig", "DurableJsonLog", "JfrRecorder", "PlayerSnapshot")
CURSE_DEPENDENCIES = (
    ("curios", "[9.5.1,10)", "curios-neoforge-9.5.1+1.21.1.jar"),
    ("enigmaticlegacyplus", "[1.21.1-1.1.1]", "enigmaticlegacyplus-1.21.1-1.1.1.jar"),
    ("spawn", "[4.0.8,4.0.9)", "spawn-4.0.8-1.21.1.jar"),
)
GUIDE_DEPENDENCIES = (
    ("eccentrictome", "[1.21.1-1.2.0]", "eccentrictome-1.21.1-1.2.0.jar"),
    ("patchouli", "[1.21.1-93-NEOFORGE]", "Patchouli-1.21.1-93-NEOFORGE.jar"),
    ("guideme", "[21.1,22)", "guideme-21.1.22.jar"),
)
DEPENDENCIES = {
    "backup-retention": ("simplebackups", "[1.21-4.0.21]", "SimpleBackups-1.21-4.0.21.jar"),
    "beyond-compat": ("the_beyond", "[1.0.1]", "the_beyond-1.0.1.jar"),
    "equipment": ("curios", "[9.5.1,10)", "curios-neoforge-9.5.1+1.21.1.jar"),
    "ie-machine": ("immersiveengineering", "[12.4.2-194]", "ImmersiveEngineering-1.21.1-12.4.2-194.jar"),
    "island-rail": ("create", "[6.0.10]", "create-1.21.1-6.0.10.jar"),
    "railway": ("tongdarailway", "[1.1.6+mc21.1]", "tongdarailway-1.1.6-mc21.1.jar"),
    "structure-lookup": ("lithostitched", "[1.8.1]", "lithostitched-1.8.1-neoforge-21.1.jar"),
    "sift-compat": ("the_sift", "[2.0.6]", "mielon-s-the-sift-2.0.6-mc1.21.1-neo.jar"),
    "twilight": ("twilightforest", "[4.8.3345]", "twilightforest-1.21.1-4.8.3345-universal.jar"),
    "village-tree-lookup": ("villagesandpillages", "[2.0.0]", "villagesandpillages-neoforge-2.0.0+mc1.21.1.jar"),
}
CREATE_LOGISTICS_DEPENDENCIES = (
    ("create", "[6.0.10]", "create-1.21.1-6.0.10.jar"),
    ("farmersdelight", "[1.3.4]", "FarmersDelight-1.21.1-1.3.4.jar"),
    ("create_central_kitchen", "[2.6.2b]", "create-central-kitchen-2.6.2b.jar"),
)
ALLOY_DEPENDENCIES = (
    ("mbd2", "[21.1.1.a]", "Multiblocked2-1.21-1.21.1-21.1.1.a-all.jar"),
    ("ldlib2", "[2.2.46.a]", "ldlib2-neoforge-1.21.1-2.2.46.a-all.jar"),
)
RAID_DEPENDENCIES = (
    ("raidsenhanced", "[1.0.2]", "raidsenhanced-1.0.2-1.21.1.jar"),
    ("ftbchunks", "[2101.1.24]", "ftb-chunks-neoforge-2101.1.24.jar"),
    ("ftblibrary", "[2101.1.40]", "ftb-library-neoforge-2101.1.40.jar"),
)
SPACE_DEPENDENCIES = (
    ("ad_astra", "[1.16.26]", "adastra-1.21.1-1.16.26-neoforge.jar"),
    ("allthemodium", "[3.2.1]", "allthemodium-3.2.1_mc_1.21.1.jar"),
    ("createcraftedbeginning", "[0.1.1]", "createcraftedbeginning-0.1.1.jar"),
    ("create", "[6.0.10]", "create-1.21.1-6.0.10.jar"),
    ("create_rns", "[1.3.1-1.21.1-6]", "create_rns-1.3.1-1.21.1-6.jar"),
    ("fluidlogistics", "[1.3.2]", "fluidlogistics-1.3.2-mc1.21.1.jar"),
    ("create_dragons_plus", "[1.11.9]", "CreateDragonsPlus-1.11.9.jar"),
    ("mbd2", "[21.1.1.a]", "Multiblocked2-1.21-1.21.1-21.1.1.a-all.jar"),
    ("ldlib2", "[2.2.46.a]", "ldlib2-neoforge-1.21.1-2.2.46.a-all.jar"),
    ("ftbteams", "[2101.1.12]", "ftb-teams-neoforge-2101.1.12.jar"),
)
ITEM_COMPATIBILITY_DEPENDENCIES = (
    ("mbd2", "[21.1.1.a]", "Multiblocked2-1.21-1.21.1-21.1.1.a-all.jar"),
    ("ldlib2", "[2.2.46.a]", "ldlib2-neoforge-1.21.1-2.2.46.a-all.jar"),
    ("create_dragons_plus", "[1.11.9]", "CreateDragonsPlus-1.11.9.jar"),
    ("fastsuite", "[6.0.7]", "FastSuite-1.21.1-6.0.7.jar"),
)
TICK_STALL_DEPENDENCIES = (
    ("sable", "[2.0.6]", "sable-neoforge-1.21.1-2.0.6.jar"),
    ("teallib", "[1.3.teal]", "teallib-1.3.teal.jar"),
)
PINNED_MODS = {
    **{module: (dependency,) for module, dependency in DEPENDENCIES.items()},
    "alloy-furnace": ALLOY_DEPENDENCIES,
    "create-logistics": CREATE_LOGISTICS_DEPENDENCIES,
    "curse-rules": CURSE_DEPENDENCIES,
    "guide-tome": GUIDE_DEPENDENCIES,
    "item-compatibility": ITEM_COMPATIBILITY_DEPENDENCIES,
    "raids-compat": RAID_DEPENDENCIES,
    "space": SPACE_DEPENDENCIES,
    "tick-stalls": TICK_STALL_DEPENDENCIES,
}
TWILIGHT_POLICY = HERE.parents[2] / "clients/cmi-expedition/tools/compat/BossDensityPolicy.java"
TWILIGHT_CONFIG = HERE.parents[2] / "servers/cmi-expedition/deployment/config/expedition-boss-density.json"


def adapter_filename(module):
    modid, version, *_ = MODULES[module]
    return f"{modid.replace('_', '-')}-neoforge-{version}.jar"


def stale_adapters(filenames):
    """List shipped adapters whose pinned mod JAR is absent, with the JAR each one was built for."""
    return [(module, adapter_filename(module), jar)
            for module, dependencies in PINNED_MODS.items() if adapter_filename(module) in filenames
            for _, _, jar in dependencies if jar not in filenames]


def classpath(server):
    launch, = server.glob("libraries/net/neoforged/neoforge/21.1.*/unix_args.txt")
    neo_patched, = launch.parent.glob("*-server.jar")
    neo_api, = launch.parent.glob("*-universal.jar")
    vanilla, = (server / "libraries/net/minecraft/server").glob("*/*-srg.jar")
    legacy = next(line.removeprefix("-DlegacyClassPath=")
                  for line in launch.read_text().splitlines()
                  if line.startswith("-DlegacyClassPath="))
    return os.pathsep.join(map(str, (neo_patched, vanilla, neo_api,
                                      *(server / p for p in legacy.split(os.pathsep)))))


def build(module, java, cp, output, mods, space_proof=False):
    modid, version, title, mixins_package, mixins = MODULES[module]
    side = "SERVER" if module in {
        "backup-retention", "block-catalog", "guide-tome", "island-rail", "item-compatibility",
        "motion-guard", "teleport"
    } else "BOTH"
    filename = adapter_filename(module)
    sources = sorted((HERE / module / "src").rglob("*.java"))
    if module == "alloy-furnace":
        cp += os.pathsep + os.pathsep.join(str(mods / jar) for _, _, jar in ALLOY_DEPENDENCIES)
    if module == "raids-compat":
        cp += os.pathsep + os.pathsep.join(str(mods / jar) for _, _, jar in RAID_DEPENDENCIES)
    if module in DEPENDENCIES:
        dependency_id, dependency_version, dependency_jar = DEPENDENCIES[module]
        cp += os.pathsep + str(mods / dependency_jar)
    if module == "island-rail":
        cp += os.pathsep + str(mods / DEPENDENCIES["railway"][2])
    if module == "village-tree-lookup":
        cp += os.pathsep + str(mods / "expedition-structure-lookup-neoforge-1.0.0.jar")
    if module == "space":
        cp += os.pathsep + os.pathsep.join(str(mods / jar) for _, _, jar in SPACE_DEPENDENCIES)
        if space_proof:
            cp += os.pathsep + str(mods / "create_mobile_packages-1.21.1-0.7.8.jar")
            sources.extend(sorted((HERE / module / "tests").glob("*.java")))
            sources.extend(sorted((HERE / "brass-industry/tests").glob("*.java")))
    if module == "create-logistics":
        cp += os.pathsep + os.pathsep.join(str(mods / jar) for _, _, jar in CREATE_LOGISTICS_DEPENDENCIES)
    if module == "item-compatibility":
        cp += os.pathsep + os.pathsep.join(str(mods / jar) for _, _, jar in ITEM_COMPATIBILITY_DEPENDENCIES)
    if module == "curse-rules":
        cp += os.pathsep + os.pathsep.join(str(mods / jar) for _, _, jar in CURSE_DEPENDENCIES)
    if module == "guide-tome":
        cp += os.pathsep + os.pathsep.join(str(mods / jar) for _, _, jar in GUIDE_DEPENDENCIES)
    if module == "tick-stalls":
        cp += os.pathsep + os.pathsep.join(str(mods / jar) for _, _, jar in TICK_STALL_DEPENDENCIES)
    with tempfile.TemporaryDirectory() as temp:
        classes = Path(temp)
        if module in {"sift-compat", "beyond-compat"}:
            with ZipFile(mods / "supplementaries-1.21.1-4.1.2-neoforge.jar") as parent:
                wrapper = BytesIO(parent.read("META-INF/jarjar/mixinsquared-forge-0.3.8.jar"))
            with ZipFile(wrapper) as jar:
                library = classes / "MixinSquared.jar"
                library.write_bytes(jar.read("META-INF/jars/MixinSquared-0.3.8.jar"))
            cp += os.pathsep + str(library)
        if module in {"village-tree-lookup", "tick-stalls"}:
            neo_api, = (Path(path) for path in cp.split(os.pathsep)
                        if Path(path).name.startswith("neoforge-") and path.endswith("-universal.jar"))
            with ZipFile(neo_api) as neo:
                entry, = (name for name in neo.namelist() if name.startswith("META-INF/jarjar/mixinextras-neoforge-")
                          and name.endswith(".jar"))
                embedded = classes / Path(entry).name
                embedded.write_bytes(neo.read(entry))
                cp += os.pathsep + str(embedded)
        if module in {"island-rail", "space", "create-logistics"}:
            with ZipFile(mods / "create-1.21.1-6.0.10.jar") as create:
                for entry in create.namelist():
                    if entry.startswith("META-INF/jarjar/") and entry.endswith(".jar"):
                        embedded = classes / Path(entry).name
                        embedded.write_bytes(create.read(entry))
                        cp += os.pathsep + str(embedded)
        if module == "motion-guard":
            shared = MOTION / "src/expedition/motionguard"
            sources.extend(shared / "diagnostics" / f"{name}.java" for name in COMMON_DIAGNOSTICS)
            sources += [shared / "MotionPolicy.java", MOTION / "tests/MotionPolicyTest.java"]
        if module == "twilight":
            sources.append(TWILIGHT_POLICY)
        subprocess.run([str(java), "-m", "jdk.compiler/com.sun.tools.javac.Main", "--release", "21",
                        "-proc:none", "-encoding", "UTF-8", "-cp", cp, "-d", str(classes),
                        *map(str, sources)], check=True)
        if module == "motion-guard":
            subprocess.run([str(java), "-Xverify:all", "-cp", str(classes), "MotionPolicyTest"], check=True)
        mixin_config = modid.replace("_", "-") + ".mixins.json"
        metadata = f'''modLoader="javafml"
loaderVersion="[4,)"
license="See repository license"
[[mods]]
modId="{modid}"
version="{version}"
displayName="{title}"
[[dependencies.{modid}]]
modId="minecraft"
type="required"
versionRange="[1.21.1,1.21.2)"
side="{side}"
[[dependencies.{modid}]]
modId="neoforge"
type="required"
versionRange="[21.1.267,21.2)"
side="{side}"
'''
        if module == "space" and space_proof:
            metadata += '[[mods]]\nmodId="expedition_space_acceptance"\nversion="1.0.0"\ndisplayName="Expedition Space Acceptance"\n'
        if mixins:
            metadata += f'[[mixins]]\nconfig="{mixin_config}"\n'
        module_dependencies = [DEPENDENCIES[module]] if module in DEPENDENCIES else []
        if module == "alloy-furnace":
            module_dependencies = ALLOY_DEPENDENCIES
        if module == "raids-compat":
            module_dependencies = RAID_DEPENDENCIES
        if module == "island-rail":
            module_dependencies.append(DEPENDENCIES["railway"])
        if module == "space":
            module_dependencies = SPACE_DEPENDENCIES
        if module == "item-compatibility":
            module_dependencies = ITEM_COMPATIBILITY_DEPENDENCIES
        if module == "create-logistics":
            module_dependencies = CREATE_LOGISTICS_DEPENDENCIES
        if module == "curse-rules":
            module_dependencies = CURSE_DEPENDENCIES
        if module == "guide-tome":
            module_dependencies = GUIDE_DEPENDENCIES
        if module == "tick-stalls":
            module_dependencies = TICK_STALL_DEPENDENCIES
        if module == "village-tree-lookup":
            module_dependencies.append(("expedition_structure_lookup", "[1.0.0,2)", ""))
        if module == "sift-compat":
            module_dependencies += [
                ("civil", "[2.0.1-release]", ""),
                ("kaleidoscope_end", "[1.0.14-neoforge+mc1.21.1]", ""),
                ("supplementaries", "[1.21.1-4.1.2]", ""),
            ]
        if module == "beyond-compat":
            module_dependencies += [("nullscape", "[1.2.14]", ""),
                                    ("supplementaries", "[1.21.1-4.1.2]", "")]
        for dependency_id, dependency_version, _ in module_dependencies:
            metadata += f'''[[dependencies.{modid}]]
modId="{dependency_id}"
type="required"
versionRange="{dependency_version}"
ordering="AFTER"
side="{side}"
'''
        config = {"required": True, "minVersion": "0.8", "package": mixins_package,
                  "compatibilityLevel": "JAVA_21", "mixins": mixins, "injectors": {"defaultRequire": 1}}
        if module == "space":
            config["plugin"] = "expedition.space.cooling.CoolingMixinPlugin"
        if module == "sift-compat":
            config["plugin"] = "expedition.siftcompat.SiftMixinPlugin"
        output.mkdir(parents=True, exist_ok=True)
        path = output / filename
        with ZipFile(path, "w", compression=ZIP_DEFLATED) as jar:
            jar.writestr(ZipInfo("META-INF/neoforge.mods.toml"), metadata, compress_type=ZIP_DEFLATED)
            if mixins:
                jar.writestr(ZipInfo(mixin_config), json.dumps(config) + "\n", compress_type=ZIP_DEFLATED)
            if module == "alpine":
                policy = HERE.parents[2] / "design/tectonic-preview-20261018/v2/climate/biome-policy.json"
                jar.writestr(ZipInfo("alpine-biome-policy.json"), policy.read_bytes(),
                             compress_type=ZIP_DEFLATED)
            if module == "twilight":
                write_twilight_sets(jar, mods / dependency_jar)
            resources = HERE / module / "resources"
            for source in sorted(resources.rglob("*")):
                if source.is_file():
                    jar.writestr(ZipInfo(source.relative_to(resources).as_posix()), source.read_bytes(),
                                 compress_type=ZIP_DEFLATED)
            for source in sorted((classes / "expedition").rglob("*.class")):
                jar.writestr(ZipInfo(source.relative_to(classes).as_posix()), source.read_bytes(),
                             compress_type=ZIP_DEFLATED)
        print(path)


def write_twilight_sets(jar, twilight):
    structures = json.loads(TWILIGHT_CONFIG.read_text())["twilightLandmarkFrequencies"]
    with ZipFile(twilight) as original:
        for structure in sorted(structures):
            namespace, path = structure.split(":", 1)
            location = f"data/{namespace}/worldgen/structure_set/{path}.json"
            data = json.loads(original.read(location))
            placement = data["placement"]
            if placement["type"] != "twilightforest:landmark_grid":
                raise ValueError(f"Unexpected placement in {location}")
            placement["type"] = "expedition_worldgen_compat:sparse_landmark"
            placement["structure"] = structure
            jar.writestr(ZipInfo(location), json.dumps(data, indent=2) + "\n", compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--java", type=Path, required=True)
    p.add_argument("--server", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--mods", type=Path)
    p.add_argument("--space-proof", action="store_true", help="include space acceptance commands for disposable worlds")
    p.add_argument("modules", choices=tuple(MODULES), nargs="+")
    options = p.parse_args()
    cp = classpath(options.server.resolve())
    for module in options.modules:
        build(module, options.java.resolve(), cp, options.output.resolve(),
              (options.mods or options.server / "mods").resolve(), options.space_proof)
