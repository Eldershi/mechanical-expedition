const $TradeHudLayers = Java.loadClass('net.neoforged.neoforge.client.gui.VanillaGuiLayers')
const $TradeHudPre = Java.loadClass('net.neoforged.neoforge.client.event.RenderGuiLayerEvent$Pre')
const $TradeSidebar = Platform.isLoaded('ftblibrary') ? Java.loadClass('dev.ftb.mods.ftblibrary.sidebar.SidebarGroupGuiButton') : null
const $TradeHudUI = Java.loadClass('com.lowdragmc.lowdraglib2.gui.ui.ModularUI')

NativeEvents.onEvent($TradeHudPre, event => {
  if (!Client.screen || (!$TradeHudLayers.HOTBAR.equals(event.getName()) &&
    String(event.getName().getNamespace()) !== 'ftbchunks')) return
  let ui = $TradeHudUI.of(Client.screen)
  if (ui && ui.getElementById('trade-market')) event.setCanceled(true)
})

const $TradeNavEvents = Java.loadClass('com.lowdragmc.lowdraglib2.gui.ui.event.UIEvents')

const tradeRows = JSON.parse(JsonIO.readString('kubejs/data/expedition_industry/trade/catalog.json'))
const tradeGroups = JSON.parse(JsonIO.readString('kubejs/data/expedition_industry/trade/categories.json'))
const tradeInstalled = global.expeditionPlanFiles()
const tradeOptional = tradeRows.filter(row => row.localPlan)
const tradeLookup = {}
tradeRows.forEach(row => { tradeLookup[row.key] = row })

function tradeClass(node, name, show) {
  if (show) node.addClass(name)
  else node.removeClass(name)
}

function tradeCategoryPager(ui, desk) {
  let active = '', filter = '', refresh = true, orders = '', contracts = ''
  let rail = null, plans = null
  let stocked = {}
  let groups = {}
  tradeGroups.forEach(group => {
    let id = group.id
    let parent = ui.getElementById('trade-category-' + id)
    parent.addEventListener($TradeNavEvents.CLICK, () => { filter = ''; refresh = true })
    let children = group.subcategories.map(sub => {
      let button = ui.getElementById('trade-filter-' + id + '-' + sub.id)
      button.addEventListener($TradeNavEvents.CLICK, e => {
        e.stopPropagation()
        filter = filter === sub.id ? '' : sub.id
        refresh = true
      })
      return {id: sub.id, button: button}
    })
    groups[id] = {children: children, rows: tradeRows.filter(row => row.category === id)}
  })
  return state => {
    let id = String(desk.getSelectedTab().getId()).substring('trade-category-'.length)
    if (active !== id) {
      if (active) ui.getElementById('trade-category-' + active).removeClass('trade-current')
      ui.getElementById('trade-category-' + id).addClass('trade-current')
      active = id
      filter = ''
      refresh = true
      rail = ui.getElementById('trade-products-' + id + '-rail')
    }
    if (rail && rail.isDisplayed() && rail.getSizeHeight() > 0) {
      let limit = Math.min(100, 1900 / rail.getSizeHeight())
      if (rail.getScrollerStyle().scrollBarSize() + 0.01 < limit) rail.setScrollBarSize(limit)
    }
    if (plans !== state.plans) {
      plans = state.plans || ''
      tradeOptional.forEach((row, index) => {
        stocked[row.key] = plans.charAt(index) === '1' && tradeInstalled[row.key] === row.localPlan
      })
      refresh = true
    }
    let group = groups[id]
    if (!group) return
    let lines = JSON.stringify(state.items)
    let jobs = JSON.stringify(state.contracts)
    if (!refresh && lines === orders && jobs === contracts) return
    orders = lines
    contracts = jobs
    group.children.forEach(sub => {
      let hasStock = group.rows.some(row => row.subcategory === sub.id && (!row.localPlan || stocked[row.key]))
      tradeClass(sub.button, 'trade-hidden', !hasStock)
      if (!hasStock && filter === sub.id) filter = ''
      tradeClass(sub.button, 'trade-selected', sub.id === filter)
    })
    let shown = 0
    group.rows.forEach(row => {
      let card = ui.getElementById('trade-product-' + row.key)
      let status = state.contracts[row.key]
      let visible = (!row.localPlan || stocked[row.key]) && (!filter || row.subcategory === filter) && (row.selector !== 'contract' || !!status)
      tradeClass(card, 'trade-hidden', !visible)
      tradeClass(card, 'trade-picked', state.items.some(line => line.key === row.key))
      if (row.selector === 'contract') {
        tradeClass(card, 'trade-claimed', status === 'done')
        ui.getElementById('trade-client-' + row.key).setValue(status === 'done' ? tradeText('complete') :
          Text.translate('entity.minecraft.villager.' + row.profession))
      }
      if (visible) shown++
    })
    ui.getElementById('trade-empty-' + id).setVisible(shown === 0)
    if (refresh && rail) rail.setValue(0)
    refresh = false
  }
}

