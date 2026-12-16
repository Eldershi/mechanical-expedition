#!/usr/bin/env python3
"""Build a separate client MRPACK with one hardware-specific rendering profile."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
import zipfile

import package_test as release

INDEX = "modrinth.index.json"
META = "overrides/expedition-test.json"
IRIS = "config/iris.properties"
GNETUM = "config/gnetum.json"
PHOTON = "SkyExplorer-Photon-SR-16d7b6a.zip"
SR = "config/super_resolution/config.toml"
PROFILES = {
    "windows-rtx": ("ggtu", "sr", "dlss"),
    "windows-fsr2": ("ggtu", "sr"),
    "mac-metal": ("metal",),
    "mac-metal-fg": ("metal",),
}
DEPTH_JAR = "expedition-metal-depth-neoforge-1.0.0.jar"
DEPTH_HASH = "2dac21741eb9b1433f1617b8737f7ceadc62e6815b0445b86fa6f5fe8c46ae04"

# Length-prefixed resources in the pinned x64 release of SkyExplorer's 2.2 helper.
# Read as data only. Offsets are valid exclusively for this executable digest.
HELPER_HASH = "58b128b3840b17882ff81d0420a04140b9e02da8778f3ef2f643aed180e8eda7"
RESOURCES = {
    "shaderpacks/" + PHOTON: (29032, "ef80c6c6dfe22d99910122c37afc84a0db8850c635271a236035398ad693f4a6"),
    SR: (3808064, "98046849895d3cce130c464ad2debde2776d37ad59fe835e324d9081b552f6f6"),
    "shaderpacks/" + PHOTON + ".txt": (3811504, "be3bad7989c6e0127ec89f671d259283c7f3b00fed8172aac20c683f2561430d"),
    "mods/skyexplorer-ggtu-sr-compat-1.0.0.jar":
        (3812080, "29f715eaabb64c5a8d58ffca4ed5235c13babbb726ee7acdb56e6e8f6d4f6484"),
    "mods/skyexplorer-ggtu-ship-edge-0.1.0.jar":
        (3814408, "8abe88533b1b25e1d08d25f903db6c052d03ef7f181e998fe8142bc7426a319f"),
}

GGTU = {
    "configVersion": 1,
    "upscalingEnabled": False,
    "shaderPresetSync": False,
    "frameGenMode": "X2",
    "frameGenQuality": "QUALITY",
    "frameGenAsyncPresent": True,
    "frameGenAutoDisable": False,
    "frameGenLockToRefresh": False,
    "frameGenPresentVsync": False,
}


def check(data, digest, name):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch: {name}")
    return data


def windows_files(helper, iris, rtx):
    with zipfile.ZipFile(helper) as archive:
        name = "SkyExplorer-SR.exe"
        if archive.getinfo(name).file_size != 3901952:
            raise ValueError("Expected SkyExplorer helper 2.2 x64")
        binary = check(archive.read(name), HELPER_HASH, name)
    files = {}
    for name, (offset, digest) in RESOURCES.items():
        size, = struct.unpack_from("<I", binary, offset)
        files[name] = check(binary[offset + 4:offset + 4 + size], digest, name)
    if rtx:
        files[SR] = (files[SR].replace(b'upscale_algo = "fsr2"', b'upscale_algo = "dlss"')
                     .replace(b"sharpness = 0.50", b"sharpness = 0.55")
                     .replace(b"skip_init_vulkan = true", b"skip_init_vulkan = false"))
    properties = {"enableShaders": "true", "shaderPack": PHOTON}
    lines = iris.decode().splitlines()
    for key, value in properties.items():
        lines = [line for line in lines if not line.startswith(key + "=")]
        lines.append(f"{key}={value}")
    files[IRIS] = ("\n".join(lines) + "\n").encode()
    files["config/resolutionscaler.json"] = (json.dumps(GGTU, indent=2) + "\n").encode()
    files["licenses/SkyExplorer-GGTU.txt"] = (release.HERE / "skyexplorer-mit.txt").read_bytes()
    return files


def downloads(profile):
    refs = release.json_file(release.HERE / "render-downloads.json")
    for key in PROFILES[profile]:
        row = refs[key]
        url = urlsplit(row["downloadUrl"])
        if url.scheme != "https" or url.hostname not in {"cdn.modrinth.com", "edge.forgecdn.net",
                                                         "raw.githubusercontent.com"}:
            raise ValueError(f"Unexpected render download: {url.hostname}")
        yield {"path": row["path"], "hashes": {name: row[name] for name in ("sha1", "sha512")},
               "downloads": [row["downloadUrl"]], "fileSize": row["bytes"],
               "env": {"client": "required", "server": "unsupported"}}


def mac_files(adapter, interpolate, hud):
    if not adapter:
        raise ValueError("Apple Silicon profiles require --adapter pointing to the compiled metal-depth JAR")
    config = (release.HERE / "mac-metal.toml").read_bytes()
    files = {"mods/" + DEPTH_JAR: check(adapter.read_bytes(), DEPTH_HASH, DEPTH_JAR)}
    if interpolate:
        config = (config.replace(b'filter = "METALFX"', b'filter = "METALFX_TEMPORAL"')
                  .replace(b"frame_generation = false", b"frame_generation = true"))
        cache = json.loads(hud)
        cache["enabled"]["value"] = "OFF"
        files[GNETUM] = (json.dumps(cache, indent=2) + "\n").encode()
    files["config/metalupscaler-client.toml"] = config
    return files


def build(base, profile, output, helper=None, adapter=None):
    meta = release.manifest()
    lock = release.json_file(release.ROOT / "current/mods.lock.json")
    if any(meta[key] != lock[key] for key in ("version", "minecraft", "neoforge")):
        raise ValueError("Client lock does not match the release")
    client = lock["client"]
    index = release.index_for(meta, client)
    locked = dict(client["files"])
    locked.update({"mods/" + row["filename"]: row["sha256"]
                   for row in client["mods"] if not row.get("downloadUrl")})
    with zipfile.ZipFile(base) as source:
        expected = {INDEX, META} | {"overrides/" + name for name in locked}
        if set(source.namelist()) != expected or len(source.namelist()) != len(expected):
            raise ValueError("Unexpected, missing or duplicate client files")
        if (index != release.json_file(release.ROOT / INDEX) or json.loads(source.read(INDEX)) != index
                or json.loads(source.read(META)) != meta):
            raise ValueError("Client metadata does not match this release")
        payload = {name: check(source.read("overrides/" + name), digest, name)
                   for name, digest in locked.items()}
    if profile.startswith("mac-"):
        extra = mac_files(adapter, profile == "mac-metal-fg", payload[GNETUM])
        overrides = {GNETUM} if profile == "mac-metal-fg" else set()
    else:
        if not helper:
            raise ValueError("Windows profiles require --helper pointing to the original 2.2 x64 ZIP")
        extra = windows_files(helper, payload[IRIS], profile == "windows-rtx")
        overrides = {IRIS}
    existing = set(payload) | {item["path"] for item in index["files"]}
    additions = list(downloads(profile))
    paths = list(extra) + [item["path"] for item in additions]
    if (set(paths) & existing) != overrides or len(set(paths)) != len(paths):
        raise ValueError("A rendering component already exists in the client")
    payload.update(extra)
    index["files"].extend(additions)
    index["versionId"] += "-" + profile
    index["name"] += " · " + profile
    output.mkdir(parents=True, exist_ok=True)
    target = output / f"Expedition-{index['versionId']}.mrpack"
    if target.resolve() == Path(base).resolve():
        raise ValueError("Cannot replace the base pack")
    with TemporaryDirectory(dir=output) as tmp:
        path = Path(tmp) / target.name
        with zipfile.ZipFile(path, "w") as archive:
            release.zip_entry(archive, INDEX, json.dumps(index, ensure_ascii=False, indent=2).encode())
            release.zip_entry(archive, META, json.dumps(meta, indent=2).encode())
            for name, data in sorted(payload.items()):
                release.zip_entry(archive, "overrides/" + name, data)
        path.replace(target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="Unmodified client MRPACK from package_test.py")
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--helper", type=Path, help="SkyExplorer 2.2 x64 ZIP for Windows profiles")
    parser.add_argument("--adapter", type=Path, help="Compiled Expedition Metal Depth JAR for macOS")
    args = parser.parse_args()
    path = build(args.base, args.profile, args.output, args.helper, args.adapter)
    print(release.fingerprints(path)["sha256"], path.name, sep="  ")


if __name__ == "__main__":
    main()
