const $TradeMachineUI = Java.loadClass('com.lowdragmc.mbd2.common.machine.definition.config.event.MachineUIEvent')
const $TradeLoad = Java.loadClass('com.lowdragmc.mbd2.common.machine.definition.config.event.MachineOnLoadEvent')
const $TradeBeforeRecipe = Java.loadClass('com.lowdragmc.mbd2.common.machine.definition.config.event.MachineBeforeRecipeWorkingEvent')
const $TradeDrops = Java.loadClass('com.lowdragmc.mbd2.common.machine.definition.config.event.MachineDropsEvent')
const $TradeSlots = Java.loadClass('com.lowdragmc.mbd2.common.trait.item.ItemSlotCapabilityTrait')
const $TradeEnergy = Java.loadClass('com.lowdragmc.mbd2.common.trait.forgeenergy.ForgeEnergyCapabilityTrait')
const $TradeEvents = Java.loadClass('com.lowdragmc.lowdraglib2.gui.ui.event.UIEvents')
const $TradeBinding = Java.loadClass('com.lowdragmc.lowdraglib2.gui.sync.bindings.impl.DataBindingBuilder')
const $TradeMenu = Java.loadClass('com.lowdragmc.lowdraglib2.gui.holder.ModularUIContainerMenu')
const $TradeBlockHolder = Java.loadClass('com.lowdragmc.lowdraglib2.gui.factory.BlockUIMenuType$BlockUIHolder')
const $TradeComponents = Java.loadClass('net.minecraft.core.component.DataComponents')
const $TradeLocation = Java.loadClass('net.minecraft.resources.ResourceLocation')
const $TradeText = Java.loadClass('net.minecraft.network.chat.Component')
const $TradeStack = Java.loadClass('net.minecraft.world.item.ItemStack')
const $TradeTransfer = Java.loadClass('com.lowdragmc.lowdraglib2.misc.ItemStackTransfer')
const $TradeHelper = Java.loadClass('net.neoforged.neoforge.items.ItemHandlerHelper')

global.expeditionTradeCatalog = JSON.parse(JsonIO.readString('kubejs/data/expedition_industry/trade/catalog.json'))
// Optional files are installed separately. Keep the card order identical on
// both sides, even when only one player has the local templates.
const $TradeSchematic = Java.loadClass('com.simibubi.create.content.schematics.SchematicItem')
global.expeditionPlanFiles = () => {
  try {
    return JSON.parse(JsonIO.readString('kubejs/config/expedition_trade_plans.json') || '{}') || {}
  } catch (error) {
    console.warn('Ignoring invalid local schematic index: ' + error)
    return {}
  }
}
const tradeFiles = global.expeditionPlanFiles()
const tradeVehicles = global.expeditionVehicleFiles()
function tradeStocked(row) {
  return (!row.localPlan || tradeFiles[row.key] === row.localPlan) &&
    (!row.vehicle || typeof tradeVehicles[row.key] === 'string')
}
const tradePlanFlags = global.expeditionTradeCatalog.filter(row => row.localPlan)
  .map(row => tradeStocked(row) ? '1' : '0').join('')
const tradeListingByKey = {}
global.expeditionTradeCatalog.forEach(row => { tradeListingByKey[row.key] = row })
const tradeContracts = global.expeditionTradeCatalog.filter(row => row.selector === 'contract')
const tradeMetals = global.expeditionTradeCatalog.filter(row => row.selector === 'sell')
const tradeMetalLimit = 80
const tradeMilestones = {
  nether: 'minecraft:story/enter_the_nether', end: 'minecraft:story/enter_the_end',
  dragon: 'minecraft:end/kill_dragon', wither: 'minecraft:nether/create_beacon'
}
const tradeTickCount = 100
const tradeEnergyPerBatch = 2400
const tradeMaxBatches = 20
const tradePrefix = 'gui.expedition_industry.trade_'

global.expeditionTradeOrder = row => {
  let order = Item.of('expedition_industry:purchase_order', 1, {
    'minecraft:custom_data': {listing: String(row.key)}
  })
  order.set($TradeComponents.ITEM_NAME, Text.translate(tradePrefix + 'order_name', Text.translate(String(row.name))))
  return order
}

function tradeStation(machine) {
  return String(machine.getDefinition().id()) === 'expedition_industry:trading_station'
}