const $TradeTranslation = Java.loadClass('net.minecraft.network.chat.contents.TranslatableContents')
const $TradePost = Java.loadClass('net.neoforged.neoforge.client.event.ScreenEvent$Render$Post')
const $TradeId = Java.loadClass('net.minecraft.resources.ResourceLocation')
const $TradeRenderSystem = Java.loadClass('com.mojang.blaze3d.systems.RenderSystem')
const tradeSymbols = $TradeId.parse('expedition_industry:textures/gui/works/dispatch_board.png')
const tradeBeeSkin = $TradeId.parse('create_mobile_packages:textures/entity/robo_bee.png')
let drawTradeFlight = null
let drawTradeOrder = null

NativeEvents.onEvent($TradePost, event => {
  if (event.getScreen() !== tradeNavScreen) return
  if (drawTradeFlight) drawTradeFlight(event.getGuiGraphics(), event.getPartialTick())
  if (drawTradeOrder) {
    try { drawTradeOrder(event.getGuiGraphics(), event.getMouseX(), event.getMouseY()) }
    catch (error) {
      drawTradeOrder = null
      console.error('Trade overlay: ' + error + ' ' + error.stack)
    }
  }
})

function tradeRouteGeometry(width, height) {
  let tall = height >= 70
  let left = tall ? 12 : 9
  let right = width - 1 - left
  let top = tall ? 14 : Math.max(5, Math.min(10, Math.floor((height - 8) / 2)))
  let bottom = height - (tall ? 2 : 1) - top
  let across = right - left
  let down = bottom - top
  let length = 2 * (across + down)
  let origin = tall ? Math.floor(across / 2) : length - Math.floor(down / 2)
  let route = {left: left, right: right, top: top, bottom: bottom, across: across, down: down,
    width: width, height: height, length: length, origin: origin, badge: tall ? 18 : 11, period: 24}
  route.home = tradeRailPoint(route, origin)
  route.shop = tradeRailPoint(route, origin + length / 2)
  // Park beside the station on the belt so an idle terminal still shows both destinations.
  let clearance = route.badge + 5
  let straight = tall ? right - route.home[0] : route.home[1] - top
  route.berth = origin + (straight >= clearance ? clearance : straight + clearance)
  return route
}

function tradeRailPoint(route, distance) {
  var d = ((distance % route.length) + route.length) % route.length
  if (d < route.across) return [route.left + d, route.top, 0]
  d -= route.across
  if (d < route.down) return [route.right, route.top + d, 1]
  d -= route.down
  if (d < route.across) return [route.right - d, route.bottom, 2]
  return [route.left, route.bottom - (d - route.across), 3]
}

function tradeFlightDistance(progress) {
  // Slow into each dock. The return reaches home at the end of the order.
  let secondLeg = progress > 0.5
  let t = secondLeg ? (progress - 0.53) / 0.47 : (progress - 0.025) / 0.445
  let u = Math.max(0, Math.min(1, t))
  return (secondLeg ? 0.5 : 0) + 0.5 * u * u * (3 - 2 * u)
}

