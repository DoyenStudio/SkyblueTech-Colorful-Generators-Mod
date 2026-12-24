# coding=utf-8
"""EU2's sixteen fuel rules, evaluated with host Item objects.

Sources: EU2 machine/MachineInit, EnergyBaseRecipe, FoodEnergyRecipe,
BrewingEnergyRecipe, DischantEnergyRecipe and PinkRecipe; Java 1.12 Item,
ItemFishFood, TileEntityFurnace, PotionHelper and enchantment definitions.
Reference Java constants: WangTingZheng/mcp940/src/minecraft/net/minecraft.
Bedrock potion aux values:
https://learn.microsoft.com/minecraft/creator/documents/create-custom-potions

No host modules are imported before the host-ready bridge callback. Durations
are Java game ticks (20/s), including the original rounded zero-tick recipes.
"""
import math
import struct

from stge_scripts.stge.common.bridge import require_module

INT_MAX = 2147483647
try:
    INTEGER_TYPES = (int, long)
except NameError:
    INTEGER_TYPES = (int,)


class FuelBatch(object):
    def __init__(self, recipe_id, total_rf, total_ticks, consume_items,
                 consume_fluid=0, outputs=None):
        self.recipe_id = recipe_id
        self.total_rf = int(total_rf)
        self.total_ticks = int(total_ticks)
        self.consume_items = dict(consume_items)
        self.consume_fluid = int(consume_fluid)
        self.outputs = list(outputs or ())


def _item_type():
    return require_module("tooldelta.define").Item


def _aux(item):
    return item.newAuxValue


def _has(item, count=1):
    return item is not None and item.count >= count


def _float32(value):
    return struct.unpack("f", struct.pack("f", value))[0]


def _java_ticks(energy, rate):
    # EnergyBaseRecipe: Math.round((float) energy / (float) rate).
    value = _float32(_float32(energy) / _float32(rate))
    return int(math.floor(value + 0.5))


def nerf_levels(energy, max_level):
    """The source's diminishing returns, including ceil after all segments."""
    if energy < max_level:
        return int(math.ceil(energy))
    divisor = 1.0
    total = 0.0
    while energy > max_level:
        total += max_level / divisor
        energy -= max_level
        divisor += 1.0
    total += energy / divisor
    return int(math.ceil(total))


def _batch(key, suffix, energy, rate, consume, fluid=0, outputs=None, ticks=None):
    if energy <= 0 or energy > INT_MAX:
        return None
    if ticks is None:
        ticks = _java_ticks(energy, rate)
    return FuelBatch("stge:" + key + "/" + suffix, energy, ticks, consume,
                     fluid, outputs)


# Java 1.12 burn times, not the host's differently balanced Bedrock fuel table.
_BURN_TICKS = {
    "minecraft:coal": 1600, "minecraft:charcoal": 1600,
    "minecraft:coal_block": 16000, "minecraft:blaze_rod": 2400,
    "minecraft:stick": 100, "minecraft:bowl": 100,
    "minecraft:bow": 300, "minecraft:fishing_rod": 300,
    "minecraft:sign": 200, "minecraft:wooden_door": 200,
    "minecraft:wooden_pickaxe": 200, "minecraft:wooden_axe": 200,
    "minecraft:wooden_shovel": 200, "minecraft:wooden_hoe": 200,
    "minecraft:wooden_sword": 200,
    "minecraft:wooden_slab": 150, "minecraft:wool": 100,
    "minecraft:carpet": 67, "minecraft:wooden_button": 100,
    "minecraft:ladder": 300, "minecraft:planks": 300,
    "minecraft:log": 300, "minecraft:log2": 300,
    "minecraft:sapling": 100, "minecraft:boat": 400,
    "minecraft:bookshelf": 300, "minecraft:chest": 300,
    "minecraft:trapped_chest": 300, "minecraft:crafting_table": 300,
    "minecraft:jukebox": 300, "minecraft:noteblock": 300,
    "minecraft:daylight_detector": 300,
    "minecraft:daylight_detector_inverted": 300,
    "minecraft:trapdoor": 300, "minecraft:wooden_pressure_plate": 300,
    "minecraft:fence": 300, "minecraft:fence_gate": 300,
    "minecraft:standing_banner": 300, "minecraft:banner": 300,
}
_WOODS = ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak")
for _wood in _WOODS:
    for _part in ("planks", "log", "wood", "stairs", "fence", "fence_gate"):
        _BURN_TICKS["minecraft:" + _wood + "_" + _part] = 300
    _BURN_TICKS["minecraft:" + _wood + "_slab"] = 150
    _BURN_TICKS["minecraft:" + _wood + "_sapling"] = 100
    _BURN_TICKS["minecraft:" + _wood + "_door"] = 200
    _BURN_TICKS["minecraft:" + _wood + "_boat"] = 400
