const $TradeIngredient = Java.loadClass('net.neoforged.neoforge.common.crafting.DataComponentIngredient')
const $OrderComponents = Java.loadClass('net.minecraft.core.component.DataComponents')

MBDMachineEvents.onTick('expedition_industry:trading_station', callback => {
  global.expeditionTradeTick(callback.getEvent().getMachine())
})

ServerEvents.recipes(event => {
  const credit = 'expedition_industry:trade_credit'
  global.expeditionTradeCatalog.forEach(row => {
    // A bare recipe cannot enforce milestones, offer limits or operator income.
    if (row.localPlan || row.gate || row.selector === 'contract' || row.selector === 'sell') return
    const id = 'expedition_industry:trading_station/buy_' + row.key
    const recipe = event.recipes.expedition_industry.trading_station().duration(100).inputFE(2400).id(id)
    let goods = Item.of(String(row.item), Number(row.amount))
    if (row.schematic) {
      goods = $TradeIngredient.of(false, global.expeditionSchematicGoods(row))
    } else if (row.contents) {
      const box = Item.of(String(row.item), 1, {'minecraft:container': row.contents})
      goods = $TradeIngredient.of(false, box)
    }
    const price = Item.of(String(row.currency || credit), Number(row.price))
    let selector = row.selector
    if (selector === 'order') {
      const order = global.expeditionTradeOrder(row)
      order.remove($OrderComponents.ITEM_NAME)
      selector = $TradeIngredient.of(false, order)
    }
    recipe.inputItems(price, selector).outputItems(goods)
  })
})
