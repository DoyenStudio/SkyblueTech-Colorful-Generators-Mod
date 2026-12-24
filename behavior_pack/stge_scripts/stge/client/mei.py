# coding=utf-8
"""Optional MoreEnoughItems client extension for the MiniJEI fuel collections."""
import mod.client.extraClientApi as client_api
from stge_scripts.tooldelta.events.client.ui import UiInitFinishedEvent

_ui_ready = False
_fuels_ready = False
_extension_cls = None
_page_classes = {}


@UiInitFinishedEvent.Listen()
def on_ui_ready(_event):
    global _ui_ready
    _ui_ready = True
    if _fuels_ready:
        setup()


def fuels_ready():
    global _fuels_ready
    _fuels_ready = True
    if _ui_ready:
        setup()


def setup():
    global _extension_cls
    try:
        api = client_api.CreateComponent(client_api.GetLocalPlayerId(),
                                         "MoreEnoughItems", "MeiApi")
    except Exception:
        return False
    if not api:
        return False
    if _extension_cls is None:
        _extension_cls = build_extension(api.GetExtensionCls())
    return api.RegisterExtension(_extension_cls)


def item_ingredient(ctx, item):
    # MEI's renderer and engine hover text use typed userData for book variants.
    user_data = (item.userData or {}).copy()
    if item.enchantData and "ench" not in user_data:
        user_data["ench"] = [
            {"id": {"__type__": 2, "__value__": kind},
             "lvl": {"__type__": 2, "__value__": level},
             "modEnchant": {"__type__": 8, "__value__": ""}}
            for kind, level in item.enchantData
        ]
    attr = ctx.Types.ItemAttr(user_data=user_data, enchant_data=item.enchantData)
    spec = ctx.Types.ItemSpec(item.id, item.newAuxValue, attr=attr)
    stack = ctx.Registry.ItemFactory.CreateFromSpec(spec).stack()
    return ctx.Types.Ingredient.of(stack, item.count)


def convert_fuel(ctx, key, fuel, lava_stack):
    from stge_scripts.stge.client.fuel_display import layout_for
    example = fuel.example
    layout = layout_for(key)
    inputs = []
    for kind, slot in layout["inputs"]:
        if kind == "fluid":
            inputs.append(ctx.Types.Ingredient.of(lava_stack, example["fluid_amount"]))
        else:
            item = example["inputs"].get(slot)
            if item is not None:
                inputs.append(item_ingredient(ctx, item))
    outputs = [item_ingredient(ctx, item) for item in example["outputs"]]
    return ctx.Types.Recipe(
        fuel.recipe_icon_id,
        inputs,
        outputs,
        recipe_id=fuel.recipe_id,
        data={"key": key, "rf": fuel.total_rf, "ticks": fuel.tick_duration},
    )


class _HoverPanel(object):
    """Lightweight MEI hover target for non-item controls (power bar & progress)."""

    __slots__ = ("HoverText", "OverlayControlVisible")

    def __init__(self, hover_text):
        self.HoverText = hover_text
        self.OverlayControlVisible = bool(hover_text)

    def Destroy(self):
        pass