function tradeMapFrame(graphics, left, top, right, bottom, color) {
  graphics.fill(left, top, right + 1, top + 1, color | 0)
  graphics.fill(left, bottom, right + 1, bottom + 1, color | 0)
  graphics.fill(left, top + 1, left + 1, bottom, color | 0)
  graphics.fill(right, top + 1, right + 1, bottom, color | 0)
}

function tradeBeltStrip(graphics, x, y, length, vertical, u, v) {
  // 120 pixels are fifteen repeats. Reuse the same UV at each chunk boundary.
  for (var start = 0; start < length; start += 120) {
    var span = Math.min(120, length - start)
    if (vertical) graphics.blit(tradeSymbols, x, y + start, u, v, 3, span, 256, 256)
    else graphics.blit(tradeSymbols, x + start, y, u, v, span, 3, 256, 256)
  }
}

function tradeDrawRoute(graphics, flight, route, progress, flowTick) {
  let side = route.badge, half = side >> 1, v = side === 18 ? 0 : 27
  let bee = tradeRailPoint(route, route.berth + Math.round(tradeFlightDistance(progress) * route.length))
  let x = bee[0] - half, y = bee[1] - half
  let shift = Math.floor(flowTick / 3) % 8, reverse = (8 - shift) % 8
  let pose = graphics.pose()
  pose.pushPose()
  try {
    pose.translate(Math.round(flight.getPositionX()), Math.round(flight.getPositionY()), 0)
    tradeMapFrame(graphics, 0, 0, route.width - 1, route.height - 1, 0xff272728)
    $TradeRenderSystem.enableBlend()
    $TradeRenderSystem.defaultBlendFunc()
    tradeMapFrame(graphics, route.left - 2, route.top, route.right + 2, route.bottom + 4, 0xad08090b)
    tradeMapFrame(graphics, route.left - 2, route.top - 1, route.right + 2, route.bottom + 3, 0xad08090b)
    tradeMapFrame(graphics, route.left - 2, route.top - 2, route.right + 2, route.bottom + 2, 0xff252727)
    tradeBeltStrip(graphics, route.left - 1, route.top - 1, route.across + 3, false, reverse, 64)
    tradeBeltStrip(graphics, route.right - 1, route.top + 2, route.down - 3, true, 240, reverse)
    tradeBeltStrip(graphics, route.left - 1, route.bottom - 1, route.across + 3, false, shift, 67)
    tradeBeltStrip(graphics, route.left - 1, route.top + 2, route.down - 3, true, 245, shift)
    graphics.blit(tradeSymbols, route.home[0] - half - 2, route.home[1] - half - 2, 0, v, side + 4, side + 6, 256, 256)
    graphics.blit(tradeSymbols, route.shop[0] - half - 2, route.shop[1] - half - 2, 25, v, side + 4, side + 6, 256, 256)
    graphics.blit(tradeSymbols, x, y, 50, v, side, side + 2, 256, 256)
    graphics.blit(tradeBeeSkin, x + 2, y + 2, side - 4, side - 4, 10, 10, 7, 7, 64, 64)
    $TradeRenderSystem.disableBlend()
  } finally { pose.popPose() }
}

function tradeRouteMap(flight, progress) {
  let width = 0, height = 0, route = null, previous = 0, current = 0, flowTick = 0
  drawTradeFlight = (graphics, partialTick) => {
    if (route) tradeDrawRoute(graphics, flight, route, previous + (current - previous) * partialTick, flowTick + partialTick)
  }
  return (active, held, courier) => {
    let w = Math.round(flight.getSizeWidth()), h = Math.round(flight.getSizeHeight())
    if (w < 60 || h < 17) { route = null; return }
    if (!route || w !== width || h !== height) {
      width = w
      height = h
      route = tradeRouteGeometry(w, h)
    }
    let next = courier > 0 ? courier : active ? Math.max(0, Math.min(1, progress.getNormalizedValue())) : 0
    previous = held || next < current ? next : current
    current = next
    flowTick = (flowTick + 1) % route.period
  }
}