# Old oak names still used by the target client's vanilla definitions.
_BURN_TICKS.update({
    "minecraft:oak_stairs": 300, "minecraft:oak_sign": 200,
})
_COLORS = ("white", "orange", "magenta", "light_blue", "yellow", "lime",
           "pink", "gray", "light_gray", "cyan", "purple", "blue", "brown",
           "green", "red", "black")
for _color in _COLORS:
    _BURN_TICKS["minecraft:" + _color + "_wool"] = 100
    _BURN_TICKS["minecraft:" + _color + "_carpet"] = 67
    _BURN_TICKS["minecraft:" + _color + "_banner"] = 300
del _wood, _part, _color


def is_lava_bucket(item):
    return _has(item) and (
        item.id == "minecraft:lava_bucket"
        or (item.id == "minecraft:bucket" and _aux(item) == 10))


def _is_milk_bucket(item):
    return _has(item) and item.id == "minecraft:milk_bucket"


def _burn_ticks(item):
    if not _has(item) or is_lava_bucket(item):
        return 0
    ticks = _BURN_TICKS.get(item.id)
    if ticks is not None:
        return ticks
    if not item.id.startswith("minecraft:"):
        # Custom mod fuels have no Java vanilla entry. The host's existing
        # custom-fuel declaration is authoritative for its own materials.
        declared = require_module(
            "common.machinery_def.thermal_generator").FUEL_TICK_MAP.get(item.id)
        if declared is not None:
            return int(declared)
        duration = item.GetBasicInfo().fuelDuration
        if duration > 0:
            return int(duration * 20)
    return 0


# H, S from Java Item.registerItems / ItemFishFood. Harmful potionId foods
# (raw chicken, rotten flesh, spider eyes, poisonous potatoes) are excluded.
# Pufferfish's effects are overridden onFoodEaten, not potionId: EU2 accepts it.
_FOOD = {
    "minecraft:apple": (4, 0.3),
    "minecraft:mushroom_stew": (6, 0.6),
    "minecraft:bread": (5, 0.6),
    "minecraft:porkchop": (3, 0.3),
    "minecraft:cooked_porkchop": (8, 0.8),
    "minecraft:fish": (2, 0.1), "minecraft:cod": (2, 0.1),
    "minecraft:salmon": (2, 0.1),
    "minecraft:clownfish": (1, 0.1), "minecraft:tropical_fish": (1, 0.1),
    "minecraft:pufferfish": (1, 0.1),
    "minecraft:cooked_fish": (5, 0.6), "minecraft:cooked_cod": (5, 0.6),
    "minecraft:cooked_salmon": (6, 0.8),
    "minecraft:cookie": (2, 0.1),
    "minecraft:melon": (2, 0.3), "minecraft:melon_slice": (2, 0.3),
    "minecraft:beef": (3, 0.3), "minecraft:cooked_beef": (8, 0.8),
    "minecraft:cooked_chicken": (6, 0.6),
    "minecraft:carrot": (3, 0.6), "minecraft:potato": (1, 0.3),
    "minecraft:baked_potato": (5, 0.6),
    "minecraft:golden_carrot": (6, 1.2),
    "minecraft:pumpkin_pie": (8, 0.3),
    "minecraft:rabbit": (3, 0.3), "minecraft:cooked_rabbit": (5, 0.6),
    "minecraft:rabbit_stew": (10, 0.6),
    "minecraft:mutton": (2, 0.3), "minecraft:cooked_mutton": (6, 0.8),
    "minecraft:chorus_fruit": (4, 0.3),
    "minecraft:beetroot": (1, 0.6), "minecraft:beetroot_soup": (6, 0.6),
    # ItemAppleGold has no potionId; EU2 explicitly adds 3 / 12 hunger.
    "minecraft:golden_apple": (7, 1.2),
    "minecraft:enchanted_golden_apple": (16, 1.2),
}


