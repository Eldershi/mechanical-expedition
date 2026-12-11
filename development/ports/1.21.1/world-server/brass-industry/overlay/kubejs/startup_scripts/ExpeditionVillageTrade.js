// All links, stock and prices are resolved on the server. The client chooses only a visible card.
const $VillageAnchorClick = Java.loadClass('net.neoforged.neoforge.event.entity.player.PlayerInteractEvent$RightClickBlock')
const $VillageEvents = Java.loadClass('com.lowdragmc.lowdraglib2.gui.ui.event.UIEvents')
const $VillageBinding = Java.loadClass('com.lowdragmc.lowdraglib2.gui.sync.bindings.impl.DataBindingBuilder')
const $VillageBlocks = Java.loadClass('net.minecraft.world.level.block.Blocks')
const $VillageStack = Java.loadClass('net.minecraft.world.item.ItemStack')
const $VillageHand = Java.loadClass('net.minecraft.world.InteractionHand')
const $VillagePos = Java.loadClass('net.minecraft.core.BlockPos')
const $VillageBox = Java.loadClass('net.minecraft.world.phys.AABB')
const $VillageTag = Java.loadClass('net.minecraft.nbt.CompoundTag')
const $VillageMob = Java.loadClass('net.minecraft.world.entity.Mob')
const $VillageMerchant = Java.loadClass('net.minecraft.world.item.trading.Merchant')
const $VillageResident = Java.loadClass('net.minecraft.world.entity.npc.Villager')
const $VillageText = Java.loadClass('net.minecraft.network.chat.Component')
const $VillageMemory = Java.loadClass('net.minecraft.world.entity.ai.memory.MemoryModuleType')
const $VillageRegistry = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries')
const $VillageStats = Java.loadClass('net.minecraft.stats.Stats')
const $VillageEffects = Java.loadClass('net.minecraft.world.effect.MobEffects')
const $VillageClaims = Platform.isLoaded('ftbchunks') ? Java.loadClass('dev.ftb.mods.ftbchunks.api.FTBChunksAPI') : null
const $VillageProtection = $VillageClaims ? Java.loadClass('dev.ftb.mods.ftbchunks.api.Protection') : null
const $VillageBoarwarf = Platform.isLoaded('eternal_starlight') ?
  Java.loadClass('cn.leolezury.eternalstarlight.common.entity.living.npc.boarwarf.Boarwarf') : null
const villageLanguage = 'gui.expedition_industry.village_'
const villageLinkKey = 'tradeVillage'
const villageMarkKey = 'expeditionVillageBell'
const villagePageSize = 8
const villageWizards = ['irons_spellbooks:priest', 'irons_spellbooks:apothecarist',
  'irons_spellbooks:pyromancer', 'irons_spellbooks:cryomancer']
const villageRadius = 96
const villageVisitRadius = 48

function villageAccess(player, position, entity) {
  if (player.isSpectator() || !player.isAlive()) return false
  if (!$VillageClaims) return true
  const claims = $VillageClaims.api()
  if (!claims.isManagerLoaded()) return false
  const use = entity ? $VillageProtection.INTERACT_ENTITY : $VillageProtection.INTERACT_BLOCK
  return !claims.getManager().shouldPreventInteraction(player, $VillageHand.MAIN_HAND, position, use, entity)
}

function villageBellError(level, player, pos) {
  if (!level.hasChunkAt(pos)) return 'unloaded'
  if (!level.mayInteract(player, pos) || !villageAccess(player, pos, null)) return 'denied'
  return level.getBlockState(pos).getBlock() === $VillageBlocks.BELL && level.isVillage(pos) ? '' : 'missing'
}

NativeEvents.onEvent($VillageAnchorClick, event => {
  const level = event.getLevel()
  if (level.isClientSide() || event.isCanceled() || event.getHand() !== $VillageHand.MAIN_HAND) return
  const player = event.getEntity()
  if (!player.isShiftKeyDown() || String(event.getItemStack().id) !== 'minecraft:compass') return
  const pos = event.getPos()
  if (!player.canInteractWithBlock(pos, 1) || level.getBlockState(pos).getBlock() !== $VillageBlocks.BELL) return
  const issue = villageBellError(level, player, pos)
  if (issue) {
    player.displayClientMessage(Text.translate(villageLanguage + issue), true)
    return
  }
  const mark = new $VillageTag()
  mark.putString('dimension', String(level.getDimension()))
  mark.putInt('x', pos.getX())
  mark.putInt('y', pos.getY())
  mark.putInt('z', pos.getZ())
  player.getPersistentData().put(villageMarkKey, mark)
  player.displayClientMessage(Text.translate(villageLanguage + 'saved', pos.toShortString()), true)
})

