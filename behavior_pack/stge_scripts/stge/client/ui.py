# coding=utf-8
"""Generator container panels and the non-container rainbow status screen."""
import time

from stge_scripts.stge.common.bridge import require_module
from stge_scripts.stge.common.catalog import FLUID_CAPACITY, GENERATOR_KEYS, SPECS
from stge_scripts.stge.common.events import RedstoneModeRequest
from stge_scripts.stge.common.fuel_recipes import FUEL_COLLECTIONS

_runtime = require_module("tooldelta.cli")
_ui = require_module("tooldelta.ui")
_nbt = require_module("tooldelta.utils.nbt")
_shared = require_module("common.export.machinery")
_machinery_ui = require_module("client.export.machinery")
_machine_screen = require_module("client.ui.machinery.define")
_block_events = require_module("tooldelta.events.client")

CF, LEVEL_ID = _runtime.CF, _runtime.LEVEL_ID
K_STORE_RF = _shared.K_STORE_RF
FluidSlotClient = _shared.FluidSlotClient
Binder = _ui.Binder
RegistToolDeltaScreen = _ui.RegistToolDeltaScreen
MAIN_PATH = _machinery_ui.MAIN_PATH
RAINBOW_PATH = _ui.SCREEN_BASE_PATH / "panel"
MachinePanelUIProxyEx = _machinery_ui.MachinePanelUIProxyEx
MachinePanelUI = _machine_screen.MachinePanelUI
GetValue = _nbt.GetValueWithDefault
MODE_NAMES = ("始终运行", "有信号运行", "无信号运行", "单次脉冲")
REDSTONE_CYCLE_NAMES = ("一直开启", "红石启动", "红石关闭", "红石脉冲")
REDSTONE_CYCLE_ITEMS = (
    "minecraft:gunpowder", "minecraft:redstone",
    "minecraft:redstone_torch", "minecraft:repeater",
)
_LED_GREEN = (0.333, 0.761, 0.290)
_LED_AMBER = (0.949, 0.698, 0.200)
_LED_RED = (0.878, 0.282, 0.243)
_POWER_ACTIVE_COLOR = (0.10, 0.48, 0.16)
_POWER_IDLE_COLOR = (0.22, 0.22, 0.22)
_SPECTRUM_ACTIVE_COLOR = (0.12, 0.48, 0.18)
_SPECTRUM_IDLE_COLOR = (0.38, 0.38, 0.38)
_SPECTRUM_ERROR_COLOR = (0.68, 0.20, 0.18)


def _format_rf(rf):
    return ("%d RF" % rf) if 0 <= rf < 1000 else _machinery_ui.FormatRF(rf)


def _load_redstone_icons():
    Item = require_module("tooldelta.define").Item
    return tuple(
        int(Item(item_id).GetBasicInfo().id_aux)
        for item_id in REDSTONE_CYCLE_ITEMS
    )


def _sync_cycle_button(owner, data):
    mode = int(_number(data, "stge:redstone_mode"))
    mode = mode if 0 <= mode < len(REDSTONE_CYCLE_NAMES) else 0
    changed = mode != owner._redstone_mode
    # Rapid clicks advance the last request while the icon follows NBT.
    # A full turn can equal the old NBT value before any request arrives;
    # wait for a changed readback or the deadline before clearing it.
    if (
        (changed and mode == owner._redstone_pending_mode)
        or time.time() >= owner._redstone_pending_until
    ):
        owner._redstone_pending_mode = None
    if changed:
        owner._redstone_mode = mode
        owner.redstone_icon.SetPropertyBag({
            "#item_id_aux": owner._redstone_icons[mode],
        })
        description = "\n有红石信号时暂停" if mode == 2 else ""
        _machinery_ui.SetHoverText(
            owner.redstone_cycle,
            "当前红石模式：%s%s\n点击轮换" % (
                REDSTONE_CYCLE_NAMES[mode], description,
            ),
        )


def _cycle_redstone_mode(owner, pos):
    if not getattr(owner, "inited", False):
        return
    data = _read_data(pos)
    if data is None:
        return
    _sync_cycle_button(owner, data)
    mode = owner._redstone_pending_mode
    if mode is None:
        mode = owner._redstone_mode
    target = (mode + 1) % len(REDSTONE_CYCLE_NAMES)
    owner._set_mode(target)
    owner._redstone_pending_mode = target
    owner._redstone_pending_until = time.time() + 3.0

