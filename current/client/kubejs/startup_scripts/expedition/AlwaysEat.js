// priority: -200
// Apply after the pack's other food changes and retain the original food values.
const ExpeditionFoodComponent = Java.loadClass('net.minecraft.core.component.DataComponents').FOOD
const ExpeditionFoodProperties = Java.loadClass('net.minecraft.world.food.FoodProperties')

ItemEvents.modification(event => {
  let changed = 0
  event.modify('*', modify => {
    const food = modify.item().components().get(ExpeditionFoodComponent)
    if (food !== null && !food.canAlwaysEat()) {
      modify.setFood(new ExpeditionFoodProperties(
        food.nutrition(), food.saturation(), true, food.eatSeconds(),
        food.usingConvertsTo(), food.effects()
      ))
      changed++
    }
  })
  console.info('[Expedition Always Eat] Enabled full-hunger eating for ' + changed + ' foods')
})