def get_page_cls(ctx, key):
    from stge_scripts.stge.client.fuel_display import (
        ENERGY_SEGMENTS,
        anim_period,
        layout_for,
        power_hover_text,
        progress_hover_text,
        quantize_energy,
        stat_texts,
    )

    layout = layout_for(key)
    input_kinds = tuple(kind for kind, _slot in layout["inputs"])
    has_output = bool(layout["outputs"])
    has_flame = bool(layout["flame"])
    cache_key = (input_kinds, has_output, has_flame)
    cached = _page_classes.get(cache_key)
    if cached is not None:
        return cached

    binding = ctx.UI.Binding
    render_slot = ctx.UI.Slots.render_slot
    input_prefixes = ["mei_ui.recipe.input%d" % i for i in range(len(input_kinds))]

    class FuelPage(binding.RecipeUIScript):
        INPUT_KINDS = input_kinds
        HAS_OUTPUT = has_output
        HAS_FLAME = has_flame

        def __init__(self, recipe):
            binding.RecipeUIScript.__init__(self, recipe=recipe)
            self.input_controls = {}
            self.output_control = None
            self.progress_mask = None
            self.flame_mask = None
            self.power_mask = None
            self.period = None
            self.energy_shown = None

        def _find(self, path):
            ctrl = self.RecipeControl
            return ctrl.GetChildByPath(path) if ctrl is not None else None

        def _set_energy(self, level):
            if self.power_mask is None:
                return
            shown = quantize_energy(level, ENERGY_SEGMENTS)
            if shown == self.energy_shown:
                return
            self.energy_shown = shown
            try:
                self.power_mask.SetFullSize(
                    "y", {"followType": "parent", "relativeValue": shown},
                )
            except Exception:
                self.power_mask = None

        def OnCreate(self):
            data = getattr(self.Recipe, "Data", None) or {}
            machine_key = data.get("key") or "generator_furnace"
            rf = int(data.get("rf") or 0)
            ticks = int(data.get("ticks") or 0)

            for index in range(len(self.INPUT_KINDS)):
                self.input_controls[index] = self._find(
                    "/wrapper/content/body/input/%d" % index
                )
            if self.HAS_OUTPUT:
                self.output_control = self._find("/wrapper/content/body/output/0")

            rate_text, total_text, duration_text = stat_texts(machine_key, rf, ticks)
            for name, text in (
                ("rate", rate_text),
                ("total", total_text),
                ("duration", duration_text),
            ):
                label_ctrl = self._find("/wrapper/content/stats/" + name)
                if label_ctrl is not None:
                    label_ctrl.asLabel().SetText(text)

            progress = self._find("/wrapper/content/body/progress/mask")
            if progress is not None:
                self.progress_mask = progress.asImage()
                self.progress_mask.SetClipDirection("fromRightToLeft")

            if self.HAS_FLAME:
                flame = self._find("/wrapper/content/body/flame/mask")
                if flame is not None:
                    self.flame_mask = flame.asImage()
                    self.flame_mask.SetClipDirection("fromTopToBottom")

            self.power_mask = self._find("/wrapper/content/power/bar/mask")
            self.period = anim_period(ticks)

            if self.period is None:
                if self.progress_mask is not None:
                    self.progress_mask.SetSpriteClipRatio(0.0)
                if self.flame_mask is not None:
                    self.flame_mask.SetSpriteClipRatio(0.0)
                self._set_energy(1.0)
            else:
                if self.progress_mask is not None:
                    self.progress_mask.SetSpriteClipRatio(1.0)
                if self.flame_mask is not None:
                    self.flame_mask.SetSpriteClipRatio(0.0)
                self._set_energy(0.0)

        def OnAnimTick(self, ticks):
            if not self.period:
                return
            ratio = float(ticks % (self.period + 1)) / float(self.period)
            if self.progress_mask is not None:
                self.progress_mask.SetSpriteClipRatio(1.0 - ratio)
            if self.flame_mask is not None:
                self.flame_mask.SetSpriteClipRatio(ratio)
            self._set_energy(ratio)

        @binding.RecipeBinder.Group(input_prefixes)
        def input_slot(self, index):
            ctrl = self.input_controls.get(index)
            if ctrl is None or index >= len(self.INPUT_KINDS):
                return None
            inputs = self.Recipe.GetInputs()
            entry = inputs[index] if index < len(inputs) else None
            kind = self.INPUT_KINDS[index]
            if kind == "fluid":
                return render_slot(ctrl, entry, kind="fluid")
            return render_slot(ctrl, entry)

        if has_output:
            @binding.RecipeBinder.Group(["mei_ui.recipe.output0"])
            def output_slot(self, index):
                _ = index
                if self.output_control is None:
                    return None
                return render_slot(self.output_control, self.Recipe.GetPrimaryOutput())

        @binding.RecipeBinder.Group(["mei_ui.recipe.power"])
        def power_hover(self, index):
            _ = index
            data = getattr(self.Recipe, "Data", None) or {}
            return _HoverPanel(power_hover_text(
                data.get("key") or "generator_furnace",
                int(data.get("rf") or 0),
                int(data.get("ticks") or 0),
            ))

        @binding.RecipeBinder.Group(["mei_ui.recipe.progress"])
        def progress_hover(self, index):
            _ = index
            data = getattr(self.Recipe, "Data", None) or {}
            return _HoverPanel(progress_hover_text(
                data.get("key") or "generator_furnace",
                int(data.get("ticks") or 0),
            ))

        def OnDestroy(self):
            self.DestroyBindings()

    _page_classes[cache_key] = FuelPage
    return FuelPage