function tradeStorage(machine, side) {
  return machine.getTraitByName($TradeSlots, 'item_' + side).storage
}

function tradeSave(machine, tag) {
  machine.setCustomData(tag)
  machine.markDirty()
}

// A saved ItemStackHandler carries its previous size even when the definition grows.
NativeEvents.onEvent($TradeLoad, event => {
  let machine = event.machine
  if (!tradeStation(machine) || machine.getLevel().isClientSide()) return
  let drawers = ['item_input', 'item_output']
  drawers.forEach(name => {
    let trait = machine.getTraitByName($TradeSlots, name)
    let storage = trait.storage
    let target = trait.getDefinition().getSlotSize()
    if (storage.getSlots() >= target) return
    let stacks = []
    for (let slot = 0; slot < storage.getSlots(); slot++) stacks.push(storage.getStackInSlot(slot).copy())
    storage.setSize(target)
    stacks.forEach((stack, slot) => storage.setStackInSlot(slot, stack))
    machine.markDirty()
  })
})

function tradeSame(a, b) {
  return $TradeStack.isSameItemSameComponents(a, b)
}

function tradeMatches(line, current) {
  // Meals can carry a cooking quality, which does not change the requested dish.
  return line.dish ? $TradeStack.isSameItem(line.stack, current) : tradeSame(line.stack, current)
}

function tradeCount(storage, line) {
  let total = 0
  for (let i = 0; i < storage.getSlots(); i++) {
    let current = storage.getStackInSlot(i)
    if (tradeMatches(line, current)) total += current.getCount()
  }
  return total
}

function tradeReplace(storage, contents) {
  for (let i = 0; i < storage.getSlots(); i++) {
    let stack = contents.getStackInSlot(i)
    if (!$TradeStack.matches(stack, storage.getStackInSlot(i))) storage.setStackInSlot(i, stack.copy())
  }
}

function tradeTake(storage, line) {
  let left = line.count
  for (let i = 0; i < storage.getSlots() && left > 0; i++) {
    if (tradeMatches(line, storage.getStackInSlot(i))) left -= storage.extractItem(i, left, false).getCount()
  }
  return left === 0
}

function tradeInsert(storage, stack) {
  return $TradeHelper.insertItemStacked(storage, stack.copy(), false).isEmpty()
}

function tradeAvailable(player, row) {
  if (!tradeStocked(row)) return 'unavailable'
  if (row.gate) {
    if (!player || !tradeMilestones[row.gate]) return 'restricted'
    let milestone = player.getServer().getAdvancements().get($TradeLocation.parse(tradeMilestones[row.gate]))
    if (!milestone || !player.getAdvancements().getOrStartProgress(milestone).isDone()) return 'restricted'
  }
  if (row.selector === 'contract' && (!player || !global.expeditionContractAvailable(player, row))) return 'unavailable'
  return ''
}

function tradeMode(row) {
  return row.selector === 'sell' || row.selector === 'contract' ? 'deliver' : 'buy'
}

// Each account keeps one record on the server, shared across all dimensions.
// Unprogrammed hoppers share one pool separate from the operators' UUIDs.
function tradeMetalAccount(server, owner) {
  let store = server.getPersistentData()
  let key = 'expedition_trade_metal_' + String(owner)
  let cycle = Math.floor(server.overworld().getTime() / 24000)
  let entry = store.getCompound(key)
  let paid = entry.getLong('cycle') === cycle ? entry.getInt('earned') : 0
  return {remaining: tradeMetalLimit - paid, record: amount => {
    let update = entry.copy()
    update.putLong('cycle', cycle)
    update.putInt('earned', paid + amount)
    store.put(key, update)
  }}
}

function tradeGoods(row) {
  if (row.vehicle) return global.expeditionVehicleGoods(row, tradeVehicles[row.key])
  if (row.schematic) return global.expeditionSchematicGoods(row)
  if (row.contents) return Item.of(String(row.item), 1, {'minecraft:container': row.contents})
  return Item.of(String(row.item), Number(row.amount))
}

function tradeNeed(plan, stack, batches) {
  let count = stack.getCount() * batches
  let match = plan.needs.find(line => tradeSame(line.stack, stack))
  if (match) match.count += count
  else plan.needs.push({stack: stack.copyWithCount(1), count: count})
}

