// priority: 10
const $TradePlanComponents = Java.loadClass('com.simibubi.create.AllDataComponents')
const $TradePlanName = Java.loadClass('net.minecraft.core.component.DataComponents')
const $TradePlanPosition = Java.loadClass('net.minecraft.core.BlockPos')
const $TradePlanBounds = Java.loadClass('net.minecraft.core.Vec3i')
const $TradePlanRotation = Java.loadClass('net.minecraft.world.level.block.Rotation')
const $TradePlanMirror = Java.loadClass('net.minecraft.world.level.block.Mirror')

// Create's schematic table stores these components after reading the uploaded
// template. The pack provides that template on both sides, including singleplayer.
global.expeditionSchematicGoods = row => {
  const plan = Item.of('create:schematic')
  const size = row.bounds
  plan.set($TradePlanComponents.SCHEMATIC_DEPLOYED, false)
  plan.set($TradePlanComponents.SCHEMATIC_OWNER, 'Expedition_Trade_Office')
  plan.set($TradePlanComponents.SCHEMATIC_FILE, String(row.schematic))
  plan.set($TradePlanComponents.SCHEMATIC_ANCHOR, $TradePlanPosition.ZERO)
  plan.set($TradePlanComponents.SCHEMATIC_ROTATION, $TradePlanRotation.NONE)
  plan.set($TradePlanComponents.SCHEMATIC_MIRROR, $TradePlanMirror.NONE)
  plan.set($TradePlanComponents.SCHEMATIC_BOUNDS, new $TradePlanBounds(size[0], size[1], size[2]))
  plan.set($TradePlanName.ITEM_NAME, Text.translate(String(row.name)))
  return plan
}

// Local vehicle archives are independent of the static Create preview files.
const $TradeVehicleStorage = Java.loadClass('com.enxv.aeronauticsstructuretool.vehicle.container.PortableContainerStorage')
const $TradeBase64 = Java.loadClass('com.google.common.io.BaseEncoding').base64()
const $TradeDigest = Java.loadClass('com.google.common.hash.Hashing').sha256()
global.expeditionVehicleFiles = () => {
  let files = {}
  try {
    files = JSON.parse(JsonIO.readString('kubejs/config/expedition_trade_vehicles.json') || '{}') || {}
  } catch (error) {
    console.warn('Cannot read optional vehicle files: ' + error)
  }
  let standard = JSON.parse(JsonIO.readString('kubejs/data/expedition_industry/trade/vehicles.json'))
  Object.keys(standard).forEach(key => { files[key] = standard[key] })
  return files
}

const $TradeCustomData = Java.loadClass('net.minecraft.world.item.component.CustomData')
const tradePackedVehicles = {}
global.expeditionVehicleGoods = (row, archive) => {
  try {
    if (!archive || archive.length > 262144) return null
    // Quotes and automatic orders can repeat each tick. Keep the verified
    // payload, but give each delivered container a fresh native identifier.
    let saved = tradePackedVehicles[row.key]
    if (saved && saved.hash === row.vehicle && saved.archive === archive) {
      let copy = saved.prototypeStack.copy()
      $TradeVehicleStorage.ensureContainerId(copy)
      return copy
    }
    let raw = $TradeBase64.decode(String(archive))
    // Rhino requires a JS array to pass a primitive byte[] to Java methods.
    let bytes = []
    for (let i = 0; i < raw.length; i++) bytes.push(Number(raw[i]))
    if (String($TradeDigest.hashBytes(bytes)) !== row.vehicle) return null
    let stack = Item.of(String(row.item), 1)
    $TradeVehicleStorage.writeStoredBlueprint(stack, String(row.zh), bytes, null, '', false)
    stack.set($TradePlanName.ITEM_NAME, Text.translate(String(row.name)))
    let prototypeStack = stack.copy()
    let tag = stack.get($TradePlanName.CUSTOM_DATA).copyTag()
    tag.remove('ContainerId')
    prototypeStack.set($TradePlanName.CUSTOM_DATA, $TradeCustomData.of(tag))
    tradePackedVehicles[row.key] = {hash: row.vehicle, archive: archive, prototypeStack: prototypeStack}
    return stack
  } catch (error) {
    console.error('Cannot prepare vehicle ' + row.key + ': ' + error)
    return null
  }
}