function tradeCheckout(ui) {
  let counter = ui.getElementById('trade-counter')
  let updateRoute = tradeRouteMap(ui.getElementById('trade-flight'), ui.getElementById('ui:progress_bar'))
  let eta = ui.getElementById('trade-eta')
  let capacity = 0
  let drawers = ['input', 'output'].map(side => {
    let rows = [0,1,2,3,4].map(i => ui.getElementById('trade-' + side + '-row-' + i))
    let label = ui.getElementById('trade-row-' + side)
    let page = 0
    function select(index) {
      let pages = Math.ceil(rows.length / capacity)
      page = index % pages
      rows.forEach((row, i) => {
        tradeClass(row, 'trade-folded-row', Math.floor(i / capacity) !== page)
        tradeClass(row, 'trade-slot-top', i === page * capacity)
      })
      label.setValue(Text.of((page + 1) + '/' + pages))
    }
    ui.getElementById('trade-page-' + side).addEventListener($TradeNavEvents.CLICK, () => select(page + 1))
    return select
  })
  return state => {
    let height = counter.getSizeHeight()
    tradeClass(ui.getElementById('trade-inventory-dock'), 'trade-slim', ui.getScreenHeight() < 270)
    tradeClass(ui.getElementById('trade-review'), 'trade-small', height < 180 || ui.getElementById('trade-desk').getSizeWidth() < 272)
    let next = Math.max(1, Math.min(5, Math.floor((height - 96) / 36)))
    if (next !== capacity) {
      counter.removeClass('trade-rows-' + capacity)
      capacity = next
      counter.addClass('trade-rows-' + capacity)
      tradeClass(counter, 'trade-compact', capacity < 5)
      drawers.forEach(select => select(0))
    }
    tradeClass(counter, 'trade-tight', height < 122)
    tradeClass(ui.getElementById('trade-desk'), 'trade-short-desk', height < 150)
    let contents=eta.getValue().getContents()
    let key=contents instanceof $TradeTranslation ? String(contents.getKey()) : ''
    let held = key.endsWith('_hold')
    updateRoute(held || key.endsWith('_due'), held, state.progress)
  }
}

function tradeScreenLayout(screen) {
  if (!screen) return null
  let terminal = $TradeHudUI.of(screen)
  let desk = terminal && terminal.getElementById('trade-desk')
  if (!desk) return null
  // The sidebar normally occupies the first category and catches its clicks.
  let bounds = ''
  let pager = tradeCategoryPager(terminal, desk)
  let checkout = tradeCheckout(terminal)
  let order = tradeOrderPanel(terminal)
  return () => {
    let size = terminal.getScreenWidth() + '/' + terminal.getScreenHeight()
    if ($TradeSidebar && bounds !== size) {
      bounds = size
      screen.children().forEach(widget => {
        if (widget instanceof $TradeSidebar) {
          widget.active = false
          widget.visible = false
        }
      })
    }
    let state = order()
    pager(state)
    checkout(state)
  }
}

let tradeNavScreen = null
let tradeNavLayout = null
ClientEvents.tick(() => {
  if (Client.screen !== tradeNavScreen) {
    drawTradeFlight = null
    drawTradeOrder = null
    tradeNavScreen = Client.screen
    tradeNavLayout = tradeScreenLayout(tradeNavScreen)
  }
  if (tradeNavLayout) tradeNavLayout()
})

const tradeStock = $TradeId.parse('create:textures/gui/stock_keeper.png')
const tradeTill = $TradeId.parse('createadditionallogistics:textures/block/cash_register.png')
function tradeText(key, value) {
  let name = 'gui.expedition_industry.trade_' + key
  return value === undefined ? Text.translate(name) : Text.translate(name, String(value))
}