function villagePosition(mark) {
  return new $VillagePos(mark.getInt('x'), mark.getInt('y'), mark.getInt('z'))
}

function villageChangeLink(machine, player, link) {
  const level = machine.getLevel()
  const data = machine.getCustomData().copy()
  const existing = data.getCompound(villageLinkKey)
  if (existing.hasUUID('owner') && String(existing.getUUID('owner')) !== String(player.getUuid()) &&
      !player.hasPermissions(2)) return 'owner'
  if (link) {
    const mark = player.getPersistentData().getCompound(villageMarkKey).copy()
    if (mark.isEmpty()) return 'hint'
    if (String(mark.getString('dimension')) !== String(level.getDimension())) return 'dimension'
    const issue = villageBellError(level, player, villagePosition(mark))
    if (issue) return issue
    mark.putUUID('owner', player.getUuid())
    data.put(villageLinkKey, mark)
  } else data.remove(villageLinkKey)
  machine.setCustomData(data)
  machine.markDirty()
  return ''
}

function villageType(trader) {
  return String($VillageRegistry.ENTITY_TYPE.getKey(trader.getEntityType()))
}

function villageProfession(trader) {
  return trader instanceof $VillageResident ?
    String($VillageRegistry.VILLAGER_PROFESSION.getKey(trader.getVillagerData().getProfession())) : ''
}

// Custom traders with extra requirements must opt in here. A Merchant implementation alone
// does not imply that a boss, quest giver or hostile entity can sell to this player.
function villageEligible(player, trader, kind) {
  if (!trader.isAlive() || trader.isRemoved() || trader.isBaby() || trader.isSleeping() ||
      trader.getTradingPlayer() || trader.getTarget()) return false
  if (!villageAccess(player, trader.blockPosition(), trader)) return false
  if (villageWizards.indexOf(kind) >= 0) return !trader.isAggressive()
  if (kind === 'undergarden:stoneborn') return trader.inUndergarden()
  if (kind === 'eternal_starlight:boarwarf') return !!$VillageBoarwarf && $VillageBoarwarf.getBoarwarfCredit(player) >= -30
  return kind === 'minecraft:villager' || kind === 'minecraft:wandering_trader' ||
    kind === 'ad_astra:lunarian' || kind === 'ad_astra:lunarian_wandering_trader' ||
    kind === 'supplementaries:red_merchant' || kind === 'legendary_monsters:stratling' ||
    kind === 'scguns:the_merchant'
}

function villageInRange(trader, center, visitor) {
  const radius = visitor ? villageVisitRadius : villageRadius
  if (trader.blockPosition().distSqr(center) > radius * radius) return false
  if (visitor) return !(trader instanceof $VillageResident)
  if (!(trader instanceof $VillageResident)) return true
  const meeting = trader.getBrain().getMemory($VillageMemory.MEETING_POINT)
  // A villager that has claimed a different bell belongs to a different market.
  return !meeting.isPresent() || meeting.get().pos().distSqr(center) === 0
}

// Mirror the player's reputation and Hero discounts on a copy. The live offers must never
// retain a viewer-specific adjustment when another player opens the same terminal.
function villagePriced(player, trader, offer, kind) {
  const price = offer.copy()
  if (trader instanceof $VillageResident) {
    const reputation = trader.getPlayerReputation(player)
    if (reputation) price.addToSpecialPriceDiff(-Math.floor(Math.fround(reputation * price.getPriceMultiplier())))
    const hero = player.getEffect($VillageEffects.HERO_OF_THE_VILLAGE)
    if (hero) {
      const rate = 0.3 + 0.0625 * hero.getAmplifier()
      price.addToSpecialPriceDiff(-Math.max(1, Math.floor(rate * price.getBaseCostA().getCount())))
    }
  } else if (kind === 'eternal_starlight:boarwarf') {
    const credit = $VillageBoarwarf.getBoarwarfCredit(player)
    price.setSpecialPriceDiff(-Math.floor((credit > 0 ? Math.floor(credit / 10) : credit) / 2))
  }
  return price
}

function villageQuote(player, trader, index, anchor, visitor) {
  const kind = villageType(trader)
  const live = trader.getOffers().get(index)
  const priced = villagePriced(player, trader, live, kind)
  return {
    id: trader.getUuid(), index: index, anchor: anchor, visitor: visitor, kind: kind,
    profession: villageProfession(trader), name: trader.getName(), offer: live,
    first: priced.getCostA().copy(), second: priced.getCostB().copy(), result: priced.assemble(),
    stock: Math.max(0, live.getMaxUses() - live.getUses())
  }
}

function villageMachineAccess(machine, player) {
  return !machine.getHolder().isRemoved() && machine.getLevel() === player.serverLevel() &&
    player.canInteractWithBlock(machine.getPos(), 4) && villageAccess(player, machine.getPos(), null)
}