def _food_values(item):
    values = _FOOD.get(item.id)
    if values is None:
        return None
    hunger, saturation = values
    # Java evaluates the two multiplications as float before passing a double.
    raw_energy = _float32(_float32(hunger * _float32(saturation)) * 8000)
    return (nerf_levels(raw_energy, 64000),
            max(nerf_levels(hunger * 8, 64), 1))


# Java PotionHelper.init edges in original registration order. EU2 expands this
# directed graph in-place and assigns each output only on its FIRST discovery;
# do not replace this with an arbitrary "effect level" or an unordered BFS.
_POTION_EDGES = (
    ("water", "mundane"), ("water", "mundane"),
    ("water", "mundane"), ("water", "mundane"),
    ("water", "mundane"), ("water", "mundane"),
    ("water", "mundane"), ("water", "thick"),
    ("water", "mundane"), ("water", "awkward"),
    ("awkward", "night_vision"), ("night_vision", "long_night_vision"),
    ("night_vision", "invisibility"), ("long_night_vision", "long_invisibility"),
    ("invisibility", "long_invisibility"),
    ("awkward", "fire_resistance"), ("fire_resistance", "long_fire_resistance"),
    ("awkward", "leaping"), ("leaping", "long_leaping"),
    ("leaping", "strong_leaping"), ("leaping", "slowness"),
    ("long_leaping", "long_slowness"), ("slowness", "long_slowness"),
    ("swiftness", "slowness"), ("long_swiftness", "long_slowness"),
    ("awkward", "swiftness"), ("swiftness", "long_swiftness"),
    ("swiftness", "strong_swiftness"),
    ("awkward", "water_breathing"), ("water_breathing", "long_water_breathing"),
    ("awkward", "healing"), ("healing", "strong_healing"),
    ("healing", "harming"), ("strong_healing", "strong_harming"),
    ("harming", "strong_harming"), ("poison", "harming"),
    ("long_poison", "harming"), ("strong_poison", "strong_harming"),
    ("awkward", "poison"), ("poison", "long_poison"),
    ("poison", "strong_poison"), ("awkward", "regeneration"),
    ("regeneration", "long_regeneration"), ("regeneration", "strong_regeneration"),
    ("awkward", "strength"), ("strength", "long_strength"),
    ("strength", "strong_strength"), ("water", "weakness"),
    ("weakness", "long_weakness"),
)
_POTION_DEPTH = {"water": 0}
_changed = True
while _changed:
    _changed = False
    for _left, _right in _POTION_EDGES:
        if _left in _POTION_DEPTH and _right not in _POTION_DEPTH:
            _POTION_DEPTH[_right] = _POTION_DEPTH[_left] + 1
            _changed = True
del _changed, _left, _right

_POTION_AUX = {
    0: "water", 1: "mundane", 3: "thick", 4: "awkward",
    5: "night_vision", 6: "long_night_vision",
    7: "invisibility", 8: "long_invisibility",
    9: "leaping", 10: "long_leaping", 11: "strong_leaping",
    12: "fire_resistance", 13: "long_fire_resistance",
    14: "swiftness", 15: "long_swiftness", 16: "strong_swiftness",
    17: "slowness", 18: "long_slowness",
    19: "water_breathing", 20: "long_water_breathing",
    21: "healing", 22: "strong_healing",
    23: "harming", 24: "strong_harming",
    25: "poison", 26: "long_poison", 27: "strong_poison",
    28: "regeneration", 29: "long_regeneration", 30: "strong_regeneration",
    31: "strength", 32: "long_strength", 33: "strong_strength",
    34: "weakness", 35: "long_weakness",
}
# Bedrock-only long_mundane (aux 2), Decay and post-1.12 potions have no
# corresponding Java recipe. They are not assigned invented energy values.
_POTION_CONTAINER_STEPS = {
    "minecraft:potion": 0,
    "minecraft:splash_potion": 1,
    "minecraft:lingering_potion": 2,
}


