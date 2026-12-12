"""Install selected Create plans and sealed vehicle archives on a stopped client or server."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

PORT = Path(__file__).resolve().parents[1]
TRADE = PORT / "world-server/brass-industry"
VEHICLES = Path("kubejs/config/expedition_trade_vehicles.json")
INDEX = Path("kubejs/config/expedition_trade_plans.json")
CATALOG = Path("kubejs/data/expedition_industry/trade/catalog.json")
UPLOAD = Path("schematics/uploaded/Expedition_Trade_Office")
ART = Path("kubejs/assets/expedition_industry/textures/gui/works/plans")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(root, relative):
    path = root / relative
    if path.is_symlink() or path.resolve() != path or not path.is_relative_to(root):
        raise ValueError(f"Unexpected path: {path}")
    if path.exists() and not path.is_file():
        raise ValueError(f"Expected a file: {path}")
    return path


def write(path, data):
    if path.is_file() and path.read_bytes() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    Path(tmp.name).replace(path)
    if path.read_bytes() != data:
        raise OSError(f"Verification failed: {path}")


def install(profile, source, server=False, exclude=(), apply=False, vehicles=None):
    profile = profile.resolve(strict=True)
    source = source.resolve(strict=True)
    vehicles = vehicles.resolve(strict=True) if vehicles else source
    vehicle_path = checked(profile, VEHICLES)
    payloads = {}
    content = checked(profile, CATALOG).read_bytes()
    if content != (TRADE / "overlay" / CATALOG).read_bytes():
        raise ValueError("Install the matching version of the terminal before adding plans")
    rows = [r for r in json.loads(content) if r.get("localPlan")]
    known = {row["key"] for row in rows}
    if len(known) != len(rows) or set(exclude) - known:
        raise ValueError("Repeated or unknown plan key")
    index = checked(profile, INDEX)
    previous = json.loads(index.read_bytes()) if index.exists() else {}
    if not isinstance(previous, dict):
        raise ValueError("Invalid local plan index")
    saved = previous.pop("_disabled", {})
    if not isinstance(saved, dict):
        raise ValueError("Invalid disabled plan index")
    owned = {**saved, **previous}
    selected = {}
    copies = {}
    renders = []
    for row in rows:
        name, key = row["schematic"], row["key"]
        if not re.fullmatch("plan_[a-z0-9_]+", key) or name != f"Expedition_CMI_{key}.nbt":
            raise ValueError(f"Invalid template key: {key}")
        original = checked(source, name)
        if key in exclude or not original.exists():
            continue
        data = original.read_bytes()
        if digest(data) != row["localPlan"]:
            raise ValueError(f"Unexpected template contents: {name}")
        if row.get("vehicle"):
            file = checked(vehicles, f"{key}.excraft")
            if not file.exists():
                continue
            archive = file.read_bytes()
            if (not 0 < len(archive) <= 196608 or not archive.startswith(b"\x1f\x8b")
                    or digest(archive) != row["vehicle"]):
                raise ValueError(f"Invalid vehicle archive: {key}")
            payloads[key] = base64.b64encode(archive).decode("ascii")
        selected[key] = row["localPlan"]
        paths = [UPLOAD / name]
        if not server:
            paths.append(Path("schematics") / name)
            image = checked(profile, ART / f"{key}.png")
            if image.exists() and key not in owned:
                raise ValueError(f"Unmanaged preview: {image}")
            render_source = source
            if row.get("vehiclePreview"):
                render_source = vehicles
                preview = checked(vehicles, name)
                if digest(preview.read_bytes()) != row["vehiclePreview"]:
                    raise ValueError(f"Unexpected preview template: {name}")
            renders.append((row, render_source, image))
        for rel in paths:
            dest = checked(profile, rel)
            if dest.exists() and digest(dest.read_bytes()) not in (row["localPlan"], owned.get(key)):
                raise ValueError(f"Unmanaged schematic: {dest}")
            copies[dest] = data
    if not selected and set(exclude) != known:
        raise ValueError("No matching templates found")
    missing = (set(previous) & known) - set(exclude) - set(selected)
    if missing:
        raise ValueError(f"Previously installed templates missing from source: {sorted(missing)}")
    print(f"{len(selected)} enabled, {len(rows)-len(selected)} hidden, {len(payloads)} vehicles, {len(copies)} templates, {len(renders)} previews")
    if not apply:
        return
    if renders:
        from io import BytesIO
        sys.path.insert(0, str(TRADE / "visuals"))
        from trade_plans import diagram
        for row, render_source, path in renders:
            stream = BytesIO()
            diagram(row, render_source).save(stream, format="PNG")
            copies[path] = stream.getvalue()
    for path, data in copies.items():
        write(path, data)
    # Preserve files referenced by past orders. Only the index controls new sales.
    disabled = {key: value for key, value in owned.items() if key not in selected}
    if disabled:
        selected["_disabled"] = disabled
    write(vehicle_path, (json.dumps(payloads, sort_keys=True, indent=2) + "\n").encode())
    write(index, (json.dumps(selected, sort_keys=True, indent=2) + "\n").encode())
    print("Verified installed files and enabled the local selection.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--vehicles", type=Path, help="Directory containing KEY.excraft files (default: source)")
    parser.add_argument("--exclude", action="append", default=[], metavar="KEY")
    parser.add_argument("--server", action="store_true")
    parser.add_argument("--apply", action="store_true")
    install(**vars(parser.parse_args()))