global.expeditionTerminalAccess = villageMachineAccess

function villageResolve(machine, player, quote) {
  if (!villageMachineAccess(machine, player)) return null
  const level = machine.getLevel()
  if (!quote.visitor) {
    const mark = machine.getCustomData().getCompound(villageLinkKey)
    if (mark.isEmpty() || String(mark.getString('dimension')) !== String(level.getDimension()) ||
        villagePosition(mark).distSqr(quote.anchor) !== 0 || villageBellError(level, player, quote.anchor)) return null
  }
  const trader = level.getEntityByUUID(quote.id)
  if (!trader || !(trader instanceof $VillageMerchant) || villageType(trader) !== quote.kind ||
      !villageInRange(trader, quote.anchor, quote.visitor) || !villageEligible(player, trader, quote.kind)) return null
  const offers = trader.getOffers()
  if (quote.index >= offers.size()) return null
  const live = offers.get(quote.index)
  if (live !== quote.offer || live.isOutOfStock() || villageProfession(trader) !== quote.profession) return null
  const price = villagePriced(player, trader, live, quote.kind)
  if (!$VillageStack.matches(price.getCostA(), quote.first) || !$VillageStack.matches(price.getCostB(), quote.second) ||
      !$VillageStack.matches(price.getResult(), quote.result) || !price.satisfiedBy(quote.first, quote.second)) return null
  return trader
}

function villageCommit(machine, player, quote) {
  const trader = villageResolve(machine, player, quote)
  if (!trader) return false
  const live = quote.offer
  const before = live.getUses()
  try {
    trader.setTradingPlayer(player)
    trader.notifyTrade(live)
    player['awardStat(net.minecraft.resources.ResourceLocation)']($VillageStats.TRADED_WITH_VILLAGER)
  } catch (error) {
    // A downstream trade listener may throw after the native stock decrement.
    // Keep the shipment if that trade already happened.
    console.error('Village trade event failed for ' + quote.kind + ': ' + error)
  } finally {
    if (trader.getTradingPlayer() === player) trader.setTradingPlayer(null)
  }
  return live.getUses() > before
}

function villageOffers(machine, player) {
  const level = machine.getLevel()
  const traders = []
  const seen = {}
  let count = 0
  const mark = machine.getCustomData().getCompound(villageLinkKey)
  const anchor = mark.isEmpty() ? null : villagePosition(mark)
  function collect(center, visitor) {
    const radius = visitor ? villageVisitRadius : villageRadius
    const box = new $VillageBox(center).inflate(radius)
    const mobs = level.getEntitiesOfClass($VillageMob, box)
    mobs.forEach(trader => {
      if (!(trader instanceof $VillageMerchant) || !villageInRange(trader, center, visitor)) return
      const id = trader.getUuid(), kind = villageType(trader)
      if (seen[id] || !villageEligible(player, trader, kind)) return
      if (villageWizards.indexOf(kind) >= 0 && trader.shouldRestock()) trader.restock()
      const offers = trader.getOffers()
      if (!offers || offers.isEmpty()) return
      seen[id] = true
      traders.push({id: id, order: villageProfession(trader) + kind + id,
        anchor: center, visitor: visitor, size: offers.size()})
      count += offers.size()
    })
  }
  let issue = ''
  if (anchor) {
    issue = String(mark.getString('dimension')) === String(level.getDimension()) ?
      villageBellError(level, player, anchor) : 'dimension'
    if (!issue) collect(anchor, false)
  }
  // Actual visiting traders can arrive and leave even when there is no village link.
  collect(machine.getPos(), true)
  traders.sort((a, b) => a.order < b.order ? -1 : a.order > b.order ? 1 : 0)
  let status
  if (issue) status = Text.translate(villageLanguage + issue)
  else if (anchor && count) status = Text.translate(villageLanguage + 'count', anchor.toShortString(), String(traders.length), String(count))
  else if (anchor) status = Text.translate(villageLanguage + 'empty', anchor.toShortString())
  else if (count) status = Text.translate(villageLanguage + 'local', String(traders.length), String(count))
  else status = Text.translate(villageLanguage + 'hint')
  return {traders: traders, count: count, status: status}
}