def _make_category(ctx, machine, index, station, control_def, preview_def):
    kwargs = {
        "category_id": machine,
        "name_key": "tile." + machine + ".name",
        "icon": (machine, 0),
        "stations": [station],
        "sort_index": 200 + index,
        "control_def": control_def,
    }
    try:
        return ctx.Types.RecipeCategory(preview_def=preview_def, **kwargs)
    except TypeError:
        category = ctx.Types.RecipeCategory(**kwargs)
        if hasattr(category, "PreviewDef"):
            category.PreviewDef = preview_def
        return category


def build_extension(base):
    from stge_scripts.stge.common.catalog import GENERATOR_KEYS, SPECS
    from stge_scripts.stge.common.fuel_recipes import FUEL_COLLECTIONS

    class FuelExtension(base):
        ID = "stge:generator_fuels"
        NAME = "itemCategory.name.stge"
        DESCRIPTION = "stge.mei.description"
        VERSION = "1.1.0"
        MIN_API_VERSION = 2

        def OnRegister(self, ctx):
            self.registered = []
            registry = ctx.Registry.SourceRegistry
            factory = ctx.Registry.ItemFactory

            # The host registers the "fluid" slot panel. Keep that kind in trees
            # as well as the recipe grid. ItemSpec works before MEI indexes IDs.
            class FluidStack(ctx.Types.ItemStack):
                KIND = "fluid"

            lava = FluidStack(factory.CreateFromSpec(ctx.Types.ItemSpec("minecraft:lava")))
            for index, key in enumerate(GENERATOR_KEYS):
                machine = SPECS[key].id
                source = ctx.Types.StaticRecipeSource(machine)
                for fuel in FUEL_COLLECTIONS[key]:
                    if not source.Add(convert_fuel(ctx, key, fuel, lava)):
                        raise ValueError("Duplicate MEI fuel recipe: " + fuel.recipe_id)
                station = factory.CreateFromSpec(ctx.Types.ItemSpec(machine)).stack()
                ns = "STGEMei_" + key
                category = _make_category(
                    ctx,
                    machine,
                    index,
                    station,
                    ns + ".RECIPES_GRID",
                    ns + ".PREVIEW",
                )
                page_cls = get_page_cls(ctx, key)
                if not registry.RegisterCategory(category):
                    ctx.Log.error("Could not register fuel category " + machine)
                    continue
                if (not registry.RegisterSource(source) or
                        not ctx.Registry.RecipeUIManager.RegisterScript(machine, page_cls)):
                    registry.UnRegisterCategory(machine)
                    ctx.Log.error("Could not register fuel page " + machine)
                    continue
                self.registered.append(machine)

        def OnUnload(self, ctx):
            for machine in self.registered:
                ctx.Registry.RecipeUIManager.UnRegisterScript(machine)
                ctx.Registry.SourceRegistry.UnRegisterCategory(machine)
            self.registered = []

    return FuelExtension