# The host's native-container proxy records the clicked machine position through
# its own ClientBlockUseEvent bus. Register our blocks in that same whitelist.
_block_events.ClientBlockUseEvent.AddExtraBlocks(
    set("stge:" + key for key in GENERATOR_KEYS) | set(("stge:rainbow_generator",))
)


def _read_data(pos):
    # type: (tuple[int, int, int]) -> dict | None
    data = CF.CreateBlockInfo(LEVEL_ID).GetBlockEntityData(tuple(pos))
    if data is None:
        return None
    return data.get("exData", {})


def _status(data):
    # Native nested dictionaries arrive in the client NBT representation.
    value = _nbt.NBT2Py(data.get("stge:status", {}))
    return value if isinstance(value, dict) else {}


def _number(data, key, default=0):
    value = GetValue(data, key, default)
    return value if isinstance(value, (int, float)) else default


@RegistToolDeltaScreen("STGEGeneratorUI.main", is_proxy=True)
class GeneratorUI(MachinePanelUIProxyEx):
    IS_GENERATOR = True

    def __init__(self, screen_name, screen_instance, params=None):
        MachinePanelUIProxyEx.__init__(self, screen_name, screen_instance, params)
        block = CF.CreateBlockInfo(LEVEL_ID).GetBlock(tuple(self.pos[1:]))
        key = block[0].split(":", 1)[1] if block else "generator_furnace"
        self.spec = SPECS[key]
        self.available_extra_pages = (_machinery_ui.ItemPipeSettingsPageIndirectional,)
        if self.spec.fluid:
            self.available_extra_pages += (
                _machinery_ui.FluidPipeSettingsPageIndirectional,
            )

    def OnCreate(self):
        _machinery_ui.AsRecipeCheckerBtn(
            self.GetElement(MAIN_PATH / "recipe_check_btn").asButton(),
            FUEL_COLLECTIONS[self.spec.key],
        )
        self.power_bar = self.GetElement(MAIN_PATH / "power_bar")
        self.progress = self.GetElement(MAIN_PATH / "progress")
        self.energy_text = self.GetElement(MAIN_PATH / "energy_text").asLabel()
        self.power_text = self.GetElement(MAIN_PATH / "power_text").asLabel()
        self.progress_text = self.GetElement(MAIN_PATH / "progress_text").asLabel()
        self.fluid_text = self.GetElement(MAIN_PATH / "fluid_text").asLabel()
        self.mode_text = self.GetElement(MAIN_PATH / "mode_text").asLabel()
        self.fluid_ctrl = self.GetElement(MAIN_PATH / "fluid_display")
        self.fluid_ctrl.SetVisible(bool(self.spec.fluid))
        self.fluid_displayer = _machinery_ui.FluidDisplayer(self.fluid_ctrl)
        secondary = self.spec.key == "generator_slime"
        self.GetElement(MAIN_PATH / "secondary_slot").SetVisible(secondary)
        self.GetElement(MAIN_PATH / "secondary_label").SetVisible(secondary)
        if self.spec.key == "generator_lava":
            self.GetElement(MAIN_PATH / "input_label").asLabel().SetText("熔岩桶")
        self.OnTicking()

    def OnTicking(self):
        if not getattr(self, "inited", False):
            return
        data = _read_data(self.pos[1:])
        if data is None:
            return
        rf = _number(data, K_STORE_RF)
        maximum = self.spec.capacity
        power = _number(data, "stge:power")
        progress = max(0.0, min(1.0, _number(data, "stge:progress")))
        mode = int(_number(data, "stge:redstone_mode"))
        mode = mode if 0 <= mode < len(MODE_NAMES) else 0
        status = _status(data)
        _machinery_ui.UpdatePowerBar(self.power_bar, rf, maximum)
        _machinery_ui.UpdateProgress(self.progress, progress)
        self.energy_text.SetText("%d / %d RF" % (rf, maximum))
        self.power_text.SetText("当前发电：%d RF/t" % power)
        self.progress_text.SetText("燃烧进度：%.0f%%" % (progress * 100))
        self.mode_text.SetText("红石：%s" % MODE_NAMES[mode])
        if self.spec.fluid:
            tank = FluidSlotClient(data, 0)
            amount = tank.volume
            capacity = FLUID_CAPACITY
            self.fluid_displayer.update(tank.fluid_id or "minecraft:lava", amount, capacity)
            self.fluid_text.SetText("熔岩：%d / %d mB  %s" % (
                amount, capacity, status.get("reason", ""),
            ))
        else:
            self.fluid_text.SetText(status.get("reason", ""))

    def _set_mode(self, mode):
        RedstoneModeRequest(self.pos[1], self.pos[2], self.pos[3], mode).send()

    @Binder.binding(Binder.BF_ButtonClickUp, "#STGEGeneratorUI.redstone_0")
    def on_redstone_always(self, _):
        self._set_mode(0)

    @Binder.binding(Binder.BF_ButtonClickUp, "#STGEGeneratorUI.redstone_1")
    def on_redstone_high(self, _):
        self._set_mode(1)

    @Binder.binding(Binder.BF_ButtonClickUp, "#STGEGeneratorUI.redstone_2")
    def on_redstone_low(self, _):
        self._set_mode(2)

    @Binder.binding(Binder.BF_ButtonClickUp, "#STGEGeneratorUI.redstone_3")
    def on_redstone_pulse(self, _):
        self._set_mode(3)


