"""Multiblocked2 display configuration shared by the installed and packaged machines."""

from copy import deepcopy
import json
from pathlib import Path

from nbtlib import Byte, Compound, Int, List, String

MACHINES = {
    "alloy_furnace": "alloy",
    "hydropress": "press",
    "shaft_furnace": "shaft",
    "electrolytic_cell": "cell",
    "trading_station": "trade",
}
NAMESPACE = "expedition_industry"
FACES = ("frontIO", "backIO", "leftIO", "rightIO", "topIO", "bottomIO")


def element(kind="element", *, key=None, css=(), children=(), translate=None):
    data = Compound({"classes": List[String](css)})
    if key:
        data["id"] = String(key)
    if children:
        data["children"] = indexed(children)
    if translate:
        data["text"] = Compound({"translate": String(translate)})
    return Compound({"type": String(kind), "data": data})


def indexed(children):
    return List[Compound]([
        Compound({**child, "index": Int(index)}) for index, child in enumerate(children)
    ])


def label(key, *css):
    return element("label", css=css, translate=f"gui.{NAMESPACE}.{key}")


TRADE_SLOT_COUNT = 20


def group(kind, direction, count, in_jei=False, *, trade_grid=False):
    trait = {"input": "import", "output": "export"}[direction] if in_jei else direction
    prefix = "@" if in_jei else "ui:"
    slots = [
        element(f"{kind}-slot", key=f"{prefix}{kind}_{trait}_{slot}",
                css=("works-slot", f"works-{kind}-{direction}"))
        for slot in range(count)
    ]
    if trade_grid:
        rows = []
        for i in range(0, count, 4):
            rows.append(element(key=f"trade-{direction}-row-{i // 4}", css=("trade-slot-row",),
                                children=slots[i:i + 4]))
        return element(css=("trade-slot-grid",), children=rows)
    return element(css=("works-slots",), children=slots)


def decorate_bar(bar, css):
    bar = deepcopy(bar)
    bar["data"]["classes"] = List[String]([String(css)])
    return bar


def tab_view(key, style, tabs, panels, selected=0, *, vertical=False, grid=False):
    # TabView restores its native content and header. The header's scroller
    # nests the external Tab children in its scrollable internal container.
    headers = Compound({"classes": List[String]([f"{style}-buttons"]), "children": indexed(tabs)})
    if vertical:
        headers["inline"] = Compound({"flex-direction": String("COLUMN")})
    if grid:
        headers["inline"] = Compound({"flex-direction": String("ROW"), "flex-wrap": String("WRAP")})
    headers = Compound({"internal": List[Compound]([headers])})
    if grid:
        headers["classes"] = List[String]([f"{style}-grid-frame"])
    viewport = Compound({"internal": List[Compound]([headers])})
    if vertical:
        viewport["id"] = String("trade-nav-viewport")
    viewport_row = [viewport]
    if grid:
        # Scroller.Vertical owns head, track and tail. Its native draggable button
        # remains the input target; the three Stock Keeper details stay native size.
        thumb = Compound({"classes": List[String](["trade-scroll-thumb"]), "children": indexed([
            element(css=(f"trade-scroll-{part}",)) for part in ("top", "grip", "bottom")
        ])})
        slider_frame = Compound({"internal": List[Compound]([thumb])})
        track = Compound({"internal": List[Compound]([slider_frame])})
        viewport_row.append(Compound({"id": String(f"{key}-rail"),
                                      "internal": List[Compound]([Compound(), track])}))
    headers = Compound({"internal": List[Compound](viewport_row)})
    headers = Compound({"classes": List[String]([f"{style}-scroller"]),
                        "internal": List[Compound]([headers])})
    headers = Compound({"classes": List[String]([f"{style}-header"]),
                        "internal": List[Compound]([headers])})
    content = Compound({"classes": List[String]([f"{style}-content"]), "children": indexed(panels)})
    result = element("tab-view", key=key, css=(style,))
    result["data"].update({
        "internal": List[Compound]([content, headers]),
        "tabs": List[Compound]([
            Compound({"tab": Int(index), "content": Int(index)}) for index in range(len(tabs))
        ]),
        "selected": Int(selected),
    })
    return result


