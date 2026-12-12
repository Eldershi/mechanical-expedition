"""Verify that the installed art definitions preserve assembly and machine behavior."""

import base64
from copy import deepcopy
import gzip
import hashlib
import json
import re
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from nbtlib import load

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import build
from alloy_furnace import construction
from hydropress.model import construction as press_construction
from worksites.models import SITES


def widgets(data):
    for child in data.get("children", ()):
        yield child
        yield from widgets(child["data"])


def slot_ids(template):
    return {str(widget["data"]["id"]) for widget in widgets(template)
            if widget["type"] in {"item-slot", "fluid-slot"}}


def check_trade_catalog(template):
    folder = HERE / "overlay/kubejs/data/expedition_industry/trade"
    catalog = json.loads((folder / "catalog.json").read_text())
    groups = json.loads((folder / "categories.json").read_text())

    def branches(data):
        yield data
        for child in data.get("children", ()):
            yield from branches(child["data"])
        for internal in data.get("internal", ()):
            yield from branches(internal)

    nodes = list(branches(template))
    ids = {str(node["id"]): node for node in nodes if "id" in node}
    trade_ids = [str(node["id"]) for node in nodes if str(node.get("id", "")).startswith(("trade-", "village-"))]
    assert len(trade_ids) == len(set(trade_ids)), "The terminal and its menu entries need distinct IDs"

    def child_ids(key):
        return [str(child["data"]["id"]) for child in ids[key]["children"]]

    def icon_stack(node):
        background = node["inline"]["background"]
        assert str(background["type"]) == "item_stack_texture"
        stack, = background["data"]["items"]
        return stack

    for side in ("input", "output"):
        drawer = ids[f"trade-drawer-{side}"]
        chest = ids[f"trade-chest-{side}"]
        chest_nodes = list(branches(chest))
        lid, = [node for node in chest_nodes if "trade-chest-lid" in node.get("classes", ())]
        assert [str(child["data"]["classes"][0]) for child in lid["children"]] == [
            "trade-lid-return-left", "trade-lid-return-right", "trade-lid-face",
        ]
        assert [str(child["data"]["classes"][0]) for child in chest["children"]] == [
            "trade-chest-lid", "trade-drawer-middle", "trade-chest-sill", "trade-chest-foot",
        ]
        assert f"trade-row-{side}" in {str(node.get("id")) for node in branches(ids[f"trade-page-{side}"])}
        rows = [node for node in branches(drawer) if "trade-slot-row" in node.get("classes", ())]
        assert [str(row["id"]) for row in rows] == [f"trade-{side}-row-{i}" for i in range(5)]
        expected = [[f"ui:item_{side}_{4 * row + col}" for col in range(4)] for row in range(5)]
        assert [[str(c["data"]["id"]) for c in row["children"]] for row in rows] == expected
    assert child_ids("trade-flight") == ["trade-eta", "ui:progress_bar"]
    assert child_ids("trade-counter-frame") == [
        "trade-drawer-input", "trade-flight", "trade-drawer-output",
    ]
    assert child_ids("trade-counter") == ["trade-counter-frame", "trade-energy"]
    assert child_ids("trade-energy") == ["ui:forge_energy_storage"]
    assert child_ids("trade-footer") == ["trade-summary", "trade-primary", "trade-state"]
    assert child_ids("trade-review") == ["trade-sheet"]
    assert child_ids("trade-sheet") == ["trade-back", "trade-actions"]
    assert child_ids("trade-actions") == ["trade-clear", "trade-program", "trade-prev", "trade-next"]
    assert {"village-bind", "village-unbind", "village-refresh", "village-status", "village-portraits",
            "village-page", "village-previous", "village-next"} <= ids.keys()
    for i in range(8):
        prefix = f"village-{i}-"
        offer = ids[prefix + "offer"]
        assert slot_ids(offer) == {prefix + suffix for suffix in ("first", "second", "result")}
        assert child_ids(prefix + "face") == [prefix + "hat", prefix + "nose"]

    assert [key.removeprefix("trade-category-") for key in ids if key.startswith("trade-category-")] == [
        *[group["id"] for group in groups], "village"
    ]
    assert {row["category"] for row in catalog} == {group["id"] for group in groups}
    for group in groups:
        page = group["id"]
        filters = [sub["id"] for sub in group["subcategories"]]
        if filters:
            assert child_ids(f"trade-category-{page}") == [f"trade-filter-{page}-{slug}" for slug in filters]
        goods = [row for row in catalog if row["category"] == page]
        assert all(row.get("subcategory") in (filters or [None]) for row in goods), page
        assert [str(node["id"]) for node in branches(ids[f"trade-products-{page}"])
                if str(node.get("id", "")).startswith("trade-product-")] == [
            "trade-product-" + row["key"] for row in goods
        ], page
    keys = {row["key"] for row in catalog}
    assert len(keys) == len(catalog)
    standard = json.loads((folder / "vehicles.json").read_text())
    assert set(standard) == {row["key"] for row in catalog if row.get("vehicle") and not row.get("localPlan")}
    for row in catalog:
        if row.get("vehiclePreview"):
            assert row.get("vehicle") and row.get("localPlan")
            assert re.fullmatch(r"[a-f0-9]{64}", row["vehiclePreview"])
        if row["key"] in standard:
            archive = base64.b64decode(standard[row["key"]], validate=True)
            assert len(archive) <= 196608 and gzip.decompress(archive)
            assert hashlib.sha256(archive).hexdigest() == row["vehicle"]
    assert {key.removeprefix("trade-product-") for key in ids if key.startswith("trade-product-")} == keys
    for row in catalog:
        key = row["key"]
        card = ids[f"trade-product-{key}"]
        name, item_row, price = [child["data"] for child in card["children"]]
        assert "trade-card-item-row" in item_row["classes"], key
        liner, figure, *customer = [child["data"] for child in item_row["children"]]
        assert "trade-card-liner" in liner["classes"], key
        translation = "gui.expedition_industry.trade_submarine" if key == "alexscaves_submarine" else row["name"]
        assert "trade-card-name" in name["classes"] and str(name["text"]["translate"]) == translation, key
        assert ("trade-plan" in card["classes"]) == (row["category"] in {"blueprints", "vehicles"}), key
        assert ("trade-drawing" in card["classes"]) == bool(row.get("schematic")), key
        assert (f"trade-plan-{key}" in liner["classes"]) == bool(row.get("schematic")), key
        assert ("trade-hidden" in card["classes"]) == bool(row.get("localPlan")), key
        if row.get("vehicle"):
            assert row["category"] == "vehicles" and row["item"] == "create_aeronautics_toolgun:disposable_vehicle_container"
            assert re.fullmatch(r"[a-f0-9]{64}", row["vehicle"]), key
            assert row["amount"] == 1 and 0 < row["price"] <= 64
        elif row.get("schematic"):
            assert row["category"] == "blueprints" and row["item"] == "create:schematic"
        if row.get("localPlan"):
            assert re.fullmatch(r"[a-f0-9]{64}", row["localPlan"]), key
            assert row["schematic"] == f"Expedition_CMI_{key}.nbt"
            assert row["category"] in ("blueprints", "vehicles") and row["selector"] == "order"
            assert row["amount"] == 1
            assert len(row["bounds"]) == 3 and all(0 < n <= 512 for n in row["bounds"])
            assert 0 < row["price"] <= 64
        assert ("trade-contract" in card["classes"]) == bool(customer) == (row["selector"] == "contract"), key
        if customer:
            assert [str(c["data"]["id"]) for c in customer[0]["children"]] == [
                f"trade-face-{key}", f"trade-client-{key}",
            ], key
            assert child_ids(f"trade-face-{key}") == [f"trade-hat-{key}", f"trade-nose-{key}"], key
        assert str(figure["id"]) == f"trade-icon-{key}", key
        quantity, = [child["data"] for child in figure["children"]]
        assert "trade-card-quantity" in quantity["classes"], key
        assert int(str(quantity["text"]["with"][0]["text"])) == row["amount"], key
        assert "trade-card-price" in price["classes"], key
        assert str(icon_stack(figure)["id"]) == row["item"], key
        currency, credits = [child["data"] for child in price["children"]]
        assert str(icon_stack(currency)["id"]) == row.get("currency", "expedition_industry:trade_credit"), key
        assert int(str(credits["text"]["with"][0]["text"])) == row["price"], key
        assert row["price"] > 0 and row["amount"] > 0, key
    print(f"Verified {len(keys)} catalog cards, {len(groups)} categories, village offers and both 4x5 drawers.")