def _potion_depth(item):
    container = _POTION_CONTAINER_STEPS.get(item.id)
    kind = _POTION_AUX.get(_aux(item))
    if container is None or kind is None:
        return None
    return _POTION_DEPTH[kind] + container


# Bedrock EnchantType -> Java 1.12 (max level, rarity weight, min-cost base,
# min-cost increment). A(r) = base + (r - 1) * increment.
_ENCHANT = {
    0: (4, 10, 1, 11),   # protection
    1: (4, 5, 10, 8),    # fire protection
    2: (4, 5, 5, 6),     # feather falling
    3: (4, 2, 5, 8),     # blast protection
    4: (4, 5, 3, 6),     # projectile protection
    5: (3, 1, 10, 20),   # thorns
    6: (3, 2, 10, 10),   # respiration
    7: (3, 2, 10, 10),   # depth strider
    8: (1, 2, 1, 0),     # aqua affinity
    9: (5, 10, 1, 11),   # sharpness
    10: (5, 5, 5, 8),    # smite
    11: (5, 5, 5, 8),    # bane of arthropods
    12: (2, 5, 5, 20),   # knockback
    13: (2, 2, 10, 20),  # fire aspect
    14: (3, 2, 15, 9),   # looting
    15: (5, 10, 1, 10),  # efficiency
    16: (1, 1, 15, 0),   # silk touch
    17: (3, 5, 5, 8),    # unbreaking
    18: (3, 2, 15, 9),   # fortune
    19: (5, 10, 1, 10),  # power
    20: (2, 2, 12, 20),  # punch
    21: (1, 2, 20, 0),   # flame
    22: (1, 1, 20, 0),   # infinity
    23: (3, 2, 15, 9),   # luck of the sea
    24: (3, 2, 15, 9),   # lure
    25: (2, 2, 10, 10),  # frost walker
    26: (1, 2, 25, 25),  # mending: 25 * r
    27: (1, 1, 25, 0),   # binding curse
    28: (1, 1, 25, 0),   # vanishing curse
}


def _enchant_energy(item):
    # Only real engine enchantData is read; custom mod enchantments and
    # post-Java-1.12 enchantments have no source rarity/min-enchantability data.
    raw = item.enchantData
    if not raw:
        return 0
    levels = {}
    for entry in raw:
        if not isinstance(entry, (tuple, list)) or len(entry) != 2:
            continue
        enchantment, level = entry
        if enchantment in _ENCHANT and isinstance(level, INTEGER_TYPES):
            if not isinstance(level, bool) and 1 <= level <= 32767:
                levels[enchantment] = int(level)
    amount = 0.0
    for enchantment, raw_level in sorted(levels.items()):
        maximum, weight, base, increment = _ENCHANT[enchantment]
        level = 1 + raw_level
        value = (math.sqrt(min(level, maximum) / float(maximum))
                 * maximum * level * maximum)
        minimum_cost = base + (raw_level - 1) * increment
        amount += value / math.sqrt(weight) * max(1, minimum_cost)
    result = int(math.ceil(amount)) * 400
    return int(result) if 0 < result <= INT_MAX else 0


_PINK_IDS = set("minecraft:" + name for name in (
    "pink_wool", "pink_carpet", "pink_stained_glass",
    "pink_stained_glass_pane", "pink_terracotta", "pink_concrete",
    "pink_concrete_powder", "pink_dye", "pink_tulip",
))
_PINK_LEGACY = {
    "minecraft:wool": 6, "minecraft:carpet": 6,
    "minecraft:stained_glass": 6, "minecraft:stained_glass_pane": 6,
    "minecraft:stained_hardened_clay": 6,
    "minecraft:concrete": 6, "minecraft:concrete_powder": 6,
    "minecraft:dye": 9, "minecraft:red_flower": 7,
}