// Physical plots are allocated at placement time. Only resolve controller pairs
// in the same new plot. Never reuse an absolute block address from a template.
const $TradeVehicleClick = Java.loadClass('net.neoforged.neoforge.event.entity.player.PlayerInteractEvent$RightClickBlock')
const $TradeVehicleBlocks = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries').BLOCK
const tradeControllerHubs = {
  'create:lectern_controller': 'drivebywire:controller_hub',
  'create_tweaked_controllers:tweaked_lectern_controller': 'drivebywire:tweaked_controller_hub'
}
function tradeConnectVehicle(body) {
  let controls = []
  body.getPlot().getLoadedChunks().forEach(holder => {
    holder.getChunk().getBlockEntities().values().forEach(be => {
      let id = String($TradeVehicleBlocks.getKey(be.getBlockState().getBlock()))
      if (tradeControllerHubs[id]) controls.push({be: be, hub: tradeControllerHubs[id]})
    })
  })
  if (!controls.length) return
  controls.forEach(pair => {
    let be = pair.be, tag = be.getPersistentData()
    if (!tag.contains('expeditionTradeHub', 10)) return
    let offset = tag.getCompound('expeditionTradeHub')
    let target = be.getBlockPos().offset(offset.getInt('dx'), offset.getInt('dy'), offset.getInt('dz'))
    if (!body.getPlot().contains(target.getX(), target.getZ())) return
    if (String($TradeVehicleBlocks.getKey(be.getLevel().getBlockState(target).getBlock())) !== pair.hub) return
    be.drivebywire$setHubPos(target)
    tag.remove('expeditionTradeHub')
    be.setChanged()
  })
}

NativeEvents.onEvent($TradeVehicleClick, event => {
  let level = event.getLevel()
  if (level.isClientSide() || event.isCanceled()) return
  let stack = event.getItemStack()
  if (String(stack.id) !== 'create_aeronautics_toolgun:disposable_vehicle_container' ||
      !$TradeVehicleStorage.hasStoredBlueprint(stack)) return
  let name = String($TradeVehicleStorage.readStoredName(stack, ''))
  if (!global.expeditionTradeCatalog.some(r => r.controller && r.zh === name)) return
  let container = level.sable$getPlotContainer(), previous = {}
  if (!container) return
  container.getAllSubLevels().forEach(body => { previous[String(body.getPlot().getCenterBlock())] = true })
  level.getServer().scheduleInTicks(2, () => {
    container.getAllSubLevels().forEach(body => {
      if (!previous[String(body.getPlot().getCenterBlock())]) tradeConnectVehicle(body)
    })
  })
})

// Four menus rotate on elapsed server ticks. Sleeping and /time set affect the
// daylight clock only. Each player has one persistent timestamp per accepted dish.
function expeditionMealPeriod(server) {
  return Math.floor(server.overworld().getTime() / 24000)
}

function expeditionMealClaim(player, row) {
  return 'expedition_trade_meal_' + String(player.getUuid()) + '_' + row.key
}

global.expeditionContractStatus = (player, row) => {
  if (row.selector !== 'contract') return 'closed'
  const server = player.getServer()
  const period = expeditionMealPeriod(server)
  if (period % 4 !== row.cycle) return 'closed'
  const claimed = server.getPersistentData().getLong(expeditionMealClaim(player, row))
  return claimed >= period + 1 ? 'done' : 'open'
}

global.expeditionContractAvailable = (player, row) =>
  global.expeditionContractStatus(player, row) === 'open'

global.expeditionContractComplete = (player, row) => {
  if (!global.expeditionContractAvailable(player, row)) return false
  const server = player.getServer()
  server.getPersistentData().putLong(expeditionMealClaim(player, row), expeditionMealPeriod(server) + 1)
  return true
}