def trade_text(key, *arguments, style, element_id=None):
    node = element("label", key=element_id, css=(style,))
    message = Compound({"translate": String(key)})
    if arguments:
        message["with"] = List[Compound](arguments)
    node["data"]["text"] = message
    return node


def trade_icon(item, style, key=None, contents=None):
    stack = Compound({"id": String(item), "count": Int(1)})
    if contents:
        stack["components"] = Compound({"minecraft:container": List[Compound]([
            Compound({"slot": Int(slot["slot"]), "item": Compound({
                "id": String(slot["item"]["id"]), "count": Int(slot["item"]["count"])
            })}) for slot in contents
        ])})
    icon = element(key=key, css=(style,))
    icon["data"]["inline"] = Compound({"background": Compound({
        "type": String("item_stack_texture"), "data": Compound({"items": List[Compound]([stack])})
    })})
    return icon


def trade_products(category, goods):
    cards, details = [], []
    for row in goods:
        key = row["key"]
        icon = trade_icon(row["item"], "trade-icon", f"trade-icon-{key}", row.get("contents"))
        amount = Compound({"text": String(str(row["amount"]))})
        price = Compound({"text": String(str(row["price"]))})
        item_name = element("label", css=("trade-card-name",), translate=("gui.expedition_industry.trade_submarine" if key == "alexscaves_submarine" else row["name"]))
        icon["data"]["children"] = indexed([
            trade_text("gui.expedition_industry.trade_quantity", amount, style="trade-card-quantity"),
        ])
        styles = ["trade-card"]
        liner = element(css=("trade-card-liner",))
        if category in ("blueprints", "vehicles"):
            styles.append("trade-plan")
        if row.get("localPlan"):
            styles.append("trade-hidden")
        if row.get("schematic"):
            styles.append("trade-drawing")
            liner["data"]["classes"].append(String(f"trade-plan-{key}"))
        customer = []
        if row["selector"] == "contract":
            styles.append("trade-contract")
            customer = [element(css=("trade-customer",), children=[
                element(css=("village-face",), key=f"trade-face-{key}", children=[
                    element(css=("village-hat",), key=f"trade-hat-{key}"),
                    element(css=("village-nose",), key=f"trade-nose-{key}"),
                ]),
                element("label", key=f"trade-client-{key}", css=("trade-customer-name",)),
            ])]
        cards.append(element("tab", key=f"trade-product-{key}", css=styles, children=[
            item_name, element(css=("trade-card-item-row",), children=[liner, icon, *customer]),
            element(css=("trade-card-price",), children=[
                trade_icon(row.get("currency", "expedition_industry:trade_credit"), "trade-credit-icon"),
                trade_text("gui.expedition_industry.trade_number", price, style="trade-card-credits"),
            ]),
        ]))
        details.append(element())
    return tab_view(f"trade-products-{category}", "trade-products", cards, details, grid=True)


def trade_tabs():
    from .village_panel import village_panel

    folder = Path(__file__).resolve().parents[1] / "overlay/kubejs/data/expedition_industry/trade"
    catalog = json.loads((folder / "catalog.json").read_text())
    groups = json.loads((folder / "categories.json").read_text())
    tabs, panels = [], []
    for group in [*groups, {"id": "village", "subcategories": []}]:
        page = group["id"]
        filters = []
        for sub in group["subcategories"]:
            slug = sub["id"]
            button = element("button", key=f"trade-filter-{page}-{slug}", css=("trade-filter",))
            button["data"]["internal"] = List[Compound]([label(f"trade_sub_{page}_{slug}")["data"]])
            filters.append(button)
        tab = element("tab", key=f"trade-category-{page}", css=("trade-category",), children=filters)
        tab["data"]["internal"] = List[Compound]([label(f"trade_tab_{page}")["data"]])
        tabs.append(tab)
        if page == "village":
            widgets = [village_panel()]
        else:
            goods = [row for row in catalog if row["category"] == page]
            widgets = [trade_products(page, goods)] if goods else [label("trade_catalog_empty", "trade-note")]
            widgets.append(element("label", key=f"trade-empty-{page}", css=("trade-empty",),
                                   translate="gui.expedition_industry.trade_catalog_empty"))
        panels.append(element(css=("trade-page",), children=widgets))
    return tab_view("trade-desk", "trade-desk", tabs, panels, vertical=True)