function tradeBox(node) {
  return {x: Math.round(node.getPositionX()), y: Math.round(node.getPositionY()),
    w: Math.round(node.getSizeWidth()), h: Math.round(node.getSizeHeight())}
}

function tradePrint(g, text, x, y, w, color, align) {
  if (w < 3) return
  let font = Client.font
  let value = typeof text === 'string' ? text : String(text.getString())
  if (font.width(value) > w) value = String(font.plainSubstrByWidth(value, Math.max(0, w - 7))) + '…'
  let offset = (w - font.width(value)) * (align === 'end' ? 1 : align === 'start' ? 0 : 0.5)
  g['drawString(net.minecraft.client.gui.Font,java.lang.String,float,float,int,boolean)'](font, value, Math.round(x + offset), Math.round(y), color | 0, false)
}

function tradeRegister(g, x, y, t) {
  let lift = Math.round(8 * Math.max(0, Math.min(1, t / 210, (880 - t) / 220)))
  let drop = t >= 0 && t < 120 ? 1 : 0
  if (lift > 0) {
    g.fill(x + 6, y - lift, x + 17, y + 2, 0xff6e5441 | 0)
    g.fill(x + 7, y - lift + 1, x + 16, y + 2, 0xfffff5dd | 0)
    for (let n = 3; n < lift; n += 2) g.fill(x + 8, y - lift + n, x + 15, y - lift + n + 1, 0xff837a68 | 0)
  }
  let part = (l, top, u, v, w, h, a, b) => g.blit(tradeTill, x + l, y + top, w, h, u, v, a, b, 64, 64)
  g.fill(x, y, x + 22, y + 22, 0xff36241e | 0)
  g.fill(x, y + 22, x + 22, y + 24, 0x88000000 | 0)
  part(1, 0, 20, 36, 20, 4, 14, 3)
  part(1, 5, 16, 0, 20, 11, 14, 12)
  for (let n = 0; n < 4; n++) part(2, 6 + 3 * n + drop, 6, 39, 16, 2, 11, 2)
  part(1, 17, 32, 22, 20, 5, 16, 4)
}

function tradeFooter(g, state, nodes, mx, my, t) {
  let a = tradeBox(nodes.summary), b = tradeBox(nodes.primary)
  if (a.w < 12 || b.w < 12) return
  let paper = (x,y,w,u,v,h,span,edge) => {
    g.fill(x + 1,y + h,x + w - 1,y + h + 2,0x99000000 | 0)
    g.blit(tradeStock,x,y,u,v,edge,h,256,256)
    g.blit(tradeStock,x + edge,y,w - edge * 2,h,u + edge,v,span - 2 * edge,h,256,256)
    g.blit(tradeStock,x + w - edge,y,u + span - edge,v,edge,h,256,256)
  }
  let power = tradeBox(nodes.energy)
  if (power.w > 0) g.fill(power.x + 1, power.y + power.h, power.x + power.w - 1, power.y + power.h + 2, 0x99000000 | 0)
  let over = mx >= b.x && mx < b.x + b.w && my >= b.y && my < b.y + b.h
  let main = state.programmed ? state.trigger : !state.open ? 'review' : state.ready ? 'confirm' : 'prepare'
  let offset = t < 0 ? 0 : Math.round(100 * Math.min(1, t / 350))
  paper(a.x,a.y,a.w,35,119,18,121,4)
  g.fill(b.x, b.y + 18, b.x + b.w - 8, b.y + 20, 0x99000000 | 0)
  g.blit(tradeStock, b.x, b.y, b.w, 20, over ? 55 : 160, over ? 200 : 119, 80, 20, 256, 256)
  let label = state.error ? Text.translate(state.error) : tradeText(state.mode === 'deliver' ? 'delivery_count' : 'summary', state.items.length)
  let left = a.w >= 80 ? 28 : 4
  let clip = a.w >= 80 && !state.open
  tradePrint(g, label, a.x + left, a.y + 5, a.w - left - (clip ? 23 : 4), state.error ? 0xff9b3729 : 0xff493321)
  if (clip) g.renderItem(nodes.clipboard, a.x + a.w - 21, a.y + 1)
  if (a.w >= 80) tradeRegister(g, a.x + 4, a.y - 5, t)
  if (t < 0 || t > 350) tradePrint(g, tradeText(main), b.x, b.y + 5, b.w - 5, 0xff33271e)
  else if (offset < b.w) {
    g.enableScissor(b.x, b.y, b.x + b.w - 6, b.y + 18)
    try { tradePrint(g, tradeText('confirm'), b.x + offset, b.y + 5, b.w - 5, 0xff33271e) }
    finally { g.disableScissor() }
  }
  if (t >= 230 && t < 1860) {
    let w = Math.min(a.w + b.w, 130)
    let x = Math.round((a.x + b.x + b.w - w) / 2)
    let y = a.y - 24 - Math.round(Math.max(0, t - 1580) / 28)
    let fade = Math.min(1, (1860 - t) / 260, (t - 230) / 90)
    $TradeRenderSystem.setShaderColor(1, 1, 1, fade)
    try {
      g.blit(tradeStock, x, y, 64, 228, 8, 16, 256, 256)
      g.blit(tradeStock, x + 8, y, w - 16, 16, 73, 228, 1, 16, 256, 256)
      g.blit(tradeStock, x + w - 8, y, 75, 228, 8, 16, 256, 256)
      tradePrint(g, tradeText('sent'), x, y + 4, w, 0xff4a3525)
    } finally { $TradeRenderSystem.setShaderColor(1, 1, 1, 1) }
  }
}

