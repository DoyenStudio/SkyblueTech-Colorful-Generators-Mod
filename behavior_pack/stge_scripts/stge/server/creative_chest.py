# coding=utf-8
"""Creative-only template configuration with a replenished native output slot."""
from copy import deepcopy

import mod.server.extraServerApi as server_api
from stge_scripts.tooldelta.srv import CF, LEVEL_ID
from stge_scripts.stge.common.bridge import require_module
from stge_scripts.stge.common.state import INTEGER_TYPES, STRING_TYPES

_host = require_module("server.export.machinery")
_events = require_module("tooldelta.events.server")
Item = require_module("tooldelta.define").Item
CREATIVE = server_api.GetMinecraftEnum().GameType.Creative
TEMPLATE_KEY = "stge:creative_template"
_initialized = False


def full_stack(item):
    """Copy all item metadata, including nested userData, at its own stack cap."""
    if item is None or item.id in ("", "minecraft:air") or item.count <= 0:
        return None
    result = Item.from_dict(deepcopy(item.marshal()))
    result.count = int(result.GetBasicInfo().maxStackSize)
    return result if result.count > 0 else None


def _record(item):
    if item is None or item.id in ("", "minecraft:air") or item.count <= 0:
        return {}
    # Optional absent fields need not be persisted in native BlockEntityData.
    return dict((key, value) for key, value in item.marshal().items()
                if value is not None)


def _encode(value):
    # BlockEntityData rejects tuples, long and heterogeneous lists. Encode each
    # node as a compound so native lists stay homogeneous and item NBT retains
    # tuple/list shape, 64-bit integers and double precision through save/load.
    if isinstance(value, dict):
        # NBT readers treat __type__/__value__ keys specially. Store original
        # keys as values so an item's typed userData cannot be decoded as ours.
        return {"kind": "dict", "value": [
            {"key": key, "node": _encode(value[key])} for key in sorted(value)]}
    if isinstance(value, (tuple, list)):
        return {"kind": "tuple" if isinstance(value, tuple) else "list",
                "value": [_encode(child) for child in value]}
    if value is None:
        return {"kind": "none"}
    if isinstance(value, bool):
        return {"kind": "bool", "value": value}
    if isinstance(value, INTEGER_TYPES):
        return {"kind": "int", "value": str(value)}
    if isinstance(value, float):
        return {"kind": "float", "value": repr(value)}
    if isinstance(value, STRING_TYPES):
        return {"kind": "str", "value": value}
    raise ValueError("Unsupported creative chest item field: " + type(value).__name__)


def _decode(node):
    kind = node["kind"]
    value = node.get("value")
    if kind == "dict":
        return dict((entry["key"], _decode(entry["node"])) for entry in value)
    if kind in ("tuple", "list"):
        children = [_decode(child) for child in value]
        return tuple(children) if kind == "tuple" else children
    if kind == "none":
        return None
    if kind == "bool":
        return bool(value)
    if kind == "int":
        return int(value)
    if kind == "float":
        return float(value)
    if kind == "str":
        return value
    raise ValueError("Invalid creative chest item field kind: " + str(kind))


def save_template(item):
    return {"schema": 1, "item": _encode(_record(item))} if item is not None else {}


def load_template(record):
    if not record:
        return None
    if record.get("schema") != 1:
        raise ValueError("Invalid creative chest template schema")
    return full_stack(Item.from_dict(_decode(record["item"])))