// Store only a roster between refreshes. Resolve the few visible offers against
// loaded entities when paging, including any change in the player's discounts.
function villageCards(level, player, traders, offset) {
  const cards = []
  let end = offset + villagePageSize
  for (let i = 0; i < traders.length && end > 0; i++) {
    let row = traders[i]
    if (offset < row.size) {
      let trader = level.getEntityByUUID(row.id)
      if (trader && trader instanceof $VillageMerchant && villageInRange(trader, row.anchor, row.visitor) &&
          villageEligible(player, trader, villageType(trader))) {
        let stop = Math.min(end, row.size, trader.getOffers().size())
        for (let j = Math.max(0, offset); j < stop; j++) {
          cards.push(villageQuote(player, trader, j, row.anchor, row.visitor))
        }
      }
    }
    offset -= row.size
    end -= row.size
  }
  return cards
}

global.expeditionBindVillageShop = (event, selectOffer) => {
  if (!event.ui.selectId('trade-village').findFirst().isPresent()) return
  const machine = event.machine, player = event.player
  const get = id => event.ui.selectId(id).findFirst().get()
  let page = 0, pages = 1, visible = [], nextUpdate = 0, active = false, lastScan = -10
  let status = Text.translate(villageLanguage + 'hint')
  let portraits = $VillageText.literal('[]')
  let market = {traders: [], count: 0}
  function showPage(index) {
    pages = Math.max(1, Math.ceil(market.count / villagePageSize))
    page = Math.max(0, Math.min(index, pages - 1))
    visible = villageCards(machine.getLevel(), player, market.traders, page * villagePageSize)
    portraits = $VillageText.literal(JSON.stringify(visible.map(quote => [quote.kind, quote.profession])))
  }
  function refresh() {
    lastScan = machine.getLevel().getTime()
    nextUpdate = lastScan + 100
    if (!villageMachineAccess(machine, player)) {
      market = {traders: [], count: 0}
      status = Text.translate(villageLanguage + 'denied')
    } else {
      market = villageOffers(machine, player)
      status = market.status
    }
    showPage(page)
  }
  function click(id, callback) {
    get(id).addServerEventListener($VillageEvents.CLICK, () => {
      const ui = event.ui.getRootElement().getModularUI()
      if (!ui || player.containerMenu !== ui.getMenu() || !player.containerMenu.stillValid(player)) return
      if (!villageMachineAccess(machine, player)) return
      if (id === 'trade-category-village') active = true
      if (!active) return
      callback()
    })
  }
  event.ui.selectRegex('^trade-category-').forEach(tab => {
    if (String(tab.getId()) !== 'trade-category-village') {
      tab.addServerEventListener($VillageEvents.CLICK, () => { active = false })
    }
  })
  function requestRefresh() {
    if (machine.getLevel().getTime() >= lastScan + 10) refresh()
  }
  click('trade-category-village', requestRefresh)
  click('village-refresh', requestRefresh)
  click('village-previous', () => showPage(page - 1))
  click('village-next', () => showPage(page + 1))
  function change(link) {
    const issue = villageChangeLink(machine, player, link)
    if (issue) {
      status = Text.translate(villageLanguage + issue)
      nextUpdate = machine.getLevel().getTime() + 100
    } else {
      page = 0
      refresh()
    }
  }
  click('village-bind', () => change(true))
  click('village-unbind', () => change(false))
  get('village-status').bind($VillageBinding.componentS2C(() => {
    if (active && !machine.getLevel().isClientSide() && machine.getLevel().getTime() >= nextUpdate) refresh()
    return status
  }).build())
  get('village-page').bind($VillageBinding.componentS2C(() => Text.of((page + 1) + ' / ' + pages)).build())
  get('village-portraits').bind($VillageBinding.componentS2C(() => portraits).build())
  function bindRow(i) {
    const prefix = 'village-' + i + '-'
    get(prefix + 'name').bind($VillageBinding.componentS2C(() => visible[i] ? visible[i].name : Text.of('')).build())
    get(prefix + 'stock').bind($VillageBinding.componentS2C(() => {
      if (!visible[i]) return Text.of('')
      const stock = visible[i].stock
      return stock ? Text.translate(villageLanguage + 'stock', String(stock)) : Text.translate(villageLanguage + 'sold')
    }).build())
    const stacks = ['first', 'second', 'result']
    stacks.forEach(part => {
      get(prefix + part).bind($VillageBinding.itemStackS2C(() => visible[i] ? visible[i][part] : $VillageStack.EMPTY).build())
    })
    click(prefix + 'offer', () => {
      const quote = visible[i]
      if (!quote || !villageResolve(machine, player, quote)) {
        refresh()
        status = Text.translate(villageLanguage + 'changed')
        return
      }
      selectOffer('village_' + quote.id + '_' + quote.index, () => {
        if (!villageResolve(machine, player, quote)) return null
        return {costs: [quote.first, quote.second], result: quote.result, commit: () => {
          const success = villageCommit(machine, player, quote)
          nextUpdate = 0
          return success
        }}
      })
    })
  }
  for (let i = 0; i < villagePageSize; i++) bindRow(i)
}