function tradeBill(state) {
  let rows = [], payout = 0
  if (state.mode !== 'deliver' && state.items.length) rows.push({title: tradeText('goods')})
  state.items.forEach(line => {
    let entry = tradeLookup[line.key]
    if (state.mode === 'deliver') {
      payout += entry.price * line.count
      return
    }
    let name = entry ? Text.translate(entry.key === 'alexscaves_submarine' ? 'gui.expedition_industry.trade_submarine' : entry.name) : line.name
    rows.push({stack: Item.of(entry ? entry.item : line.id), name: name, value: '×' + ((entry || line).amount * line.count)})
  })
  if (state.needs.length) rows.push({title: tradeText(state.mode === 'deliver' ? 'required' : 'pay')})
  state.needs.forEach(line => rows.push({stack: Item.of(line.id), name: line.name,
    value: line.have + ' / ' + line.count, deficit: line.have < line.count}))
  if (payout && state.quota !== undefined && state.items.some(line => tradeLookup[line.key].selector === 'sell'))
    rows.push({title: tradeText('allowance', state.quota), note: true})
  if (payout) rows.push({stack: Item.of('expedition_industry:trade_credit'), name: tradeText('receive'), value: '+' + payout})
  return rows
}

function tradeSheet(g, state, nodes, rows, page, mx, my) {
  let box = tradeBox(nodes.sheet)
  let compact = nodes.desk.getSizeHeight() < 180 || nodes.desk.getSizeWidth() < 272
  let x = box.x + 17, w = box.w - 34, y = box.y + (compact ? 4 : 41)
  if (w < 48 || box.h < 49) return
  let tall = box.h >= 131
  let stride = compact ? 12 : 17
  let top = y
  let count = Math.max(1, Math.floor((box.h - (compact ? (tall ? 55 : 39) : (tall ? 94 : 77))) / stride))
  if (compact) rows = rows.filter(row => !row.title || row.note)
  page.total = Math.max(1, Math.ceil(rows.length / count))
  page.index = Math.min(page.index, page.total - 1)
  let ink = 0xff48372a
  tradePrint(g,tradeText(state.mode),x, y, w, ink)
  y += 12
  let first = page.index * count
  rows.slice(first, first + count).forEach(line => {
    if (line.title) {
      g.fill(x, y + 1, x + w, y + 14, 0x1d805325)
      tradePrint(g,line.title,x + 3,y + 4,w - 6,ink,'start')
      if (!line.note && w > 116 && line !== rows[0]) tradePrint(g,tradeText('fulfilled'),x + w - 76,y + 4,72,ink,'end')
    } else {
      if (!compact) g.renderItem(line.stack, x, y)
      let right = Client.font.width(line.value) + 4
      tradePrint(g,line.name,x + (compact ? 0 : 19),y + (compact ? 1 : 4),w - (compact ? 0 : 19) - right,ink,'start')
      tradePrint(g,line.value,x + w - right,y + (compact ? 1 : 4),right,line.deficit ? 0xffa04a31 : 0xff326341,'end')
    }
    y += stride
  })
  let button = tradeBox(nodes.program)
  let hover = nodes.program.isDisplayed() && mx >= button.x && mx < button.x + button.w && my >= button.y && my < button.y + button.h
  let hint = state.error ? Text.translate(state.error) : tradeText(hover ? 'auto_hint' : state.programmed ? 'auto_box' :
    !state.items.length ? 'empty' : state.ready ? 'ready' : 'take')
  if (!rows.length && !tall) tradePrint(g,hint,x,top + 15,w,ink)
  if (tall) tradePrint(g,hint,x,box.y + box.h - 36,w,state.error ? 0xff983929 : ink)
  let tags = {back: '×', clear: tradeText('clear'), program: tradeText(state.programmed ? 'disable' : 'program'), prev: '‹', next: '›'}
  Object.keys(tags).forEach(key => {
    let b = tradeBox(nodes[key])
    let color = key === 'back' ? ink : 0xffffffff
    if (!b.w || !nodes[key].isDisplayed()) return
    if (key === 'back' && !compact) g.fill(b.x + 6,b.y,b.x + b.w - 6,b.y + 13,0xffffedbf | 0)
    tradePrint(g,tags[key],b.x,b.y + 3,b.w,color)
  })
  if (page.total > 1) tradePrint(g,(page.index + 1) + '/' + page.total,x,top,w - 15,ink,'end')
}