// Only keys and batch counts survive programming. Prices, components and locks
// are always looked up on the server, including after a data pack update.
function tradeCatalogPlan(items, player, automated) {
  let plan = {needs: [], goods: [], batches: 0, mode: 'buy'}
  if (!items.length) return {error: 'empty'}
  for (let i = 0; i < items.length; i++) {
    let entry = items[i]
    let row = tradeListingByKey[entry.key]
    if (!row || !row.item || entry.count < 1 || entry.count !== Math.floor(entry.count)) return {error: 'unavailable'}
    if (row.selector === 'contract') {
      if (automated) return {error: 'manual_only'}
      if (items.length !== 1 || entry.count !== 1) return {error: 'mixed'}
      plan.commit = () => global.expeditionContractComplete(player, row)
    }
    let locked = tradeAvailable(player, row)
    if (locked) return {error: locked}
    if (i && plan.mode !== tradeMode(row)) return {error: 'mixed'}
    plan.mode = tradeMode(row)
    plan.batches += entry.count
    if (plan.batches > tradeMaxBatches) return {error: 'limit'}
    if (row.vehicle) {
      plan.archiveSize = (plan.archiveSize || 0) + tradeVehicles[row.key].length * entry.count
      if (plan.archiveSize > 1048576) return {error: 'limit'}
    }
    // Build one sealed container per purchase, even for identical vehicles.
    // Only the server's catalog and verified archive can supply the payload.
    let goods = tradeGoods(row)
    if (row.localPlan && !row.vehicle) {
      if (!plan.templates) plan.templates = []
      plan.templates.push({stack: goods, bounds: row.bounds})
    }
    let cost = Item.of(String(row.currency || 'expedition_industry:trade_credit'), Number(row.price))
    if (!goods || goods.isEmpty() || cost.isEmpty()) return {error: 'unavailable'}
    let sale = plan.mode === 'deliver'
    if (row.selector === 'sell') plan.metal = (plan.metal || 0) + Number(row.price) * entry.count
    tradeNeed(plan, sale ? goods : cost, entry.count)
    if (row.selector === 'contract') plan.needs[0].dish = true
    if (!sale) {
      let selector = row.selector === 'order' ? 'minecraft:paper' : row.selector
      tradeNeed(plan, Item.of(String(selector)), entry.count)
    }
    for (let n = 0; n < entry.count; n++) {
      if (n && row.vehicle) {
        goods = tradeGoods(row)
        if (!goods || goods.isEmpty()) return {error: 'unavailable'}
      }
      plan.goods.push(sale ? cost : goods)
    }
  }
  return plan
}

function tradeVillagePlan(offer) {
  if (!offer || !offer.costs.length || !offer.result || offer.result.isEmpty()) return {error: 'unavailable'}
  let plan = {needs: [], goods: [offer.result.copy()], batches: 1, mode: 'village', commit: offer.commit}
  offer.costs.forEach(stack => { if (!stack.isEmpty()) tradeNeed(plan, stack, 1) })
  return plan.needs.length ? plan : {error: 'unavailable'}
}

function tradeSameOffer(before, after) {
  if (after.error || before.needs.length !== after.needs.length) return false
  if (!$TradeStack.matches(before.goods[0], after.goods[0])) return false
  return before.needs.every((line, i) => line.count === after.needs[i].count && tradeSame(line.stack, after.needs[i].stack))
}

function tradeFunded(input, plan) {
  return plan.needs.every(line => tradeCount(input, line) >= line.count)
}

// Move only missing ingredients from the 36 ordinary inventory slots. Build
// both changes on copies so an unavailable slot never consumes a stack.
function tradeStage(machine, player, plan) {
  let input = tradeStorage(machine, 'input')
  let next = input.copy()
  let inventory = player.getInventory()
  let moves = []
  for (let i = 0; i < plan.needs.length; i++) {
    let line = plan.needs[i]
    let missing = line.count - tradeCount(next, line)
    for (let slot = 0; slot < 36 && missing > 0; slot++) {
      let source = inventory.getItem(slot)
      if (!tradeMatches(line, source)) continue
      let count = Math.min(missing, source.getCount())
      if (!tradeInsert(next, source.copyWithCount(count))) return 'input_full'
      moves.push({slot: slot, count: count, before: source.copy()})
      missing -= count
    }
    if (missing > 0) return 'missing'
  }
  let previous = input.copy()
  let previousData = machine.getCustomData().copy()
  let data = previousData.copy()
  data.putUUID('tradeStagedBy', player.getUuid())
  try {
    moves.forEach(move => inventory.setItem(move.slot, move.before.copyWithCount(move.before.getCount() - move.count)))
    tradeReplace(input, next)
    tradeSave(machine, data)
    inventory.setChanged()
  } catch (e) {
    tradeReplace(input, previous)
    tradeSave(machine, previousData)
    moves.forEach(move => inventory.setItem(move.slot, move.before))
    inventory.setChanged()
    throw e
  }
  return ''
}