def trade_controls():
    review = element(key="trade-review", css=("trade-review",), children=[
        element(key="trade-sheet", css=("trade-sheet",), children=[
            element("button", key="trade-back", css=("trade-back",)),
            element(key="trade-actions", css=("trade-actions",), children=[
                element("button", key=f"trade-{key}", css=("trade-action", f"trade-{key}"))
                for key in ("clear", "program", "prev", "next")
            ]),
        ]),
    ])
    footer = element(key="trade-footer", css=("trade-footer",), children=[
        element("button", key="trade-summary", css=("trade-summary",)),
        element("button", key="trade-primary", css=("trade-primary",)),
        element("label", key="trade-state", css=("trade-eta",)),
    ])
    return [review, footer]


def machine_ui(name, template, fluids):
    title, _, *unused, progress, energy, inventory = template["template"]["children"]
    title = deepcopy(title)
    title["data"]["classes"] = List[String]([String("works-title")])
    title["data"]["text"]["translate"] = String(f"block.{NAMESPACE}.{name}")
    trading = name == "trading_station"
    sections = []
    for direction in ("input", "output"):
        caption = f"trade_{direction}" if trading else f"item_{direction}"
        children = [label(caption, "works-caption"), group("item", direction, TRADE_SLOT_COUNT if trading else 4, trade_grid=trading)]
        if trading:
            pager = element("button", key=f"trade-page-{direction}", css=("trade-chest-page",), children=[
                label(f"trade_short_{direction}", "trade-chest-side-label"),
                element("label", key=f"trade-row-{direction}", css=("trade-chest-page-number",)),
            ])
            chest = element(key=f"trade-chest-{direction}", css=("trade-chest",), children=[
                element(css=("trade-chest-lid",), children=[
                    element(css=("trade-lid-return-left",)), element(css=("trade-lid-return-right",)),
                    element(css=("trade-lid-face",)),
                ]),
                element(css=("trade-drawer-middle",), children=[
                    element(css=("trade-drawer-side-left",)), element(css=("trade-drawer-side-right",)),
                    children[1], pager,
                ]),
                element(css=("trade-chest-sill",)),
                element(css=("trade-chest-foot",), children=[element(css=("trade-chest-latch",))]),
            ])
            children = [children[0], chest]
        if direction in fluids:
            children.extend([label(f"fluid_{direction}", "works-caption"),
                             group("fluid", direction, 2)])
        sections.append(element(key=f"trade-drawer-{direction}" if trading else None,
                                css=("trade-drawer",) if trading else ("works-column",), children=children))
    process = decorate_bar(progress, "works-process")
    process_rows = [sections[0], process, sections[1]]
    power = element(css=("works-power-row",), children=[
        label("power", "works-caption"), decorate_bar(energy, "works-power"),
    ])
    inventory = deepcopy(inventory)
    inventory["data"]["classes"] = List[String]([String("works-inventory")])
    classes = ["works-panel"]
    inventory_caption = label("inventory", "works-caption")
    inventory_rows = [inventory_caption, inventory]
    if trading:
        classes.append("trade-panel")
        flight = element(key="trade-flight", css=("trade-flight",), children=[
            element("label", key="trade-eta", css=("trade-eta",)),
            process,
        ])
        counter = element(key="trade-counter", css=("trade-counter",), children=[
            element(key="trade-counter-frame", css=("trade-counter-stack",), children=[
                sections[0], flight, sections[1],
            ]),
            element(css=("trade-energy",), key="trade-energy", children=[decorate_bar(energy, "works-power")]),
        ])
        face = [
            element(key="trade-market", css=("trade-market",), children=[
                element(key="trade-market-case", css=("trade-market-case",)),
                element(css=("trade-market-body",), children=[trade_tabs(), counter, *trade_controls()]),
                element(key="trade-heading", css=("trade-heading",), children=[
                    element(key="trade-heading-shadow", css=("trade-heading-shadow",), children=[
                        element(css=("trade-heading-contact",)),
                    ]),
                    element(css=("trade-heading-tail-left",)),
                    element(css=("trade-heading-tail-right",)), title,
                ]),
            ]),
            element(key="trade-inventory-dock", css=("trade-inventory-dock",), children=[
                element(key="trade-player-inventory", css=("trade-inventory-tray",), children=[
                    element(css=("trade-inventory-art",)), *inventory_rows,
                ]),
            ]),
        ]
        inventory_rows = []
    else:
        badge = element(css=("works-badge", f"works-{MACHINES[name]}"))
        header = element(css=("works-header",), children=[badge, title])
        machine_rows = element(css=("works-process-row",), children=process_rows)
        face = [header, machine_rows, power]
    if name in {"hydropress", "shaft_furnace", "electrolytic_cell"}:
        classes.append("press-panel")
    if name == "alloy_furnace":
        face = [element(css=("alloy-display",), children=face)]
        classes.append("alloy-panel")
        inventory_caption["data"]["classes"].append(String("alloy-inventory-caption"))
    template["template"]["children"] = indexed([*face, *inventory_rows])
    template["template"]["classes"] = List[String](map(String, classes))
    template["stylesheets"].append(String(f"{NAMESPACE}:lss/works"))
    template.pop("builtin_styles", None)


