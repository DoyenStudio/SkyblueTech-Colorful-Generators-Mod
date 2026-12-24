# coding=utf-8
"""Register all 19 outputs on the host's manual/electric iron workstation.

The workstation has one output and consumes input stacks directly. In particular
the lava bucket used to *craft* a lava generator is consumed with its bucket;
fuel operation returns bottles/buckets separately through FuelBatch.outputs.
"""
from stge_scripts.stge.common.bridge import require_module


def register_crafting():
    recipes_api = require_module("common.export.recipes")
    manual = require_module("common.machinery_def.machinery_workstation").recipes
    electric = require_module("common.machinery_def.electric_machinery_workstation").recipes
    ids = require_module("common.define.id_enum")
    Input = recipes_api.Input
    Recipe = recipes_api.MachineryWorkstationRecipe

    def item(identifier):
        return Input(identifier)

    def tag(identifier):
        return Input("stge:" + identifier, is_tag=True)

    def base_recipe(outside, centre, bottom):
        # iii / iCi / rpr: five independently matched outer ingredients.
        result = dict((slot, outside()) for slot in (0, 1, 2, 3, 5))
        result[4] = centre()
        result[6] = item("minecraft:redstone")
        result[7] = bottom()
        result[8] = item("minecraft:redstone")
        return result

    furnace = lambda: item("stge:generator_furnace")
    definitions = [
        ("generator_survival", base_recipe(
            lambda: item("minecraft:cobblestone"),
            lambda: item("minecraft:iron_ingot"),
            lambda: item("minecraft:furnace"))),
        ("generator_furnace", base_recipe(
            lambda: item("minecraft:iron_ingot"),
            lambda: item(ids.MACHINERY_FRAME),
            lambda: item("minecraft:furnace"))),
    ]
    upgrades = (
        ("generator_culinary", lambda: tag("crafting_crops"),
         lambda: tag("crafting_cooked_meat"), furnace),
        ("generator_potion", lambda: item("minecraft:blaze_rod"),
         lambda: item("minecraft:brewing_stand"), furnace),
        ("generator_tnt", lambda: item("minecraft:gunpowder"),
         lambda: item("minecraft:tnt"), furnace),
        ("generator_lava", lambda: item("minecraft:gold_ingot"),
         lambda: item("minecraft:lava_bucket"), furnace),
        ("generator_pink", lambda: item("minecraft:pink_dye"),
         lambda: item("minecraft:pink_wool"), furnace),
        ("generator_netherstar", lambda: item("minecraft:wither_skeleton_skull"),
         lambda: item("minecraft:nether_star"), furnace),
        ("generator_ender", lambda: item("minecraft:ender_pearl"),
         lambda: item("minecraft:obsidian"), furnace),
        ("generator_redstone", lambda: item("minecraft:redstone"),
         lambda: item("minecraft:redstone_block"),
         lambda: item("stge:generator_lava")),
        ("generator_overclock", lambda: item("minecraft:lapis_lazuli"),
         lambda: item("minecraft:gold_block"), furnace),
        ("generator_dragonsbreath", lambda: item("minecraft:purpur_block"),
         lambda: item("minecraft:end_rod"), furnace),
        ("generator_ice", lambda: item("minecraft:snowball"),
         lambda: item("minecraft:ice"), furnace),
        ("generator_death", lambda: tag("crafting_death_remains"),
         lambda: item("minecraft:spider_eye"), furnace),
        ("generator_enchant", lambda: item("minecraft:bookshelf"),
         lambda: item("minecraft:enchanting_table"), furnace),
        ("generator_slime", lambda: item("minecraft:slime_ball"),
         lambda: item("minecraft:slime"), furnace),
    )
    for key, outside, centre, bottom in upgrades:
        definitions.append((key, base_recipe(outside, centre, bottom)))

    top = (
        "generator_culinary", "generator_death", "generator_dragonsbreath",
        "generator_enchant", None, "generator_ender",
        "generator_furnace", "generator_ice", "generator_lava",
    )
    bottom = (
        "generator_netherstar", "generator_overclock", "generator_pink",
        "generator_potion", None, "generator_redstone",
        "generator_slime", "generator_survival", "generator_tnt",
    )
    for key, grid, core in (
        ("rainbow_generator_top", top, ids.REDSTONEFLUX_CORE),
        ("rainbow_generator_bottom", bottom, ids.SKYBLUE_CORE),
    ):
        inputs = dict((slot, item("stge:" + value))
                      for slot, value in enumerate(grid) if value is not None)
        inputs[4] = item(core)
        definitions.append((key, inputs))
    # The Java recipe is shapeless. The host workstation requires a fixed grid:
    # put the upper half in slot 3 and the lower half in slot 5.
    definitions.append(("rainbow_generator", {
        3: item("stge:rainbow_generator_top"),
        5: item("stge:rainbow_generator_bottom"),
    }))

    # A collection may have copied manual recipes before this add-on loaded.
    # Check each live collection independently and keep repeated startup safe.
    for collection in (manual, electric):
        existing = set(recipe.output_item_id for recipe in collection)
        for key, inputs in definitions:
            output = "stge:" + key
            if output in existing:
                continue
            collection.add_recipe(Recipe(
                inputs.copy(), output, Recipe.LEVEL_IRON, Recipe.LEVEL_IRON, 8))
            existing.add(output)