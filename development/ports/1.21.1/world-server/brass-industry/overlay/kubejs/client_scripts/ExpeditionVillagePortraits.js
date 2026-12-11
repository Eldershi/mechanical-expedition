// Compose the native face, nose and profession overlays in LDLib so scrolling and
// clipboard clipping are handled by the same widget tree as each offer.
const $VillageUI = Java.loadClass('com.lowdragmc.lowdraglib2.gui.ui.ModularUI')
const $VillageSprite = Java.loadClass('com.lowdragmc.lowdraglib2.gui.texture.SpriteTexture')
const $VillageResource = Java.loadClass('net.minecraft.resources.ResourceLocation')
const $VillageGame = Java.loadClass('net.minecraft.client.Minecraft')

function villageSkin(path, x, y, width, height) {
  let location = $VillageResource.parse(path)
  if (!$VillageGame.getInstance().getResourceManager().getResource(location).isPresent()) return null
  return $VillageSprite.of(location).setSprite(x, y, width, height)
}

function villagePortrait(kind, profession) {
  let job = profession.split(':')
  let face = null, hat = null, nose = null
  let merchants = {
    'minecraft:villager': 'minecraft:textures/entity/villager/villager.png',
    'minecraft:wandering_trader': 'minecraft:textures/entity/wandering_trader.png',
    'supplementaries:red_merchant': 'supplementaries:textures/entity/misc/red_merchant.png'
  }
  let skin = merchants[kind]
  if (skin) {
    face = villageSkin(skin, 8, 8, 8, 10)
    nose = villageSkin(skin, 26, 2, 2, 4)
    if (profession) {
      let overlay = job[0] + ':textures/entity/villager/profession/' + job[1] + '.png'
      let base = villageSkin(overlay, 8, 8, 8, 10)
      hat = villageSkin(overlay, 40, 8, 8, 10)
      if (base && hat) {
        let group = new $VillageLayers()
        hat = group.setTextures(base, hat)
      }
    }
  } else if (kind === 'ad_astra:lunarian' || kind === 'ad_astra:lunarian_wandering_trader') {
    let folder = 'ad_astra:textures/entity/mob/lunarian/'
    let file = profession ? job[1] + '_lunarian' : 'lunarian_wandering_trader'
    face = villageSkin(folder + file + '.png', 8, 27, 8, 9) || villageSkin(folder + 'lunarian.png', 8, 27, 8, 9)
  } else if (kind.indexOf('irons_spellbooks:') === 0) {
    let name = kind.split(':')[1]
    let path = 'irons_spellbooks:textures/entity/' + (name === 'priest' ? 'priest/' : '') + name + '.png'
    face = villageSkin(path, 8, 8, 8, 8)
    hat = villageSkin(path, 40, 8, 8, 8)
  } else if (kind === 'scguns:the_merchant') {
    face = villageSkin('scguns:textures/entity/the_merchant.png', 86, 92, 8, 8)
    hat = villageSkin('scguns:textures/entity/the_merchant.png', 48, 94, 10, 10)
  } else if (kind === 'eternal_starlight:boarwarf') {
    face = villageSkin('eternal_starlight:textures/entity/boarwarf/boarwarf.png', 8, 8, 8, 8)
  } else if (kind === 'undergarden:stoneborn') {
    face = villageSkin('undergarden:textures/entity/stoneborn.png', 8, 8, 8, 10)
  } else if (kind === 'legendary_monsters:stratling') {
    face = villageSkin('legendary_monsters:textures/entity/stratling.png', 8, 8, 8, 8)
  }
  return {face: face, hat: hat, nose: nose}
}

const $VillageLayers = Java.loadClass('com.lowdragmc.lowdraglib2.gui.texture.GuiTextureGroup')
const villagePatrons = JSON.parse(JsonIO.readString('kubejs/data/expedition_industry/trade/catalog.json'))
  .filter(row => row.selector === 'contract')
let villageLastScreen = null
let villageDesk = null
let villageLastPortraits = null

function villageSetPortrait(i, entry, skins) {
  let prefix = 'village-' + i + '-'
  let card = villageDesk.getElementById(prefix + 'offer')
  if (entry) card.removeClass('trade-hidden')
  else card.addClass('trade-hidden')
  if (!entry) return
  let cache = entry.join('/')
  if (!skins[cache]) skins[cache] = villagePortrait(entry[0], entry[1])
  let layers = skins[cache]
  let parts = ['face', 'hat', 'nose']
  parts.forEach(part => {
    let node = villageDesk.getElementById(prefix + part)
    node.setVisible(!!layers[part])
    if (layers[part]) node.getStyle().backgroundTexture(layers[part])
  })
}

ClientEvents.tick(() => {
  if (Client.screen !== villageLastScreen) {
    villageLastScreen = Client.screen
    villageDesk = villageLastScreen && $VillageUI.of(villageLastScreen)
    if (villageDesk && !villageDesk.getElementById('village-portraits')) villageDesk = null
    villageLastPortraits = null
    if (villageDesk) villagePatrons.forEach(row => {
      let skin = villagePortrait('minecraft:villager', 'minecraft:' + row.profession)
      ;['face', 'hat', 'nose'].forEach(key => {
        if (skin[key]) villageDesk.getElementById('trade-' + key + '-' + row.key).getStyle().backgroundTexture(skin[key])
      })
    })
  }
  if (!villageDesk) return
  let data = String(villageDesk.getElementById('village-portraits').getValue().getString())
  if (data === villageLastPortraits) return
  let portraits = data.indexOf('[') === 0 ? JSON.parse(data) : []
  villageLastPortraits = data
  let skins = {}
  for (let i = 0; i < 8; i++) villageSetPortrait(i, portraits[i], skins)
})