class CreativeChest(_host.ItemContainer, _host.GUIControl):
    block_name = "stge:creative_chest"
    use_global_tick = True
    is_non_energy_machine = True
    energy_io_mode = (2, 2, 2, 2, 2, 2)
    item_input_slots = ()
    item_output_slots = (1,)
    bound_ui = None

    def __init__(self, dim, x, y, z, block_entity_data):
        super(CreativeChest, self).__init__(dim, x, y, z, block_entity_data)
        self._loaded = True
        self._refreshing = False
        self._config_pending = False
        self._dirty_slots = set((0, 1))
        self._has_template = None
        saved = self.bdata[TEMPLATE_KEY]
        self._template = load_template(saved)
        self._template_ref = self._template
        self._template_record = _record(self._template)
        self.handler.SubscribeOnTicking(self._on_tick)
        self.handler.SubscribeOnSlotUpdate(self._on_slot_update)
        self.handler.SubscribeOnCustomCotainerPutItem(self._on_put)
        self.handler.SubscribeOnDestroy(self._on_destroy)
        self.handler.SubscribeOnUnload(self._on_unload)
        self._refresh((0, 1))
        self._dirty_slots.clear()

    def IsValidInput(self, slot, item):
        # Native player edits are checked separately; pipes have no input slots.
        return slot == 0

    def _on_put(self, event):
        if event.collectionIndex != 0 or not self._can_configure(event.playerId):
            event.cancel()
            if event.collectionIndex == 0:
                self._config_pending = False
            if event.collectionIndex in (0, 1):
                self._dirty_slots.add(event.collectionIndex)
            return
        self._config_pending = True
        self._dirty_slots.update((0, 1))

    def _can_configure(self, player_id):
        return CF.CreateGame(LEVEL_ID).GetPlayerGameType(player_id) == CREATIVE

    def _accept_configuration(self):
        # Native moves can emit put/add/remove in any order. Read the settled
        # slot once instead of interpreting individual pre-operation payloads.
        self._config_pending = False
        template = full_stack(self.GetSlotItem(0, get_user_data=True))
        record = save_template(template)
        if self.bdata[TEMPLATE_KEY] != record:
            self.bdata[TEMPLATE_KEY] = record
        self._template = template
        self._template_ref = template
        self._template_record = _record(template)

    def _on_slot_update(self, slot):
        if slot in (0, 1):
            self._dirty_slots.add(slot)

    def _on_tick(self):
        if not self._dirty_slots and not self._config_pending:
            return
        slots = tuple(sorted(self._dirty_slots))
        self._dirty_slots.clear()
        self._refresh(slots or (0, 1))

    def _refresh(self, slots=None):
        if not self._loaded or self._refreshing:
            return
        self._refreshing = True
        try:
            if self._config_pending:
                self._accept_configuration()
                slots = (0, 1)
            elif slots is None:
                slots = (0, 1)
            if getattr(self, "_template_ref", None) is not self._template or not hasattr(self, "_template_record"):
                self._template_ref = self._template
                self._template_record = _record(self._template)
            expected = self._template_record
            for slot in slots:
                actual = self.GetSlotItem(slot, get_user_data=True)
                if _record(actual) != expected:
                    # Avoid SetSlotItemCount: the host documents a custom
                    # container bug. Each slot receives an independent deep copy.
                    self.SetSlotItem(slot, full_stack(self._template))
            has_template = self._template is not None
            if getattr(self, "_has_template", None) != has_template:
                self._has_template = has_template
                if self.bdata["stge:creative_has_template"] != has_template:
                    self.bdata["stge:creative_has_template"] = has_template
        finally:
            self._refreshing = False

    def DropAllItems(self):
        # These stacks are a template and a virtual supply, not stored goods.
        pass

    def _on_destroy(self):
        self._loaded = False
        self._config_pending = False
        self._dirty_slots.clear()
        self._template = None
        self._template_ref = None
        self._template_record = {}
        self.bdata[TEMPLATE_KEY] = {}
        self.SetSlotItem(0, None)
        self.SetSlotItem(1, None)

    def _on_unload(self):
        self._loaded = False
        self._config_pending = False
        self._dirty_slots.clear()


def _event_machine(event):
    if event.collectionType != "netease_container":
        return None
    dim = CF.CreateDimension(event.playerId).GetEntityDimensionId()
    machine = _host.GetLoadedMachine(dim, event.x, event.y, event.z)
    return machine if isinstance(machine, CreativeChest) else None


@_events.PlayerTryRemoveCustomContainerItemServerEvent.Listen()
def on_remove(event):
    machine = _event_machine(event)
    if machine is not None and event.collectionIndex == 0:
        # The engine has no server-side cancel for this event. The client blocks
        # survival clicks; an unauthorized native change is restored from bdata.
        machine._config_pending = bool(machine._can_configure(event.playerId))
        machine._dirty_slots.update((0, 1))


def initialize():
    global _initialized
    if not _initialized:
        _host.RegisterMachine(CreativeChest)
        _initialized = True
