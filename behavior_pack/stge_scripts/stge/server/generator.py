# coding=utf-8
"""Paid fuel batches with source timing and native host inventory/fluid storage."""
import math

from stge_scripts.tooldelta.srv import CF, LEVEL_ID
from stge_scripts.stge.common.bridge import require_module
from stge_scripts.stge.common.catalog import GENERATOR_KEYS, SPECS
from stge_scripts.stge.common.fuels import get_batch, is_valid_fuel, is_lava_bucket
from stge_scripts.stge.common.state import safe_int, split_rf, join_rf, snapshot
from stge_scripts.stge.server.managed import ManagedGenerator, flags, FLAG_REDSTONE
from stge_scripts.stge.server import effects

_host = require_module("server.export.machinery")
Item = require_module("tooldelta.define").Item
SPEED_CARD = "skybluetech:upgrader_basic_speed"
BATCH_SYNC_TICKS = 20
CLASSES = {}
_initialized = False


class FuelGenerator(ManagedGenerator, _host.UpgradeControl, _host.MultiFluidContainer):
    item_input_slots = (0,)
    item_output_slots = (2,)
    upgrade_slot_start = 3
    upgrade_slots = 1
    allow_upgraders = frozenset((SPEED_CARD,))
    fluid_io_mode = (2, 2, 2, 2, 2, 2)
    fluid_input_slots = ()
    fluid_output_slots = ()
    fluid_slot_max_volumes = {}
    bound_ui = None

    def __init__(self, dim, x, y, z, block_entity_data):
        self._batch = None
        self._carry = float(block_entity_data["stge:start_credit"] or 0.0)
        if math.isnan(self._carry) or math.isinf(self._carry) or not 0 <= self._carry < 1:
            raise ValueError("Invalid STGE start credit")
        self._applying = False
        self._input_dirty = True
        self._blocked_ticks = 0
        self._batch_sync_ticks = 0
        super(FuelGenerator, self).__init__(dim, x, y, z, block_entity_data)
        saved = self.bdata["stge:batch"]
        if saved is not None:
            self._batch = self._load_batch(saved)
            self._progress = self._batch["elapsed"] / self._batch["total_ticks"]
        self.handler.SubscribeOnSlowTicking(self._on_slow_tick)
        self.handler.SubscribeOnSlotUpdate(self._slot_update)
        self.handler.SubscribeOnAddedFluid(self._fluid_update)
        self.handler.SubscribeOnReducedFluid(self._fluid_update)
        self.handler.SubscribeOnUnload(self._save_batch)
        self._set_reason(flags.DEACTIVE_FLAG_NO_INPUT, "待机")
        self._sync_bdata(force_ui=True)

    @staticmethod
    def _load_batch(record):
        result = snapshot(record)
        if result.get("schema") != 1 or not isinstance(result.get("recipe_id"), str):
            raise ValueError("Invalid STGE fuel batch schema")
        ticks = safe_int(result["total_ticks"])
        elapsed = result["elapsed"]
        if not isinstance(elapsed, (int, float)) or isinstance(elapsed, bool):
            raise ValueError("Invalid STGE fuel progress")
        # BlockEntityData rounds floats to float32. Permit at most one ULP
        # beyond the end while the integer RF ledger remains authoritative.
        tolerance = 2.0 ** max(-23, math.frexp(float(max(1, ticks)))[1] - 24)
        if math.isnan(float(elapsed)) or math.isinf(float(elapsed)) or not 0 <= elapsed <= ticks + tolerance:
            raise ValueError("STGE fuel progress outside paid batch")
        elapsed = min(float(ticks), float(elapsed))
        total = join_rf(result["total_rf"])
        accounted = join_rf(result["accounted_rf"])
        if accounted > total or ticks == 0:
            raise ValueError("Invalid STGE fuel accounting")
        result["elapsed"] = float(elapsed)
        result["_total_rf"] = total
        result["_accounted_rf"] = accounted
        return result

    def _save_batch(self):
        self._batch_sync_ticks = 0
        batch = self._batch
        if batch is None:
            record = None
        else:
            total = batch.get("_total_rf")
            if total is None:
                total = join_rf(batch["total_rf"])
                batch["_total_rf"] = total
            accounted = batch.get("_accounted_rf")
            if accounted is None:
                accounted = join_rf(batch["accounted_rf"])
                batch["_accounted_rf"] = accounted
            record = {
                "schema": 1,
                "recipe_id": batch["recipe_id"],
                "total_rf": split_rf(total),
                "total_ticks": batch["total_ticks"],
                "elapsed": batch["elapsed"],
                "accounted_rf": split_rf(accounted),
            }
        self._set_bdata_snapshot("stge:batch", record)
        self._set_bdata("stge:start_credit", self._carry)

    def _base_speed_control_set_deactive_flag(self, flag, flush=True):
        # Paid fuel batches preserve progress across temporary deactivation.
        pass

    def _on_redstone_changed(self):
        self._input_dirty = True

    def _slot_update(self, slot):
        if not self._applying and slot != 3:
            self._input_dirty = True

    def _fluid_update(self, slot, fluid_id, volume, is_final):
        if is_final:
            self._input_dirty = True

    def TakeoutPower(self, rf):
        taken = super(FuelGenerator, self).TakeoutPower(rf)
        if taken > 0:
            self._input_dirty = True
        return taken

    def DropAllItems(self):
        # Include the manual-only upgrade slot without exposing it to pipes.
        from stge_scripts.tooldelta.internal import GetServer
        for slot in range(4):
            item = self.GetSlotItem(slot)
            if item is None or not self.SetSlotItem(slot, None):
                continue
            entity_id = GetServer().CreateEngineItemEntity(item.marshal(), self.dim, self.xyz)
            if entity_id is None and not self.SetSlotItem(slot, item):
                raise RuntimeError("STGE could not restore an undropped container item")

    def IsValidInput(self, slot, item):
        if item is None:
            return False
        if self.InUpgradeSlot(slot):
            return _host.UpgradeControl.IsValidInput(self, slot, item)
        if slot not in self.item_input_slots:
            return False
        if self.key == "generator_lava" and slot == 0:
            return is_lava_bucket(item)
        return is_valid_fuel(self.key, slot, item)

    def IsValidFluidInput(self, slot, fluid_id):
        return slot == 0 and self.key in ("generator_lava", "generator_redstone") and fluid_id == "minecraft:lava"

    def _fluid_amount(self):
        if not self.fluid_input_slots:
            return 0
        fluid = self.fluids[0]
        return int(fluid.volume) if fluid.fluid_id == "minecraft:lava" else 0

    def _merged_output(self, outputs):
        current = self.GetSlotItem(2)
        result = current.copy() if current is not None else None
        for output in outputs:
            if result is None:
                result = output.copy()
            elif result.CanMerge(output):
                result.count += output.count
            else:
                return False, None
            if result.count > result.GetBasicInfo().maxStackSize:
                return False, None
        return True, result

    def _apply_inventory(self, changes):
        before = {slot: self.GetSlotItem(slot) for slot in changes}
        applied = []
        self._applying = True
        try:
            for slot, item in changes.items():
                if not self.SetSlotItem(slot, item):
                    for changed in applied:
                        if not self.SetSlotItem(changed, before[changed]):
                            raise RuntimeError("STGE inventory rollback failed")
                    return False
                applied.append(slot)
        finally:
            self._applying = False
        return True

    def _load_lava_bucket(self):
        if self.key != "generator_lava":
            return
        bucket = self.GetSlotItem(0)
        if bucket is None or not is_lava_bucket(bucket):
            return
        if self.fluids[0].max_volume - self.fluids[0].volume < 1000 or not self.fluids[0].canMerge("minecraft:lava"):
            return
        ok, returned = self._merged_output([Item("minecraft:bucket")])
        if not ok:
            return
        rest = bucket.copy()
        rest.count -= 1
        if self._apply_inventory({0: rest if rest.count > 0 else None, 2: returned}):
            ok, remaining = self.AddFluid("minecraft:lava", 1000)
            if not ok or remaining:
                raise RuntimeError("STGE checked lava bucket could not enter its tank")

    def _start_batch(self, virtual_rf=None):
        items = self.GetInputSlotItems()
        fuel = get_batch(self.key, items, self._fluid_amount())
        if fuel is None:
            self._set_reason(flags.DEACTIVE_FLAG_NO_INPUT, "缺少有效燃料")
            return False, 0
        total = fuel.total_rf
        ticks = safe_int(fuel.total_ticks)
        if total < 0:
            raise ValueError("Negative generator fuel energy")
        split_rf(total)
        current_rf = self.store_rf if virtual_rf is None else virtual_rf
        if ticks == 0 and self.store_rf_max - current_rf < total:
            self._set_reason(flags.DEACTIVE_FLAG_POWER_FULL, "能量缓冲不足")
            return False, 0
        ok, returned = self._merged_output(fuel.outputs)
        if not ok:
            self._set_reason(flags.DEACTIVE_FLAG_OUTPUT_FULL, "返还容器出口已满")
            return False, 0
        changes = {}
        for slot, count in fuel.consume_items.items():
            count = safe_int(count, 1)
            item = items.get(slot)
            if item is None or item.count < count:
                return False, 0
            remaining = item.copy()
            remaining.count -= count
            changes[slot] = remaining if remaining.count > 0 else None
        if fuel.outputs:
            changes[2] = returned
        if fuel.consume_fluid > self._fluid_amount():
            return False, 0
        if not self._apply_inventory(changes):
            self._set_reason(flags.DEACTIVE_FLAG_NO_INPUT, "容器暂不可写")
            return False, 0
        if fuel.consume_fluid:
            fluid = self.fluids[0]
            fluid.volume = max(0.0, fluid.volume - fuel.consume_fluid)
            if fluid.volume <= 0:
                fluid.fluid_id = None
            self._on_reduced_fluid(0, "minecraft:lava", fuel.consume_fluid, True)
        self._spend_pulse()
        self._set_reason(0, "运行中")
        self._blocked_ticks = 0
        if ticks == 0:
            if virtual_rf is None:
                self.store_rf = safe_int(current_rf + total, 0, self.store_rf_max)
            self._batch = None
            self._save_batch()
            return True, int(total)
        self._batch = {
            "schema": 1,
            "recipe_id": fuel.recipe_id,
            "total_ticks": ticks,
            "elapsed": 0.0,
            "_total_rf": int(total),
            "_accounted_rf": 0,
        }
        self._save_batch()
        return True, 0

    def _advance(self, duration, discard=False, save=True, virtual_rf=None):
        batch = self._batch
        total_ticks = batch["total_ticks"]
        elapsed = min(float(total_ticks), batch["elapsed"] + duration)
        total = batch.get("_total_rf")
        if total is None:
            total = join_rf(batch["total_rf"])
            batch["_total_rf"] = total
        target = total if elapsed >= total_ticks else int(total * (elapsed / total_ticks))
        accounted = batch.get("_accounted_rf")
        if accounted is None:
            accounted = join_rf(batch["accounted_rf"])
            batch["_accounted_rf"] = accounted
        target = max(accounted, min(total, target))
        energy = int(target - accounted)
        current_rf = self.store_rf if virtual_rf is None else virtual_rf
        if not discard and energy > self.store_rf_max - current_rf:
            return False, 0, 0.0
        used = elapsed - batch["elapsed"]
        if not discard and energy > 0 and virtual_rf is None:
            self.store_rf = safe_int(current_rf + energy, 0, self.store_rf_max)
        batch["elapsed"] = elapsed
        batch["_accounted_rf"] = target
        self._progress = elapsed / total_ticks
        if elapsed >= total_ticks:
            self._batch = None
            save = True
        if save:
            self._save_batch()
        return True, 0 if discard else energy, used

    def _on_slow_tick(self, elapsed_ticks=1):
        elapsed_ticks = max(1, int(elapsed_ticks))
        self._local_tick += elapsed_ticks
        self._settle_strength()
        self._capture_owner()
        if not self._redstone_allows():
            self._set_reason(FLAG_REDSTONE, "红石控制暂停")
            self._end_tick(0, False, elapsed_ticks)
            return
        speed = float(self.reduce_ticks)
        transfer_budget = int(self.transfer_limit * speed * elapsed_ticks)
        start_rf = self.store_rf
        virtual_rf = start_rf
        pushed = 0
        if self._input_dirty and self.key == "generator_lava":
            self._load_lava_bucket()
        # External deactivation flags remain authoritative.
        if self.deactive_flags & ~(
            flags.DEACTIVE_FLAG_NO_INPUT | flags.DEACTIVE_FLAG_OUTPUT_FULL |
            flags.DEACTIVE_FLAG_POWER_FULL | FLAG_REDSTONE
        ):
            if virtual_rf > 0 and transfer_budget > 0:
                if self._push_output(transfer_budget) > 0:
                    self._input_dirty = True
            self._end_tick(0, False, elapsed_ticks)
            return
        if self._batch is None and not self._input_dirty:
            if virtual_rf > 0 and transfer_budget > 0:
                if self._push_output(transfer_budget) > 0:
                    self._input_dirty = True
            self._end_tick(0, False, elapsed_ticks)
            return
        remaining = speed * elapsed_ticks + self._carry
        self._carry = 0.0
        generated = 0
        processing = False
        worked = False
        while remaining > 0:
            if self._batch is None:
                # Starting a batch costs one full virtual work tick. Carry a
                # fractional remainder instead of over-consuming zero-tick fuel.
                if remaining < 1.0:
                    self._carry = remaining
                    break
                ok, instantaneous = self._start_batch(virtual_rf=virtual_rf)
                if not ok and pushed == 0 and virtual_rf > 0 and transfer_budget > 0 and self.HasDeactiveFlag(flags.DEACTIVE_FLAG_POWER_FULL):
                    to_push = min(virtual_rf, transfer_budget)
                    _, rem = self._output_nearby(int(to_push))
                    pushed = int(to_push - rem)
                    virtual_rf -= pushed
                    if pushed > 0:
                        ok, instantaneous = self._start_batch(virtual_rf=virtual_rf)
                if not ok:
                    self._input_dirty = False
                    break
                processing = True
                if instantaneous > 0:
                    virtual_rf += instantaneous
                    generated += instantaneous
                remaining -= 1.0
            else:
                batch_left = self._batch["total_ticks"] - self._batch["elapsed"]
                used = min(remaining, batch_left)
                ok, energy, advanced = self._advance(used, save=False, virtual_rf=virtual_rf)
                if not ok and pushed == 0 and virtual_rf > 0 and transfer_budget > 0:
                    to_push = min(virtual_rf, transfer_budget)
                    _, rem = self._output_nearby(int(to_push))
                    pushed = int(to_push - rem)
                    virtual_rf -= pushed
                    if pushed > 0:
                        ok, energy, advanced = self._advance(used, save=False, virtual_rf=virtual_rf)
                if not ok and used > speed:
                    # Partial window may still fit into the remaining buffer.
                    ok, energy, advanced = self._advance(min(speed, batch_left), save=False, virtual_rf=virtual_rf)
                if not ok:
                    self._set_reason(flags.DEACTIVE_FLAG_POWER_FULL, "能量缓冲已满")
                    # Source ROLLBACK_INTERVAL: one tick of paid fuel is lost
                    # every twenty blocked ticks, without producing RF.
                    self._blocked_ticks += max(1, int(round(remaining / speed)))
                    lost = self._blocked_ticks // 20
                    if lost > 0:
                        self._blocked_ticks %= 20
                        self._advance(min(float(lost), self._batch["total_ticks"] - self._batch["elapsed"]), discard=True, virtual_rf=virtual_rf)
                    break
                self._blocked_ticks = 0
                self._set_reason(0, "运行中")
                processing = True
                worked = worked or advanced > 0
                if energy > 0:
                    virtual_rf += energy
                    generated += energy
                remaining -= advanced
                if advanced <= 0:
                    break
        if virtual_rf > 0 and pushed < transfer_budget:
            to_push = min(virtual_rf, transfer_budget - pushed)
            _, rem = self._output_nearby(int(to_push))
            delta = int(to_push - rem)
            pushed += delta
            virtual_rf -= delta
        if pushed > 0:
            self._input_dirty = True
        if virtual_rf != start_rf:
            self.store_rf = safe_int(virtual_rf, 0, self.store_rf_max)
        self._batch_sync_ticks += elapsed_ticks
        if self._batch is not None and self._batch_sync_ticks >= BATCH_SYNC_TICKS:
            self._save_batch()
        else:
            self._set_bdata("stge:start_credit", self._carry)
        if worked:
            effects.on_generator_work(self, speed, elapsed_ticks)
        power_rate = int(round(generated / float(elapsed_ticks))) if generated > 0 else 0
        self._end_tick(power_rate, processing, elapsed_ticks)


def initialize():
    global _initialized
    if _initialized:
        return
    for key in GENERATOR_KEYS:
        spec = SPECS[key]
        fluid = bool(spec.fluid)
        attributes = {
            "__module__": __name__,
            "key": key,
            "block_name": spec.id,
            "store_rf_max": spec.capacity,
            "transfer_limit": spec.transfer_limit,
            "item_input_slots": tuple(spec.input_slots),
            "fluid_input_slots": (0,) if fluid else (),
            "fluid_io_mode": (0, 0, 0, 0, 0, 0) if fluid else (2, 2, 2, 2, 2, 2),
            "fluid_slot_max_volumes": {0: 4000} if fluid else {},
        }
        machine_cls = type("STGE_" + key, (FuelGenerator,), attributes)
        _host.RegisterMachine(machine_cls)
        CLASSES[key] = machine_cls
    _initialized = True