def jei_ui(name, template, fluid_in, fluid_out):
    process = element("progress-bar", key="@progress_bar", css=("works-process",))
    items = element(css=("works-process-row",), children=[
        group("item", "input", 4, True), process, group("item", "output", 4, True),
    ])
    rows = [element(css=("works-header",), children=[
        element(css=("works-badge", f"works-{MACHINES[name]}")),
        element("label", css=("works-title",), translate=f"block.{NAMESPACE}.{name}"),
    ]), items]
    if fluid_in or fluid_out:
        rows.append(element(css=("works-jei-fluids",), children=[
            group("fluid", "input", fluid_in, True),
            group("fluid", "output", fluid_out, True),
        ]))
    rows.append(element(css=("works-jei-details",), children=[
        element("progress-bar", key="@forge_energy_import_0", css=("works-jei-power",)),
        element("label", key="@duration", css=("works-caption",)),
        element(key="@condition"),
    ]))
    template["template"]["children"] = indexed(rows)
    classes = ["works-panel", "works-jei"]
    if name == "alloy_furnace":
        classes.append("alloy-jei")
    if name in {"hydropress", "shaft_furnace", "electrolytic_cell", "trading_station"}:
        classes.append("press-jei")
    template["template"]["classes"] = List[String](map(String, classes))
    template["stylesheets"].append(String(f"{NAMESPACE}:lss/works"))
    template.pop("builtin_styles", None)
    return template


def configure_visuals(name, definition, fluid_input, fluid_output):
    for trait in definition["machineSettings"]["traitDefinitions"]:
        # The face badges describe installed physical capabilities.
        assert all(trait["capabilityIO"][face] == trait["recipeHandlerIO"] for face in FACES), trait
    root = definition["stateMachine"]["root"]
    for state, visual in (("formed", "ready"), ("working", "working"),
                          ("waiting", "waiting"), ("suspend", "suspend")):
        renderer = Compound({
            "type": String("json_model"),
            "data": Compound({"modelLocation": String(f"{NAMESPACE}:block/works/{name}_{visual}")}),
        })
        if name == "alloy_furnace":
            animation = Compound({
                "type": String("custom_script"),
                "data": Compound({"rendererName": String(f"{NAMESPACE}:{name}_motion")}),
            })
            renderer = Compound({"type": String("renderer_group"),
                                 "data": Compound({"renderers": List[Compound]([renderer, animation])})})
        root["children"].append(Compound({
            "name": String(state),
            "renderer": Compound({"_enable": Byte(1), "value": renderer}),
        }))
    fluids = {direction for direction, enabled in (("input", fluid_input), ("output", fluid_output)) if enabled}
    machine_ui(name, definition["machineSettings"]["uiTemplate"], fluids)
