# coding=utf-8
"""Owner-scoped spectrum matching and five-tick, non-persistent RF credits."""
from stge_scripts.stge.common.bridge import require_module
from stge_scripts.stge.common.catalog import GENERATOR_KEYS, SPECS
from stge_scripts.stge.common.state import safe_int, INTEGER_TYPES
from stge_scripts.stge.server.managed import ManagedGenerator, flags, FLAG_REDSTONE
from stge_scripts.stge.server import registry

_host = require_module("server.export.machinery")
PER_TICK = 25000000
WINDOW = 5
_initialized = False


class RainbowGenerator(ManagedGenerator):
    key = "rainbow_generator"
    block_name = "stge:rainbow_generator"
    store_rf_max = PER_TICK * WINDOW
    bound_ui = "STGERainbowUI.main"
    transfer_limit = PER_TICK

    def __init__(self, dim, x, y, z, block_entity_data):
        self._credits = []
        self._receipt = []
        super(RainbowGenerator, self).__init__(dim, x, y, z, block_entity_data)
        # Unlike conventional storage, this is intentionally never restored.
        self.bdata["store_rf"] = 0
        self.handler.SubscribeOnTicking(self._tick)
        self.handler.SubscribeOnUnload(self._clear_credits)
        self._set_reason(flags.DEACTIVE_FLAG_NO_INPUT, "等待完整发电光谱")
        self._sync_bdata(force_ui=True)

    def _sync_ui_bdata(self):
        super(RainbowGenerator, self)._sync_ui_bdata()
        self._set_bdata("stge:rf", int(self.store_rf))

    @property
    def store_rf(self):
        return int(sum(credit[1] for credit in self._credits))

    @store_rf.setter
    def store_rf(self, value):
        if value != 0:
            raise ValueError("Rainbow RF must be issued as expiring credits")
        self._clear_credits()

    def _clear_credits(self):
        self._credits = []
        self._receipt = []

    def _prune(self):
        self._credits = [credit for credit in self._credits if credit[0] > self._local_tick and credit[1] > 0]

    def _debit(self, requested):
        self._prune()
        remaining = requested
        receipt = []
        for credit in self._credits:
            taken = min(credit[1], remaining)
            if taken > 0:
                credit[1] -= taken
                remaining -= taken
                receipt.append((credit[0], int(taken)))
            if remaining <= 0:
                break
        return int(requested - remaining), receipt

    def TakeoutPower(self, rf):
        if isinstance(rf, bool) or not isinstance(rf, INTEGER_TYPES) or rf < 0:
            raise ValueError("Invalid RF withdrawal request")
        taken, self._receipt = self._debit(int(min(rf, self.store_rf)))
        return taken

    def GivebackPower(self, rf):
        remaining = safe_int(rf)
        available = sum(amount for expiry, amount in self._receipt)
        if remaining > available:
            raise ValueError("Cannot return more RF than the preceding rainbow withdrawal")
        for expiry, amount in reversed(self._receipt):
            restored = min(amount, remaining)
            if restored > 0 and expiry > self._local_tick:
                for credit in self._credits:
                    if credit[0] == expiry:
                        credit[1] += restored
                        break
                else:
                    self._credits.append([expiry, restored])
            remaining -= restored
            if remaining <= 0:
                break
        self._credits.sort(key=lambda credit: credit[0])
        self._receipt = []

    def _push_output(self, speed=1.0):
        amount, receipt = self._debit(min(self.store_rf, PER_TICK))
        if amount <= 0:
            return
        self._receipt = receipt
        _, remaining = self._output_nearby(amount)
        self.GivebackPower(int(remaining))

    def _spectrum(self):
        owner = self.owner_uid
        if owner is None:
            return 0, {}, ["尚未取得放置者 UID"]
        machines = [machine for machine in list(registry.LOADED.values()) if machine.owner_uid == owner]
        rainbows = sorted(
            (machine for machine in machines if machine.key == self.key and machine._loaded),
            key=lambda machine: (machine.dim,) + machine.xyz,
        )
        rank = rainbows.index(self) + 1
        counts = dict((key, 0) for key in GENERATOR_KEYS)
        for machine in machines:
            if machine.key in counts and machine.is_spectrum_running():
                counts[machine.key] += 1
        missing = [
            "%s ×%d" % (SPECS[key].name, rank - counts[key])
            for key in GENERATOR_KEYS if counts[key] < rank
        ]
        return rank, counts, missing

    def _tick(self):
        self._local_tick += 1
        self._settle_strength()
        self._capture_owner()
        self._prune()
        rank, counts, missing = self._spectrum()
        allowed = self._redstone_allows()
        complete = allowed and rank > 0 and not missing
        if complete:
            self._credits.append([self._local_tick + WINDOW, PER_TICK])
            self._spend_pulse()
            self._set_reason(0, "发电光谱完整")
            self._push_output()
        else:
            self._clear_credits()
            self._set_reason(
                FLAG_REDSTONE if not allowed else flags.DEACTIVE_FLAG_NO_INPUT,
                "红石控制暂停" if not allowed else "发电光谱不完整",
            )
        self._status.update({
            "running": int(sum(1 for count in counts.values() if rank > 0 and count >= rank)),
            "required": 16,
            "rank": int(rank),
            "missing": missing,
            "counts": counts,
        })
        self._progress = 1.0 if complete else 0.0
        self._end_tick(PER_TICK if complete else 0, complete)


def initialize():
    global _initialized
    if not _initialized:
        _host.RegisterMachine(RainbowGenerator)
        _initialized = True
