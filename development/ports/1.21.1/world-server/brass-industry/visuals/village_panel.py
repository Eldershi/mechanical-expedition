"""Native trade quotes with display-only slots and server-side page controls."""

_TEXT = {
    "trade_tab_village": ("村庄贸易", "Village trade"),
    "village_bind": ("绑定", "Link"),
    "village_unbind": ("解绑", "Unlink"),
    "village_refresh": ("刷新", "Refresh"),
    "village_saved": ("已记录村钟 %s，回终端点击「绑定」。", "Bell at %s recorded. Select Link at the terminal."),
    "village_hint": ("持指南针潜行右击村钟，再回终端绑定。", "Sneak-use a compass on a village bell, then select Link here."),
    "village_unloaded": ("村钟所在区块未加载，等村庄加载后再试。", "Bell chunk unloaded. Try again when the village is loaded."),
    "village_missing": ("村钟已移除或周围没有村庄。", "No village or bell at the marked position."),
    "village_denied": ("需要村钟和终端的使用权限。", "Access to the bell and terminal is required."),
    "village_owner": ("只有绑定者或管理员可以改绑。", "Only the player who linked this terminal or an operator can change the link."),
    "village_dimension": ("请在村钟所在维度绑定终端。", "Link a terminal in the bell’s dimension."),
    "village_empty": ("村钟 %s 附近暂无营业的商人。", "No merchants available near the bell at %s."),
    "village_count": ("村钟 %s  ·  %s 位商人  ·  %s 项交易", "Bell %s  ·  %s traders  ·  %s offers"),
    "village_stock": ("余 %s", "%s left"),
    "village_sold": ("售罄", "Sold out"),
    "village_changed": ("报价已失效，请重新选择。", "Offer changed. Select it again."),
    "village_local": ("终端附近  ·  %s 位访客  ·  %s 项交易", "At the terminal  ·  %s visitors  ·  %s offers"),
}
VILLAGE_LANG = {
    lang: {f"gui.expedition_industry.{key}": text[index] for key, text in _TEXT.items()}
    for index, lang in enumerate(("zh_cn", "en_us"))
}


def village_panel():
    from nbtlib import Compound, List, String
    from .configure import element, indexed, label

    def control(key):
        return element("button", key=f"village-{key}", css=("village-control",),
                       children=[label(f"village_{key}", "village-ink")])

    def arrow(direction):
        return element("button", key=f"village-{direction}", css=("trade-nav-button",),
                       children=[element(css=(f"trade-nav-{direction}-arrow",))])

    rows = []
    for i in range(8):
        prefix = f"village-{i}-"
        face = element(key=prefix + "face", css=("village-face",), children=[
            element(key=prefix + "hat", css=("village-hat",)),
            element(key=prefix + "nose", css=("village-nose",)),
        ])
        title = element(css=("village-merchant",), children=[
            face, element("label", key=prefix + "name", css=("village-name",)),
            element("label", key=prefix + "stock", css=("village-stock",)),
        ])
        # LocalSlot stays outside the container's real item slots. Only the server
        # supplier writes to it, preserving component-sensitive item tooltips.
        def stack(slot):
            return element("item-slot", key=prefix + slot, css=("village-ghost",))
        quote = element(css=("village-quote",), children=[
            stack("first"), stack("second"), element(css=("trade-nav-next-arrow",)), stack("result")
        ])
        rows.append(element("button", key=prefix + "offer", css=("village-offer",), children=[title, quote]))

    container = Compound({"classes": List[String](["village-grid"]), "children": indexed(rows)})
    for _ in range(3):
        container = Compound({"internal": List[Compound]([container])})
    scroller = element("scroller-view", key="village-list", css=("trade-products-scroller", "village-list"))
    scroller["data"]["internal"] = List[Compound]([container])
    return element(key="trade-village", css=("village-panel",), children=[
        element(css=("village-controls",), children=[control("bind"), control("unbind"), control("refresh")]),
        element("label", key="village-status", css=("village-status",)),
        element("label", key="village-portraits", css=("village-data",)),
        element(css=("trade-products-header",), children=[scroller]),
        element(css=("village-pager",), children=[
            arrow("previous"), element("label", key="village-page", css=("trade-nav-page",)), arrow("next")
        ])
    ])
