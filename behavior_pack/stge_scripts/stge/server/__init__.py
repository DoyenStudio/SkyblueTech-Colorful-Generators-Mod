# coding=utf-8
_initialized = False


def initialize():
    global _initialized
    if _initialized:
        return
    from stge_scripts.stge.common.bridge import require_module
    require_module("common.export.addon_registry").RegisterAddonNamespace("stge", "蔚蓝科技：彩虹能量")
    from stge_scripts.stge.common.crafting import register_crafting
    register_crafting()
    from stge_scripts.stge.common import fuel_recipes
    from stge_scripts.stge.server import generator, rainbow, effects, creative_chest
    generator.initialize()
    rainbow.initialize()
    creative_chest.initialize()
    effects.initialize()
    _initialized = True