def _is_pink(item):
    return item.id in _PINK_IDS or _PINK_LEGACY.get(item.id) == _aux(item)


_ICE_ENERGY = {
    "minecraft:ice": 1600, "minecraft:packed_ice": 1600,
    "minecraft:snowball": 200, "minecraft:snow": 800,
    "minecraft:snow_layer": 100,
}
_DEATH_ENERGY = {
    "minecraft:bone": 16000, "minecraft:bone_block": 48000,
    "minecraft:rotten_flesh": 8000, "minecraft:wither_skeleton_skull": 60000,
}


def _death_energy(item):
    if item.id == "minecraft:skull" and _aux(item) == 1:
        return 60000
    return _DEATH_ENERGY.get(item.id, 0)


def is_valid_fuel(key, slot, item):
    """Validate a slot's ingredient type; partial stacks may be inserted."""
    if not _has(item):
        return False
    if key == "generator_slime":
        return ((slot == 0 and item.id == "minecraft:slime_ball")
                or (slot == 1 and _is_milk_bucket(item)))
    if slot != 0:
        return False
    if key in ("generator_survival", "generator_furnace", "generator_overclock"):
        return _burn_ticks(item) > 0
    if key == "generator_culinary":
        return _food_values(item) is not None
    if key == "generator_potion":
        return _potion_depth(item) is not None
    if key == "generator_tnt":
        return item.id in ("minecraft:tnt", "minecraft:gunpowder")
    if key == "generator_lava":
        return is_lava_bucket(item)
    if key == "generator_pink":
        return _is_pink(item)
    if key == "generator_netherstar":
        return item.id == "minecraft:nether_star"
    if key == "generator_ender":
        return item.id in ("minecraft:ender_pearl", "minecraft:ender_eye")
    if key == "generator_redstone":
        return item.id == "minecraft:redstone"
    if key == "generator_dragonsbreath":
        return item.id == "minecraft:dragon_breath"
    if key == "generator_ice":
        return item.id in _ICE_ENERGY
    if key == "generator_death":
        return _death_energy(item) > 0
    if key == "generator_enchant":
        return _enchant_energy(item) > 0
    return False


