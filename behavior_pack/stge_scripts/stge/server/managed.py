# coding=utf-8
"""Host machinery integration shared by conventional and rainbow generators."""
from stge_scripts.tooldelta.srv import CF, LEVEL_ID
from stge_scripts.stge.common.bridge import require_module
from stge_scripts.stge.common.events import RedstoneModeRequest
from stge_scripts.stge.common.state import safe_int, snapshot, INTEGER_TYPES
from stge_scripts.stge.server import registry

_host = require_module("server.export.machinery")
_shared = require_module("common.export.machinery")
flags = _shared.flags
FLAG_REDSTONE = 1 << 20
OWN_FLAGS = flags.DEACTIVE_FLAG_NO_INPUT | flags.DEACTIVE_FLAG_OUTPUT_FULL | flags.DEACTIVE_FLAG_POWER_FULL | FLAG_REDSTONE


class ManagedGenerator(_host.OperationListener, _host.WorkRenderer, _host.GUIControl, _host.BaseGenerator):
    energy_io_mode = (1, 1, 1, 1, 1, 1)
    key = ""
    transfer_limit = 0

    def __init__(self, dim, x, y, z, block_entity_data):
        self._bdata_cache = {}
        super(ManagedGenerator, self).__init__(dim, x, y, z, block_entity_data)
        self.handler.UnsubscribeOnTicking(self._base_generator_on_ticking)
        self._loaded = True
        self._actual_power = 0
        self._progress = 0.0
        self._status = {"reason": "待机"}
        self._running = False
        self._processing_cooldown = 0
        self._local_tick = 0
        self._signal_settle_until = -1
        self._pending_strength = None
        self._last_owner_attempt = None
        owner = self.bdata["stge:owner_uid"]
        self._owner_uid = owner if isinstance(owner, str) and owner else None
        self._mode = safe_int(self.bdata["stge:redstone_mode"] or 0, 0, 3)
        self._strength = safe_int(self.bdata["stge:redstone_strength"] or 0, 0, 15)
        self._pulses = safe_int(self.bdata["stge:pulses"] or 0)
        self.store_rf = safe_int(min(self.store_rf_max, max(0, self.store_rf)))
        self.handler.SubscribeOnBlockRedstoneStrengthChanged(self._on_strength)
        self.handler.SubscribeOnClick(self._on_ui_open)
        self.handler.SubscribeOnUnload(self._on_unload)
        registry.add(self)
        self._capture_owner()
        self._set_bdata("stge:redstone_mode", self._mode)
        self._sync_bdata(force_ui=True)

    def _set_bdata(self, key, value):
        cache = getattr(self, "_bdata_cache", None)
        if cache is None:
            self.bdata[key] = value
            return
        if key not in cache or cache[key] != value:
            cache[key] = value
            self.bdata[key] = value

    def _set_bdata_snapshot(self, key, value):
        cache = getattr(self, "_bdata_cache", None)
        if cache is None:
            self.bdata[key] = snapshot(value)
            return
        if key not in cache or cache[key] != value:
            snap = snapshot(value)
            cache[key] = snap
            self.bdata[key] = snap

    @property
    def owner_uid(self):
        return self._owner_uid

    def _capture_owner(self):
        if self._owner_uid is not None:
            return
        owner = self.GetOwner()
        if owner is None or (self._last_owner_attempt is not None and self._last_owner_attempt[0] == owner and self._local_tick - self._last_owner_attempt[1] < 20):
            return
        self._last_owner_attempt = (owner, self._local_tick)
        uid = CF.CreateHttp(LEVEL_ID).GetPlayerUid(owner)
        if uid is not None and uid > 0:
            self._owner_uid = str(uid)
            self.bdata["stge:owner_uid"] = self._owner_uid

    def _on_unload(self):
        self._loaded = False
        self._running = False
        self._processing_cooldown = 0
        registry.remove(self)

    def _update_work_status(self, flush=True):
        # The engine rebuilds a consumer when SetBlockStates changes its visual
        # active flag: measured input briefly falls to 0 and returns two ticks
        # later. Coalesce that rebuild window instead of minting false pulses.
        if flush and (self.deactive_flags == 0) != self._last_work_status:
            self._signal_settle_until = self._local_tick + 4
        _host.WorkRenderer._update_work_status(self, flush)

    def _on_redstone_changed(self):
        pass

    def _apply_strength(self, strength):
        if strength > 0 and self._strength == 0 and self._mode == 3:
            self._pulses = min(0x7fffffff, self._pulses + 1)
            self._set_bdata("stge:pulses", int(self._pulses))
        self._strength = strength
        self._set_bdata("stge:redstone_strength", strength)
        self._on_redstone_changed()

    def _on_strength(self, event):
        strength = safe_int(event.newStrength, 0, 15)
        if self._local_tick < self._signal_settle_until:
            self._pending_strength = strength
            return
        self._pending_strength = None
        self._apply_strength(strength)

    def _settle_strength(self):
        if self._pending_strength is not None and self._local_tick >= self._signal_settle_until:
            strength = self._pending_strength
            self._pending_strength = None
            self._apply_strength(strength)

    def set_redstone_mode(self, mode):
        mode = safe_int(mode, 0, 3)
        if mode != self._mode:
            self._mode = mode
            self._pulses = 0
            self._set_bdata("stge:redstone_mode", mode)
            self._set_bdata("stge:pulses", 0)
            self._on_redstone_changed()

    def _redstone_allows(self):
        if self._mode == 1:
            return self._strength > 0
        if self._mode == 2:
            return self._strength == 0
        if self._mode == 3:
            return self._pulses > 0
        return True

    def _spend_pulse(self):
        if self._pulses > 0:
            self._pulses -= 1
            self._set_bdata("stge:pulses", int(self._pulses))

    # Keep writes to the inherited property separate from reads for NetEase's E0203 check.
    def _apply_deactive_flags(self, new_flags):
        self.deactive_flags = int(new_flags)
        self.handler.CallOnDeactiveFlagsChangedHandlers(True)

    def _set_reason(self, flag, reason):
        current_flags = self.deactive_flags
        new_flags = (current_flags & ~OWN_FLAGS) | flag
        if self._status.get("reason") != reason or len(self._status) != 1:
            self._status = {"reason": reason}
        if new_flags != current_flags:
            self._apply_deactive_flags(new_flags)

    def is_spectrum_running(self):
        return self._loaded and (self._running or self._processing_cooldown > 0)

    def _on_ui_open(self, event, extra_datas=None):
        self._sync_bdata(force_ui=True)

    def _sync_ui_bdata(self):
        self._set_bdata("stge:progress", self._progress)
        self._set_bdata_snapshot("stge:status", self._status)

    def _sync_bdata(self, force_ui=False):
        self._set_bdata("stge:power", self._actual_power)
        if force_ui or self.ui_sync.GetPlayersInSync():
            self._sync_ui_bdata()

    def _end_tick(self, power, processing, elapsed_ticks=1):
        self._actual_power = safe_int(power)
        self._running = bool(processing)
        if processing:
            self._processing_cooldown = 10
        else:
            self._processing_cooldown = max(0, self._processing_cooldown - elapsed_ticks)
        self._sync_bdata()

    def AddPower(self, rf):
        # RF providers cannot be charged through an input-facing API.
        return False, rf

    def TakeoutPower(self, rf):
        if isinstance(rf, bool) or not isinstance(rf, INTEGER_TYPES) or rf < 0:
            raise ValueError("Invalid RF withdrawal request")
        self.handler.FlushSlowTicks()
        return int(super(ManagedGenerator, self).TakeoutPower(int(min(rf, self.store_rf))))

    def GivebackPower(self, rf):
        value = safe_int(rf)
        self.store_rf = safe_int(self.store_rf + value, 0, self.store_rf_max)

    def _push_output(self, budget):
        amount = min(self.store_rf, int(budget))
        if amount <= 0:
            return 0
        _, remaining = self._output_nearby(int(amount))
        pushed = int(amount - remaining)
        if pushed > 0:
            self.store_rf = int(self.store_rf - pushed)
        return pushed


@ManagedGenerator.ForOperation(RedstoneModeRequest)
def on_redstone_mode(event, machine):
    if not machine.ui_sync.PlayerInSync(event.player_id):
        return
    if not isinstance(event.mode, int) or isinstance(event.mode, bool) or not 0 <= event.mode <= 3:
        return
    position = CF.CreatePos(event.player_id).GetPos()
    if position is None or sum((a - b) ** 2 for a, b in zip(position, machine.xyz)) > 100:
        return
    machine.set_redstone_mode(event.mode)