def check_visual_snapshots():
    styled = build.STYLED_MACHINES
    with TemporaryDirectory() as scratch:
        output = Path(scratch) / "visual"
        baseline = Path(scratch) / "default"
        assert build.build(output)
        try:
            build.STYLED_MACHINES = {}
            assert build.build(baseline)
        finally:
            build.STYLED_MACHINES = styled
        for path in sorted(output.rglob("*")):
            if not path.is_file():
                continue
            relative = path.relative_to(output)
            expected = baseline / relative
            name = path.stem.removeprefix("expedition_")
            if name not in styled or path.suffix not in {".rt", ".mb"}:
                assert path.read_bytes() == expected.read_bytes(), relative
                if any(path.name.startswith(f"expedition_industry_{machine}_")
                       for machine in ("alloy_furnace", "hydropress", *SITES)):
                    packaged = HERE / "visuals/predicates" / path.name
                    assert path.read_bytes() == packaged.read_bytes(), packaged
                continue
            base = load(expected, gzipped=False)["data"]
            visual = load(path, gzipped=False)["data"]
            if path.suffix == ".rt":
                assert base["recipe_type"] == visual["recipe_type"], name
                assert slot_ids(base["ui"]["template"]) == slot_ids(visual["ui"]["template"]), name
                published = HERE / "recipe-types" / path.name
            else:
                data = deepcopy(visual)
                current = data["definition"]
                original = base["definition"]
                root = current["stateMachine"]["root"]
                assert [str(child["name"]) for child in root["children"]] == [
                    "formed", "working", "waiting", "suspend",
                ], name
                assert slot_ids(current["machineSettings"]["uiTemplate"]["template"]) == slot_ids(
                    original["machineSettings"]["uiTemplate"]["template"]
                ), name
                if name == "trading_station":
                    traits = {str(t["name"]): t for t in current["machineSettings"]["traitDefinitions"]}
                    for side in ("input", "output"):
                        assert int(traits[f"item_{side}"]["slotSize"]) == 20, side
                    check_trade_catalog(current["machineSettings"]["uiTemplate"]["template"])
                root["children"].clear()
                current["machineSettings"]["uiTemplate"] = original["machineSettings"]["uiTemplate"]
                assert data == base, name
                published = HERE / "visuals/multiblock" / path.name
            assert path.read_bytes() == published.read_bytes(), published
    print(f"Visual snapshots preserve assembly, collision, capabilities and slot bindings for {len(styled)} machines.")