def get_batch(key, items, fluid_amount):
    """Return the exact next fuel batch without mutating inventory or fluid."""
    if key == "generator_lava":
        if fluid_amount >= 50:
            return _batch(key, "lava", 5000, 40, {}, 50, ticks=125)
        return None
    first = items.get(0)
    if not _has(first) or not is_valid_fuel(key, 0, first):
        return None
    suffix = first.id.split(":")[-1] + "_" + str(_aux(first))
    if key in ("generator_survival", "generator_furnace", "generator_overclock"):
        burn_ticks = _burn_ticks(first)
        multiplier, rate = {
            "generator_survival": (50, 5),
            "generator_furnace": (10, 40),
            "generator_overclock": (1, 4000),
        }[key]
        return _batch(key, suffix, burn_ticks * multiplier, rate, {0: 1})
    if key == "generator_culinary":
        energy, rate = _food_values(first)
        # Vanilla soups do NOT declare Forge containerItem; no bowl output.
        return _batch(key, suffix, energy, rate, {0: 1})
    if key == "generator_potion":
        depth = _potion_depth(first)
        return _batch(key, suffix, 100 * (4 ** min(6, depth)),
                      10 * (2 ** depth), {0: 1},
                      outputs=[_item_type()("minecraft:glass_bottle")])
    if key == "generator_tnt":
        energy = 512000 if first.id == "minecraft:tnt" else 64000
        return _batch(key, suffix, energy, 160, {0: 1})
    if key == "generator_pink":
        return _batch(key, suffix, 400, 40, {0: 1})
    if key == "generator_netherstar":
        return _batch(key, suffix, 9600000, 4000, {0: 1})
    if key == "generator_ender":
        eye = first.id == "minecraft:ender_eye"
        return _batch(key, suffix, 256000 if eye else 64000,
                      80 if eye else 40, {0: 1})
    if key == "generator_redstone":
        if fluid_amount >= 50:
            return _batch(key, "redstone_lava", 20000, 160, {0: 1}, 50,
                          ticks=125)
        return None
    if key == "generator_dragonsbreath":
        return _batch(key, suffix, 480000, 40, {0: 1},
                      outputs=[_item_type()("minecraft:glass_bottle")])
    if key == "generator_ice":
        return _batch(key, suffix, _ICE_ENERGY[first.id], 40, {0: 1})
    if key == "generator_death":
        energy = _death_energy(first)
        return _batch(key, suffix, energy, energy // 400, {0: 1}, ticks=400)
    if key == "generator_enchant":
        enchantments = "_".join("%s-%s" % (kind, level)
                               for kind, level in sorted(first.enchantData or ()))
        return _batch(key, "enchanted_" + enchantments,
                      _enchant_energy(first), 40, {0: 1})
    if key == "generator_slime":
        if _has(first, 4) and _is_milk_bucket(items.get(1)):
            return _batch(key, "slime_milk", 192000, 400, {0: 4, 1: 1},
                          outputs=[_item_type()("minecraft:bucket")], ticks=480)
    return None


def _example_inputs(key):
    Item = _item_type()
    if key in ("generator_survival", "generator_furnace", "generator_overclock"):
        identifiers = sorted(_BURN_TICKS)
        identifiers += sorted(identifier for identifier in require_module(
            "common.machinery_def.thermal_generator").FUEL_TICK_MAP
                              if not identifier.startswith("minecraft:"))
        return [({0: Item(identifier)}, 0) for identifier in identifiers]
    if key == "generator_culinary":
        return [({0: Item(identifier)}, 0) for identifier in sorted(_FOOD)]
    if key == "generator_potion":
        return [({0: Item(identifier, aux)}, 0)
                for identifier in sorted(_POTION_CONTAINER_STEPS)
                for aux in sorted(_POTION_AUX)]
    if key == "generator_enchant":
        return [({0: Item("minecraft:enchanted_book",
                         enchantData=[(enchantment, level)])}, 0)
                for enchantment, spec in sorted(_ENCHANT.items())
                for level in range(1, spec[0] + 1)]
    if key == "generator_slime":
        return [({0: Item("minecraft:slime_ball", count=4),
                  1: Item("minecraft:milk_bucket")}, 0)]
    if key == "generator_lava":
        return [({}, 50)]
    if key == "generator_redstone":
        return [({0: Item("minecraft:redstone")}, 50)]
    identifiers = {
        "generator_tnt": ("minecraft:tnt", "minecraft:gunpowder"),
        "generator_pink": sorted(_PINK_IDS),
        "generator_netherstar": ("minecraft:nether_star",),
        "generator_ender": ("minecraft:ender_pearl", "minecraft:ender_eye"),
        "generator_dragonsbreath": ("minecraft:dragon_breath",),
        "generator_ice": sorted(_ICE_ENERGY),
        "generator_death": sorted(_DEATH_ENERGY),
    }.get(key, ())
    return [({0: Item(identifier)}, 0) for identifier in identifiers]


def fuel_examples(key):
    """For real JEI registration; every displayed value comes from get_batch.

    Each row: recipe_id, inputs {slot: Item}, fluid_amount, total_rf,
    total_ticks and outputs [Item]. Unknown IDs in the running target engine
    are omitted instead of rendering broken/foreign-edition item icons.
    """
    internal = require_module("tooldelta.internal")
    runtime = require_module("tooldelta.srv" if internal.InServerEnv()
                             else "tooldelta.cli")
    comp = runtime.CF.CreateItem(runtime.LEVEL_ID)
    rows = []
    for items, fluid in _example_inputs(key):
        if any(comp.GetItemBasicInfo(item.id, item.newAuxValue) is None
               for item in items.values()):
            continue
        batch = get_batch(key, items, fluid)
        if batch is not None:
            rows.append({
                "recipe_id": batch.recipe_id, "inputs": items,
                "fluid_amount": fluid, "total_rf": batch.total_rf,
                "total_ticks": batch.total_ticks, "outputs": batch.outputs,
            })
    return rows