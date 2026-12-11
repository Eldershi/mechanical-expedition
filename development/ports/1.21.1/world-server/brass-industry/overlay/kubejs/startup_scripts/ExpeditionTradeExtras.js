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