def check_alloy_blueprints():
    layout = construction()
    cells = {tuple(cell["pos"]): (cell["block"], cell.get("state", {})) for cell in layout["cells"]}
    source = HERE.parents[1] / "create-blueprints/schematics"
    for family in ("andesite", "brass"):
        file = source / f"Expedition_CMI_alloy_furnace_{family}.nbt"
        blueprint = load(file, gzipped=True)
        states = [{
            "name": str(state["Name"]),
            "props": {key: str(value) for key, value in state.get("Properties", {}).items()},
        } for state in blueprint["palette"]]
        actual = {tuple(cell["pos"]): (states[int(cell["state"])]["name"], states[int(cell["state"])]["props"])
                  for cell in blueprint["blocks"]}
        assert tuple(blueprint["size"]) == (5, 11, 5)
        expected = {pos: (name.replace("create:andesite_funnel", f"create:{family}_funnel"), props)
                    for pos, (name, props) in cells.items()}
        assert len(actual) == 88 and actual == expected, file
    print("Both blueprints match the 88-position alloy furnace pattern.")


def check_blueprint(name, layout):
    source = HERE.parents[1] / "create-blueprints/schematics" / f"Expedition_CMI_{name}.nbt"
    blue = load(source, gzipped=True)
    palette = [(str(state["Name"]), dict(state.get("Properties", {}))) for state in blue["palette"]]
    cells = {tuple(cell["pos"]): palette[cell["state"]] for cell in blue["blocks"]}
    expected = {tuple(cell["pos"]): (cell["block"], cell.get("state", {})) for cell in layout["cells"]}
    assert tuple(blue["size"]) == layout["size"] and cells == expected, name
    assert not cells.keys() & {tuple(pos) for pos in layout.get("air", ())}, name
    print(f"The {name} blueprint matches the {len(cells)}-position construction model.")


if __name__ == "__main__":
    check_visual_snapshots()
    check_alloy_blueprints()
    check_blueprint("hydropress", press_construction())
    for name, site in SITES.items():
        check_blueprint(name, site.construction())