function tradeBusy(machine) {
  return !machine.getRecipeLogic().isIdle() || machine.getCustomData().contains('tradeCargo')
}

function tradeCanOperate(machine) {
  return !machine.getHolder().isRemoved() && machine.runRecipeLogic()
}

function tradeSubmit(machine, plan, automatic, owner) {
  if (plan.error) return plan.error
  if (!tradeCanOperate(machine)) return 'unformed'
  if (tradeBusy(machine)) return 'busy'
  let account = plan.metal ? tradeMetalAccount(machine.getLevel().getServer(), owner) : null
  if (account && plan.metal > account.remaining) return 'quota'
  let input = tradeStorage(machine, 'input')
  let paid = input.copy()
  if (!plan.needs.every(line => tradeTake(paid, line))) return 'missing'
  let output = tradeStorage(machine, 'output').copy()
  let cargo = new $TradeTransfer()
  cargo.setSize(output.getSlots())
  if (!plan.goods.every(stack => tradeInsert(output, stack) && tradeInsert(cargo, stack))) return 'output_full'
  let power = machine.getTraitByName($TradeEnergy, 'forge_energy_storage').storage
  let fee = tradeEnergyPerBatch * plan.batches
  if (power.getEnergyStored() < fee) return 'no_power'
  let level = machine.getLevel()
  // Create returns a zero-sized template when a file is missing or unreadable.
  // Check after stock/space checks and before extracting energy or items.
  if (plan.templates && !plan.templates.every(entry => {
    let size = $TradeSchematic.loadSchematic(level, entry.stack).getSize()
    let bounds = entry.bounds
    return size.getX() === bounds[0] && size.getY() === bounds[1] && size.getZ() === bounds[2]
  })) return 'unavailable'
  let previous = machine.getCustomData().copy()
  let pending = previous.copy()
  pending.put('tradeCargo', cargo.serializeNBT(level.registryAccess()))
  pending.putLong('tradeArrival', level.getTime() + tradeTickCount)
  if (automatic) pending.remove('tradeRequested')
  let original = input.copy()
  let spent = power.extractEnergy(fee, false)
  if (spent !== fee) {
    power.receiveEnergy(spent, false)
    return 'no_power'
  }
  let accepted = false
  try {
    tradeReplace(input, paid)
    tradeSave(machine, pending)
    if (account) account.record(plan.metal)
    accepted = !plan.commit || plan.commit() === true
  } finally {
    if (!accepted) {
      tradeReplace(input, original)
      power.receiveEnergy(spent, false)
      tradeSave(machine, previous)
    }
  }
  return accepted ? '' : 'unavailable'
}

function tradeHasViewer(machine) {
  let active = false
  machine.getLevel().getPlayers().forEach(viewer => {
    let menu = viewer.containerMenu
    if (menu instanceof $TradeMenu && menu.uiHolder instanceof $TradeBlockHolder &&
        menu.uiHolder.pos.toShortString() === machine.getPos().toShortString()) active = true
  })
  return active
}

// A hand-filled drawer must not start a native recipe during checkout.
NativeEvents.onEvent($TradeBeforeRecipe, event => {
  if (!tradeStation(event.machine)) return
  let data = event.machine.getCustomData()
  if (data.contains('tradeCargo') || data.contains('tradeProgram') || data.hasUUID('tradeStagedBy') ||
      tradeHasViewer(event.machine)) event.setCanceled(true)
})