function tradeOrderPanel(ui) {
  let state = {items: [], needs: [], contracts: {}, open: false}, last = '', sent = -1, lines = []
  let nodes = {clipboard: Item.of('create:clipboard')}
  let page = {index: 0,total: 1}
  ;['state','primary','energy','summary','sheet','review','clear','back','program','prev','next','desk'].forEach(key => {
    nodes[key] = ui.getElementById('trade-' + key)
  })
  nodes.prev.addEventListener($TradeNavEvents.CLICK, () => { page.index = Math.max(0, page.index - 1) })
  nodes.next.addEventListener($TradeNavEvents.CLICK, () => { page.index = Math.min(page.total - 1, page.index + 1) })
  nodes.review.addClass('trade-closed')
  drawTradeOrder = (g, mx, my) => {
    $TradeRenderSystem.enableBlend()
    $TradeRenderSystem.defaultBlendFunc()
    try {
      if (state.open) tradeSheet(g, state, nodes, lines, page, mx, my)
      tradeFooter(g, state, nodes, mx, my, sent < 0 ? -1 : Date.now() - sent)
    } finally { $TradeRenderSystem.disableBlend() }
  }
  return () => {
    let raw = String(nodes.state.getValue().getString())
    if (raw !== last && raw.indexOf('{') === 0) {
      let next = JSON.parse(raw)
      if (last && next.seq > state.seq) sent = Date.now()
      if (state.open !== next.open) {
        tradeClass(nodes.review, 'trade-closed', !next.open)
        nodes.desk.setActive(!next.open)
        page.index = 0
      }
      if (next.open) {
        lines = tradeBill(next)
        let manual = next.mode === 'village' || !next.items.length ||
          next.items.some(line => tradeLookup[line.key] && tradeLookup[line.key].selector === 'contract')
        tradeClass(nodes.program, 'trade-inapplicable', manual)
        tradeClass(nodes.clear, 'trade-inapplicable', next.programmed)
      }
      state = next
      last = raw
    }
    return state
  }
}
