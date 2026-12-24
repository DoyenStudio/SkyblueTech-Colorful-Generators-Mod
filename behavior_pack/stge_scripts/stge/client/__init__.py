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
    from stge_scripts.stge.client import ui, effects, recipes, creative_chest_ui
    from stge_scripts.stge.client import rainbow_rays, guidance
    effects.initialize()
    recipes.initialize()
    guidance.initialize()
    from stge_scripts.stge.client import mei
    mei.fuels_ready()
    _initialized = True