function tradeHopper(machine) {
  let input = machine.getTraitByName($TradeSlots, 'item_input')
  if (input.isEmpty() || tradeBusy(machine)) return
  for (let i = 0; i < tradeMetals.length; i++) {
    let row = tradeMetals[i]
    let plan = tradeCatalogPlan([{key: row.key, count: 1}], null, true)
    if (plan.error || !tradeFunded(input.storage, plan)) continue
    if (tradeHasViewer(machine)) return
    if (!tradeSubmit(machine, plan, false, 'hopper')) return
  }
}

function tradeCargo(machine) {
  let cargo = new $TradeTransfer()
  cargo.deserializeNBT(machine.getLevel().registryAccess(), machine.getCustomData().getCompound('tradeCargo'))
  return cargo
}

function tradeDeliver(machine) {
  let output = tradeStorage(machine, 'output')
  let next = output.copy()
  let cargo = tradeCargo(machine)
  for (let i = 0; i < cargo.getSlots(); i++) {
    let stack = cargo.getStackInSlot(i)
    if (!stack.isEmpty() && !tradeInsert(next, stack)) return
  }
  let done = machine.getCustomData().copy()
  done.remove('tradeArrival')
  done.remove('tradeCargo')
  let previous = output.copy()
  try {
    tradeReplace(output, next)
    tradeSave(machine, done)
  } catch (e) {
    tradeReplace(output, previous)
    throw e
  }
}

NativeEvents.onEvent($TradeDrops, event => {
  if (!tradeStation(event.machine) || !event.machine.getCustomData().contains('tradeCargo')) return
  let cargo = tradeCargo(event.machine)
  for (let i = 0; i < cargo.getSlots(); i++) {
    let stack = cargo.getStackInSlot(i)
    if (!stack.isEmpty()) event.drops.add(stack)
  }
})

function tradeProgramItems(data) {
  return JSON.parse(String(data.getString('tradeProgram')))
}

function tradeProgram(machine, player, items, pulse) {
  let data = machine.getCustomData().copy()
  if (data.contains('tradeProgram')) {
    if (String(player.getUuid()) !== String(data.getUUID('tradeOperator')) && !player.hasPermissions(2)) return 'program_locked'
    let keys = ['tradeProgram', 'tradeOperator', 'tradePulse', 'tradePowered', 'tradeRequested', 'tradeFault']
    keys.forEach(key => data.remove(key))
    if (!machine.getTraitByName($TradeSlots, 'item_input').isEmpty()) data.putUUID('tradeStagedBy', player.getUuid())
  } else {
    if (tradeBusy(machine)) return 'busy'
    if (data.hasUUID('tradeStagedBy') && String(player.getUuid()) !== String(data.getUUID('tradeStagedBy'))) return 'reserved'
    let plan = tradeCatalogPlan(items, player, true)
    if (plan.error) return plan.error
    data.remove('tradeStagedBy')
    data.putString('tradeProgram', JSON.stringify(items))
    data.putUUID('tradeOperator', player.getUuid())
    data.putBoolean('tradePulse', pulse)
    data.putBoolean('tradePowered', machine.getLevel().hasNeighborSignal(machine.getPos()))
  }
  tradeSave(machine, data)
  return ''
}

global.expeditionTradeTick = machine => {
  let data = machine.getCustomData()
  if (data.hasUUID('tradeStagedBy') && machine.getTraitByName($TradeSlots, 'item_input').isEmpty()) {
    data = data.copy()
    data.remove('tradeStagedBy')
    tradeSave(machine, data)
  }
  let level = machine.getLevel()
  if (data.getBoolean('tradePulse')) {
    let powered = level.hasNeighborSignal(machine.getPos())
    if (powered !== data.getBoolean('tradePowered')) {
      data = data.copy()
      data.putBoolean('tradePowered', powered)
      if (powered) data.putBoolean('tradeRequested', true)
      tradeSave(machine, data)
    }
  }
  let now = level.getTime()
  if (data.contains('tradeCargo')) {
    if (now >= data.getLong('tradeArrival') && tradeCanOperate(machine)) tradeDeliver(machine)
    return
  }
  if (now % 10 !== 0 || !tradeCanOperate(machine)) return
  if (!data.contains('tradeProgram')) {
    if (!data.hasUUID('tradeStagedBy')) tradeHopper(machine)
    return
  }
  if (data.getBoolean('tradePulse') && !data.getBoolean('tradeRequested')) return
  let operator = data.getUUID('tradeOperator')
  let owner = level.getServer().getPlayerList().getPlayer(operator)
  let plan = tradeCatalogPlan(tradeProgramItems(data), owner, true)
  let error = tradeSubmit(machine, plan, true, operator)
  let current = machine.getCustomData()
  if (String(current.getString('tradeFault')) !== error) {
    let update = current.copy()
    update.putString('tradeFault', error)
    tradeSave(machine, update)
  }
}

