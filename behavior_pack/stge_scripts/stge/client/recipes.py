# coding=utf-8
from stge_scripts.stge.common.bridge import require_module
from stge_scripts.stge.common.fuel_recipes import FUEL_RECIPE_CLASSES
from stge_scripts.stge.common.catalog import SPECS
from stge_scripts.stge.client.fuel_display import (
    ENERGY_SEGMENTS,
    layout_for,
    power_hover_text,
    progress_hover_text,
    stat_texts,
)

_render = require_module("client.export.recipes")
_initialized = False

# Bedrock EnchantType IDs used by the disenchantment fuel examples.
_ENCHANT_NAMES = {
    0: "保护", 1: "火焰保护", 2: "摔落保护", 3: "爆炸保护", 4: "弹射物保护",
    5: "荆棘", 6: "水下呼吸", 7: "深海探索者", 8: "水下速掘", 9: "锋利",
    10: "亡灵杀手", 11: "节肢杀手", 12: "击退", 13: "火焰附加", 14: "抢夺",
    15: "效率", 16: "精准采集", 17: "耐久", 18: "时运", 19: "力量",
    20: "冲击", 21: "火矢", 22: "无限", 23: "海之眷顾", 24: "饵钓",
    25: "冰霜行者", 26: "经验修补", 27: "绑定诅咒", 28: "消失诅咒",
}
_ENCHANT_LEVELS = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V"}


def _enchant_label(item):
    if item is None or item.id != "minecraft:enchanted_book" or not item.enchantData:
        return ""
    # Each MiniJEI example contains exactly one enchantment at its actual level.
    kind, level = item.enchantData[0]
    name = _ENCHANT_NAMES.get(kind)
    return "%s %s" % (name, _ENCHANT_LEVELS.get(level, level)) if name else ""


class STGEFuelRenderer(_render.MachineRecipeRendererBase):
    generator_key = "generator_furnace"
    render_ui_def_name = "STGERecipeUI.generator_furnace_mini"

    def __init__(self, recipe):
        _render.MachineRecipeRendererBase.__init__(self, recipe)
        self.recipe_icon_id = recipe.recipe_icon_id
        self._progress_ctrl = None
        self._flame_ctrl = None
        self._power_ctrl = None
        self._power_hover = ""
        self._static = False

    @classmethod
    def GetRenderHeight(cls, recipe):
        return 64

    def DeRender(self, panel):
        self._progress_ctrl = None
        self._flame_ctrl = None
        self._power_ctrl = None
        _render.MachineRecipeRendererBase.DeRender(self, panel)

    def RenderInit(self, panel):
        item_displayer = require_module("client.ui.recipe_checker.render_utils").ItemDisplayer
        adv = require_module("client.ui.recipe_checker.render_utils_advanced")
        machinery_utils = require_module("client.ui.machinery.utils")

        content = panel["content"]
        example = self.recipe.example
        layout = layout_for(self.generator_key)
        amount = example["fluid_amount"]

        for index, (kind, slot) in enumerate(layout["inputs"]):
            ctrl = content["body/input/%d" % index]
            if kind == "fluid":
                adv.FluidDisplayer(ctrl, "minecraft:lava", amount, amount or 1)
            else:
                item = example["inputs"].get(slot)
                if item is not None:
                    item_displayer(ctrl, item.copy())
                if self.generator_key == "generator_enchant":
                    content["body/input/enchant_label"].asLabel().SetText(_enchant_label(item))

        if layout["outputs"] and example["outputs"]:
            item_displayer(content["body/output/0"], example["outputs"][0].copy())

        rate_text, total_text, duration_text = stat_texts(
            self.generator_key, self.recipe.total_rf, self.recipe.tick_duration,
        )
        content["stats/rate"].asLabel().SetText(rate_text)
        content["stats/total"].asLabel().SetText(total_text)
        content["stats/duration"].asLabel().SetText(duration_text)

        self._power_hover = power_hover_text(
            self.generator_key, self.recipe.total_rf, self.recipe.tick_duration,
        )
        machinery_utils.SetHoverText(
            content["body/progress_hover"],
            progress_hover_text(self.generator_key, self.recipe.tick_duration),
        )

        self._progress_ctrl = content["body/progress"]
        self._power_ctrl = content["power"]
        self._flame_ctrl = content["body/flame"] if layout["flame"] else None
        self._static = self.recipe.tick_duration <= 1

        if self._static:
            machinery_utils.UpdateProgress(self._progress_ctrl, 1.0)
            if self._flame_ctrl is not None:
                machinery_utils.UpdateFlame(self._flame_ctrl, 1.0)
            adv.UpdateRecipePower(
                self._power_ctrl, 1.0, ENERGY_SEGMENTS, self._power_hover,
            )
        else:
            machinery_utils.UpdateProgress(self._progress_ctrl, 0.0)
            if self._flame_ctrl is not None:
                machinery_utils.UpdateFlame(self._flame_ctrl, 1.0)
            adv.UpdateRecipePower(
                self._power_ctrl, 0.0, ENERGY_SEGMENTS, self._power_hover,
            )

    def RenderUpdate(self, panel, render_ticks):
        if self._static or self._progress_ctrl is None or self._power_ctrl is None:
            return
        adv = require_module("client.ui.recipe_checker.render_utils_advanced")
        machinery_utils = require_module("client.ui.machinery.utils")

        steps = max(6, min(50, int(self.recipe.tick_duration) // 3))
        step = (render_ticks // 6) % (steps + 1)
        ratio = float(step) / float(steps)
        machinery_utils.UpdateProgress(self._progress_ctrl, ratio)
        if self._flame_ctrl is not None:
            machinery_utils.UpdateFlame(self._flame_ctrl, 1.0 - ratio)
        adv.UpdateRecipePower(
            self._power_ctrl, ratio, ENERGY_SEGMENTS, self._power_hover,
        )


def initialize():
    global _initialized
    if not _initialized:
        for key, recipe_cls in FUEL_RECIPE_CLASSES.items():
            renderer_cls = type("STGEFuelRenderer_" + key, (STGEFuelRenderer,), {
                "__module__": __name__,
                "generator_key": key,
                "render_ui_def_name": "STGERecipeUI." + key + "_mini",
                "recipe_icon_id": SPECS[key].id,
                "minijei_title": SPECS[key].name,
            })
            recipe_cls.SetRenderer(renderer_cls)
        _initialized = True