class _CompactGeneratorUI(GeneratorUI):
    REDSTONE_NAMES = REDSTONE_CYCLE_NAMES
    REDSTONE_ITEMS = REDSTONE_CYCLE_ITEMS

    def OnCreate(self):
        _machinery_ui.AsRecipeCheckerBtn(
            self.GetElement(MAIN_PATH / "recipe_check_btn").asButton(),
            FUEL_COLLECTIONS[self.spec.key],
        )
        self.power_bar = self.GetElement(MAIN_PATH / "power_bar")
        self.progress = self.GetElement(MAIN_PATH / "progress")
        self.redstone_cycle = self.GetElement(MAIN_PATH / "redstone_cycle")
        self.redstone_icon = self.redstone_cycle["icon"]
        self._redstone_icons = _load_redstone_icons()
        self._redstone_mode = None
        self._redstone_pending_mode = None
        self._redstone_pending_until = 0.0
        if self.spec.fluid:
            self.fluid_displayer = _machinery_ui.FluidDisplayer(
                self.GetElement(MAIN_PATH / "fluid_display"),
            )
        self.OnTicking()

    def _sync_redstone_mode(self, data):
        _sync_cycle_button(self, data)

    def OnTicking(self):
        if not getattr(self, "inited", False):
            return
        data = _read_data(self.pos[1:])
        if data is None:
            return
        rf = _number(data, K_STORE_RF)
        maximum = self.spec.capacity
        progress = max(0.0, min(1.0, _number(data, "stge:progress")))
        _machinery_ui.UpdatePowerBar(self.power_bar, rf, maximum)
        _machinery_ui.UpdateProgress(self.progress, progress)
        self._sync_redstone_mode(data)
        if self.spec.fluid:
            tank = FluidSlotClient(data, 0)
            self.fluid_displayer.update(
                tank.fluid_id or "minecraft:lava",
                tank.volume,
                FLUID_CAPACITY,
            )

    @Binder.binding(Binder.BF_ButtonClickUp, "#STGEGeneratorUI.redstone_cycle")
    def on_redstone_cycle(self, _):
        _cycle_redstone_mode(self, self.pos[1:])


@RegistToolDeltaScreen("STGEGeneratorUI.potion_main", is_proxy=True)
class PotionGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.netherstar_main", is_proxy=True)
class NetherstarGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.death_main", is_proxy=True)
class DeathGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.culinary_main", is_proxy=True)
class CulinaryGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.ender_main", is_proxy=True)
class EnderGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.furnace_main", is_proxy=True)
class FurnaceGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.overclock_main", is_proxy=True)
class OverclockGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.pink_main", is_proxy=True)
class PinkGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.dragonsbreath_main", is_proxy=True)
class DragonsBreathGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.enchant_main", is_proxy=True)
class DisenchantmentGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.survival_main", is_proxy=True)
class SurvivalGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.redstone_main", is_proxy=True)
class HeatedRedstoneGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.ice_main", is_proxy=True)
class FrostyGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.tnt_main", is_proxy=True)
class TNTGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.lava_main", is_proxy=True)
class LavaGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGEGeneratorUI.slime_main", is_proxy=True)
class SlimeGeneratorUI(_CompactGeneratorUI):
    pass