function tradeEta(machine, output) {
  let data = machine.getCustomData()
  let logic = machine.getRecipeLogic()
  if (data.contains('tradeCargo')) {
    let ticks = data.getLong('tradeArrival') - machine.getLevel().getTime()
    return ticks > 0 ? Text.translate(tradePrefix + 'flight_due', String(Math.ceil(ticks / 20)))
      : Text.translate(tradePrefix + 'flight_hold')
  }
  if (logic.isWorking()) {
    let ticks = Math.max(0, logic.getDuration() - logic.getProgress())
    return Text.translate(tradePrefix + 'flight_due', String(Math.ceil(ticks / 20)))
  }
  if (logic.isWaiting() || logic.isSuspend()) return Text.translate(tradePrefix + 'flight_hold')
  for (let slot = 0; slot < output.getSlots(); slot++)
    if (!output.getStackInSlot(slot).isEmpty()) return Text.translate(tradePrefix + 'flight_arrived')
  return Text.translate(tradePrefix + 'flight_idle')
}

NativeEvents.onEvent($TradeMachineUI, event => {
  if (!event.ui.selectId('trade-market').findFirst().isPresent()) return
  let machine = event.machine
  let player = event.player
  let input = tradeStorage(machine, 'input')
  let output = tradeStorage(machine, 'output')
  let state = {items: [], mode: 'buy', open: false, ready: false, error: '', seq: 0}
  let selectedOffer = null
  let quote = null
  let program = ''
  let submittedAt = -100
  let stagedAt = -100

  function syncProgram() {
    if (machine.getLevel().isClientSide()) return
    let current = String(machine.getCustomData().getString('tradeProgram'))
    if (current === program) return
    program = current
    state.ready = false
    selectedOffer = null
    if (program) {
      state.items = JSON.parse(program)
      quote = tradeCatalogPlan(state.items, player, true)
      state.mode = quote.mode || 'buy'
    } else {
      quote = tradeCatalogPlan(state.items, player, false)
      if (quote.error) clear()
    }
  }

  function status() {
    syncProgram()
    let data = machine.getCustomData()
    let now = machine.getLevel().getTime()
    let cargo = data.contains('tradeCargo')
    let remaining = data.getLong('tradeArrival') - now
    let contracts = {}
    let quota = 0
    if (!machine.getLevel().isClientSide()) {
      quota = tradeMetalAccount(player.getServer(), player.getUuid()).remaining
      tradeContracts.forEach(row => {
        let availability = global.expeditionContractStatus(player, row)
        if (availability !== 'closed') contracts[row.key] = availability
      })
    }
    let needs = []
    if (quote && !quote.error) {
      quote.needs.forEach(line => needs.push({
        id: String(line.stack.id), name: String(line.stack.getHoverName().getString()),
        count: line.count, have: Math.min(line.count, tradeCount(input, line))
      }))
    }
    let fault = state.error || String(data.getString('tradeFault'))
    if (state.ready && needs.some(line => line.have < line.count)) state.ready = false
    return $TradeText.literal(JSON.stringify({
      items: state.items, plans: tradePlanFlags, needs: needs, contracts: contracts, quota: quota, open: state.open, ready: state.ready,
      seq: state.seq, mode: state.mode, error: fault ? tradePrefix + fault : '',
      programmed: !!program, trigger: program ? (data.getBoolean('tradePulse') ? 'pulse' : 'supply') : '',
      waiting: data.getBoolean('tradeRequested'), busy: tradeBusy(machine),
      progress: cargo ? Math.max(0, Math.min(1, 1 - remaining / tradeTickCount)) : 0
    }))
  }

  function allowed() {
    let menu = event.ui.getRootElement().getModularUI()
    if (!menu || player.containerMenu !== menu.getMenu() || !player.containerMenu.stillValid(player)) return false
    if (!global.expeditionTerminalAccess(machine, player)) return false
    if (machine.getLevel().getTime() - submittedAt < 10) return false
    syncProgram()
    state.error = ''
    if (!tradeCanOperate(machine)) return fail('unformed')
    return true
  }

  function fail(reason) {
    state.error = reason
    player.displayClientMessage(Text.translate(tradePrefix + reason), true)
    return false
  }

  function clear() {
    state.items = []
    state.open = false
    state.ready = false
    state.mode = 'buy'
    selectedOffer = null
    quote = null
  }

  function selectOffer(key, supplier) {
    if (!allowed()) return false
    if (program) return fail('program_active')
    let next = tradeVillagePlan(supplier())
    if (next.error) return fail(next.error)
    let result = next.goods[0]
    state.items = [{key: String(key), count: 1, id: String(result.id),
      amount: result.getCount(), name: String(result.getHoverName().getString())}]
    state.mode = next.mode
    state.ready = false
    state.open = true
    quote = next
    selectedOffer = supplier
    return true
  }

  function editCart(row, button) {
    if (!allowed() || state.open || button < 0 || button > 1) return
    if (program) return fail('program_active')
    if (selectedOffer) return fail('mixed')
    let items = state.items.map(line => ({key: line.key, count: line.count}))
    let existing = items.find(line => line.key === row.key)
    if (button === 1) {
      if (!existing) return
      if (--existing.count === 0) items.splice(items.indexOf(existing), 1)
    } else if (existing) existing.count++
    else items.push({key: row.key, count: 1})
    if (!items.length) return clear()
    let next = tradeCatalogPlan(items, player, false)
    if (next.error) return fail(next.error)
    state.items = items
    state.mode = next.mode
    state.ready = false
    quote = next
  }

  function primary() {
    if (!state.open) {
      state.open = true
      return
    }
    if (program) return fail('program_active')
    let data = machine.getCustomData()
    if (data.hasUUID('tradeStagedBy') && String(player.getUuid()) !== String(data.getUUID('tradeStagedBy'))) return fail('reserved')
    if (tradeBusy(machine)) return fail('busy')
    let current = selectedOffer ? tradeVillagePlan(selectedOffer()) : tradeCatalogPlan(state.items, player, false)
    if (current.error) return fail(current.error)
    if (current.metal && current.metal > tradeMetalAccount(player.getServer(), player.getUuid()).remaining)
      return fail('quota')
    if (selectedOffer && !tradeSameOffer(quote, current)) return fail('unavailable')
    let now = machine.getLevel().getTime()
    if (!state.ready || !tradeFunded(input, current)) {
      state.ready = false
      let error = tradeStage(machine, player, current)
      if (error) return fail(error)
      state.ready = true
      stagedAt = now
      return
    }
    // A repeated packet or double-click on "prepare" cannot confirm in the same tick.
    if (now <= stagedAt) return
    let error = tradeSubmit(machine, current, false, player.getUuid())
    if (error) return fail(error)
    state.seq++
    submittedAt = now
    clear()
  }

  function bind(id, action) {
    event.ui.selectId('trade-' + id).findFirst().get().addServerEventListener($TradeEvents.CLICK, click => {
      if (allowed() && (click.button === 0 || (id === 'program' && click.button === 1))) action(click)
    })
  }

  event.ui.selectId('trade-state').findFirst().get().bind($TradeBinding.componentS2C(status).build())
  event.ui.selectId('trade-eta').findFirst().get().bind($TradeBinding.componentS2C(() => tradeEta(machine, output)).build())
  event.ui.selectRegex('^trade-product-').forEach(card => {
    let row = tradeListingByKey[String(card.getId()).substring('trade-product-'.length)]
    if (row) card.addServerEventListener($TradeEvents.CLICK, click => editCart(row, click.button))
  })
  bind('primary', primary)
  bind('summary', () => { state.open = !state.open })
  bind('back', () => { state.open = false })
  bind('clear', () => {
    if (program) return fail('program_active')
    if (state.open) clear()
  })
  bind('program', click => {
    if (!state.open) return
    if (selectedOffer) return fail('manual_only')
    let error = tradeProgram(machine, player, state.items, click.button === 1)
    if (error) return fail(error)
    syncProgram()
  })
  global.expeditionBindVillageShop(event, selectOffer)
})