@RegistToolDeltaScreen("STGERainbowUI.main")
class RainbowGeneratorUI(MachinePanelUI):
    IS_GENERATOR = True
    EXIT_BTN_PATH = RAINBOW_PATH / "close_btn"
    allow_esc_exit = True

    def _on_create(self):
        # A pushed non-container screen can receive Update before its native
        # control tree is ready, especially while a container is still open.
        self._stge_creation_cancelled = False
        self._finish_create(0)

    def _finish_create(self, attempt):
        if self._stge_creation_cancelled:
            return
        if self.GetBaseUIControl(RAINBOW_PATH / "power_bar") is None:
            if attempt >= 10:
                raise RuntimeError("Rainbow UI control tree did not become ready")
            require_module("tooldelta.utils.timer").ExecLater(0, self._finish_create, attempt + 1)
            return
        MachinePanelUI._on_create(self)

    def _on_destroy(self):
        self._stge_creation_cancelled = True
        MachinePanelUI._on_destroy(self)

    def OnCreate(self):
        self.status_led = self.GetElement(RAINBOW_PATH / "title_bar/status_led")
        self.status_core = self.status_led["core"].asImage()
        self.status_blink = self.status_led["blink"]
        self.rainbow_core = self.GetElement(RAINBOW_PATH / "rainbow_core")
        self.rainbow_core_icon = self.rainbow_core["icon"].asImage()
        self.redstone_cycle = self.GetElement(RAINBOW_PATH / "redstone_cycle")
        self.redstone_icon = self.redstone_cycle["icon"]
        self._redstone_icons = _load_redstone_icons()
        self._redstone_mode = None
        self._redstone_pending_mode = None
        self._redstone_pending_until = 0.0
        self.telemetry = self.GetElement(RAINBOW_PATH / "telemetry")
        self.power_text = self.telemetry["power_text"].asLabel()
        self.spectrum_text = self.telemetry["spectrum_text"].asLabel()
        self.spectrum_bar = self.telemetry["spectrum_bar"]
        self.power_bar = self.GetElement(RAINBOW_PATH / "power_bar")
        self.generator_tiles = []
        for index in range(len(GENERATOR_KEYS)):
            tile = self.GetElement(RAINBOW_PATH / ("spectrum_tray/gen_%d" % index))
            self.generator_tiles.append((
                tile,
                tile["icon"].asImage(),
                tile["dot_bg"],
                tile["dot"],
            ))
        self._tile_states = [None] * len(GENERATOR_KEYS)
        self._core_active = None
        self._led_state = None
        self._power_display = None
        self._spectrum_display = None
        self.OnTicking()

    def _apply_status_led(self, color, blink, hover):
        state = (color, blink)
        if state != self._led_state:
            self._led_state = state
            self.status_core.SetSpriteColor(color)
            _machinery_ui.PlayLoop(self.status_blink, blink)
        _machinery_ui.SetHoverText(self.status_led, hover)

    def OnTicking(self):
        if not getattr(self, "inited", False):
            return
        data = _read_data((self.x, self.y, self.z))
        if data is None:
            return
        rf = _number(data, "stge:rf")
        maximum = SPECS["rainbow_generator"].capacity
        power = _number(data, "stge:power")
        status = _status(data)
        counts = status.get("counts", {})
        raw_rank = int(status.get("rank", 0))
        rank = max(1, raw_rank)
        running = max(0, min(len(GENERATOR_KEYS), int(status.get("running", 0))))
        missing = status.get("missing", [])
        reason = status.get("reason", "等待发电机工作")
        active = power > 0
        unowned = raw_rank <= 0
        paused = (not active) and (reason == "红石控制暂停")

        _sync_cycle_button(self, data)
        _machinery_ui.UpdatePowerBar(self.power_bar, rf, maximum)
        _machinery_ui.UpdateProgress(
            self.spectrum_bar, float(running) / float(len(GENERATOR_KEYS)),
        )

        if active != self._core_active:
            self._core_active = active
            if active:
                self.rainbow_core_icon.SetSpriteColor((1.0, 1.0, 1.0))
                self.rainbow_core_icon.SetAlpha(1.0)
            else:
                self.rainbow_core_icon.SetSpriteColor((0.65, 0.65, 0.65))
                self.rainbow_core_icon.SetAlpha(0.45)

        power_label = "%s/t" % _format_rf(power)
        power_color = _POWER_ACTIVE_COLOR if active else _POWER_IDLE_COLOR
        if self._power_display != (power_label, power_color):
            self._power_display = (power_label, power_color)
            self.power_text.SetText(power_label)
            self.power_text.SetColor(power_color)

        missing_hint = ""
        if missing:
            missing_hint = "、".join(missing[:4])
            if len(missing) > 4:
                missing_hint += " 等%d项" % len(missing)

        if active:
            spec_label = ("#%d · 光谱完整" % rank) if rank > 1 else "光谱完整 · 16 / 16"
            spec_color = _SPECTRUM_ACTIVE_COLOR
            led_color, led_blink = _LED_GREEN, False
            led_hover = "§a运行中\n§7· 发电光谱完整 · %s/t" % _format_rf(power)
            state_line = "§a运行中"
        elif unowned:
            spec_label = "等待绑定放置者"
            spec_color = _SPECTRUM_ERROR_COLOR
            led_color, led_blink = _LED_RED, True
            led_hover = "§c停机\n§7· 尚未取得放置者 UID"
            state_line = "§c未绑定放置者"
        elif paused:
            spec_label = "红石暂停 · %d / 16" % running
            spec_color = _SPECTRUM_ERROR_COLOR
            led_color, led_blink = _LED_RED, True
            led_hover = "§c停机\n§7· 红石控制暂停"
            state_line = "§c红石控制暂停"
        else:
            spec_label = ("#%d · 光谱 %d / 16" % (rank, running)) if rank > 1 else ("光谱 %d / 16" % running)
            spec_color = _SPECTRUM_IDLE_COLOR
            led_color, led_blink = _LED_AMBER, False
            led_hover = "§e待机\n§7· 光谱 %d / 16" % running
            if missing_hint:
                led_hover += "\n§7· 缺少：" + missing_hint
            state_line = "§e等待完整光谱"

        if self._spectrum_display != (spec_label, spec_color):
            self._spectrum_display = (spec_label, spec_color)
            self.spectrum_text.SetText(spec_label)
            self.spectrum_text.SetColor(spec_color)
        self._apply_status_led(led_color, led_blink, led_hover)

        summary_lines = [
            "§d彩虹发电机" if unowned else ("§d彩虹发电机 §7(#%d)" % rank),
            "§7状态：" + state_line,
            "§7输出：§f%s/t" % _format_rf(power),
        ]
        if not unowned:
            summary_lines.append("§7光谱：§f%d / 16 §7(同玩家名下每种需 %d 台)" % (running, rank))
        if missing_hint and not active:
            summary_lines.append("§e缺少：§7" + missing_hint)
        summary_hover = "\n".join(summary_lines)
        _machinery_ui.SetHoverText(self.rainbow_core, summary_hover)
        _machinery_ui.SetHoverText(self.telemetry, summary_hover)

        for index, key in enumerate(GENERATOR_KEYS):
            count = int(counts.get(key, 0))
            satisfied = (not unowned) and count >= rank
            tile, icon, dot_bg, dot = self.generator_tiles[index]
            if self._tile_states[index] != satisfied:
                self._tile_states[index] = satisfied
                if satisfied:
                    icon.SetSprite("textures/blocks/stge/%s_front_active" % key)
                    icon.SetSpriteColor((1.0, 1.0, 1.0))
                    icon.SetAlpha(1.0)
                    dot_bg.SetVisible(True)
                    dot.SetVisible(True)
                else:
                    icon.SetSprite("textures/blocks/stge/%s_front" % key)
                    icon.SetSpriteColor((0.58, 0.58, 0.58))
                    icon.SetAlpha(0.72)
                    dot_bg.SetVisible(False)
                    dot.SetVisible(False)
            spec_name = SPECS[key].name
            if unowned:
                tile_hover = "§f%s\n§7等待绑定放置者" % spec_name
            elif satisfied:
                tile_hover = "§f%s\n§a已满足：§f%d / %d" % (spec_name, count, rank)
            else:
                tile_hover = "§f%s\n§c运行不足：§f%d / %d\n§7同玩家名下需再启动 %d 台" % (
                    spec_name, count, rank, rank - count,
                )
            _machinery_ui.SetHoverText(tile, tile_hover)

    def _set_mode(self, mode):
        RedstoneModeRequest(self.x, self.y, self.z, mode).send()

    @Binder.binding(Binder.BF_ButtonClickUp, "#STGERainbowUI.redstone_cycle")
    def on_redstone_cycle(self, _):
        _cycle_redstone_mode(self, (self.x, self.y, self.z))
