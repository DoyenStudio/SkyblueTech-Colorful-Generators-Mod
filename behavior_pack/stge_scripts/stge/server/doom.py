# coding=utf-8
"""Doom countdown, including crash-safe temporary creative-mode changes."""
import mod.server.extraServerApi as server_api
from stge_scripts.tooldelta.srv import CF, LEVEL_ID
from stge_scripts.tooldelta.events.basic import ServerEvent
from stge_scripts.tooldelta.events.server.world import OnSimTickServerEvent
from stge_scripts.stge.common.bridge import require_module

ExecLater = require_module("tooldelta.utils.timer").ExecLater

DOOM = "stge:doom"
K_RESTORE = "stge:doom_mode_restore"
_GAME_TYPE = server_api.GetMinecraftEnum().GameType
_tracked = set()
_ready = set()
_pending = {}
_initialized = False


class _EngineEvent(ServerEvent):
    def __init__(self, data):
        self.data = data

    @classmethod
    def unmarshal(cls, data):
        return cls(data)

    def marshal(self):
        return self.data


class AddEffectServerEvent(_EngineEvent):
    name = "AddEffectServerEvent"


class RefreshEffectServerEvent(_EngineEvent):
    name = "RefreshEffectServerEvent"


class RemoveEffectServerEvent(_EngineEvent):
    name = "RemoveEffectServerEvent"


class PlayerEatFoodServerEvent(_EngineEvent):
    name = "PlayerEatFoodServerEvent"


class PlayerDieEvent(_EngineEvent):
    name = "PlayerDieEvent"


class PlayerRespawnFinishServerEvent(_EngineEvent):
    name = "PlayerRespawnFinishServerEvent"


class GameTypeChangedServerEvent(_EngineEvent):
    name = "GameTypeChangedServerEvent"


class DelServerPlayerEvent(_EngineEvent):
    name = "DelServerPlayerEvent"


def _effect(player_id):
    for effect in CF.CreateEffect(player_id).GetAllEffects() or []:
        if effect.get("effectName") == DOOM:
            return effect
    return None


def apply_to(player_id):
    # A running generator never refreshes an already active countdown.
    if player_id in _pending or _restore_record(player_id) is not None:
        return
    if _effect(player_id) is not None:
        _tracked.add(player_id)
        return
    if CF.CreateEffect(player_id).AddEffectToEntity(DOOM, 60, 0, True):
        _tracked.add(player_id)


def _restore_record(player_id):
    record = CF.CreateExtraData(player_id).GetExtraData(K_RESTORE)
    if (
        isinstance(record, dict)
        and record.get("pending") is True
        and record.get("original_mode") == _GAME_TYPE.Creative
    ):
        return record
    return None


def _restore_mode(player_id, attempt=0):
    # This path only restores a stored mode. It never resumes an old kill.
    if player_id not in server_api.GetPlayerList() or _restore_record(player_id) is None:
        return
    pending = _pending.get(player_id)
    if pending is None:
        pending = {"stage": "restoring", "attempts": 0}
        _pending[player_id] = pending
    pending["stage"] = "restoring"
    CF.CreateEffect(player_id).RemoveEffectFromEntity(DOOM)
    _tracked.discard(player_id)
    if CF.CreateGame(LEVEL_ID).GetPlayerGameType(player_id) == _GAME_TYPE.Creative:
        if CF.CreateExtraData(player_id).SetExtraData(K_RESTORE, None, True):
            _pending.pop(player_id, None)
        else:
            print("[STGE] Doom restored creative mode; recovery-record cleanup failed: " + player_id)
        return
    if attempt >= 20:
        print("[STGE] Doom could not restore creative mode; recovery record retained: " + player_id)
        return
    CF.CreatePlayer(player_id).SetPlayerGameType(_GAME_TYPE.Creative)
    ExecLater(0, _restore_mode, player_id, attempt + 1)


def _loaded(player_id):
    _ready.add(player_id)
    _pending.pop(player_id, None)
    if _restore_record(player_id) is not None:
        _restore_mode(player_id)
    elif _effect(player_id) is not None:
        _tracked.add(player_id)


def _confirm_death(player_id, pending):
    # Only PlayerDieEvent is authoritative. Another mod may veto the kill even
    # when its native call returned True; never strand that player in survival.
    if _pending.get(player_id) is pending and pending["stage"] == "killing":
        print("[STGE] Doom death was not confirmed; restoring original mode: " + player_id)
        _restore_mode(player_id)

def _try_kill(player_id, pending):
    if _pending.get(player_id) is not pending or pending["stage"] != "switching":
        return
    if player_id not in server_api.GetPlayerList():
        return
    if CF.CreateGame(LEVEL_ID).GetPlayerGameType(player_id) != _GAME_TYPE.Survival:
        pending["attempts"] += 1
        if pending["attempts"] >= 20:
            print("[STGE] Doom survival-mode switch failed; restoring original mode: " + player_id)
            _restore_mode(player_id)
        else:
            ExecLater(0, _try_kill, player_id, pending)
        return
    # Set stage first: PlayerDieEvent may fire synchronously inside KillEntity.
    pending["stage"] = "killing"
    if not CF.CreateGame(LEVEL_ID).KillEntity(player_id):
        print("[STGE] Doom KillEntity failed; restoring original mode: " + player_id)
        _restore_mode(player_id)
    else:
        ExecLater(1.0, _confirm_death, player_id, pending)


def _finish(player_id):
    if player_id in _pending:
        return
    mode = CF.CreateGame(LEVEL_ID).GetPlayerGameType(player_id)
    if mode == _GAME_TYPE.Creative:
        # Never change a creative player's mode unless recovery is persisted.
        record = {"pending": True, "original_mode": int(_GAME_TYPE.Creative)}
        if not CF.CreateExtraData(player_id).SetExtraData(K_RESTORE, record, True):
            print("[STGE] Doom recovery record could not be saved; mode unchanged: " + player_id)
            return
        pending = {"stage": "switching", "attempts": 0}
        _pending[player_id] = pending
        _tracked.discard(player_id)
        CF.CreateEffect(player_id).RemoveEffectFromEntity(DOOM)
        if not CF.CreatePlayer(player_id).SetPlayerGameType(_GAME_TYPE.Survival):
            _restore_mode(player_id)
            return
        # Confirm through the engine readback as well as the change event.
        ExecLater(0, _try_kill, player_id, pending)
    else:
        _tracked.discard(player_id)
        CF.CreateEffect(player_id).RemoveEffectFromEntity(DOOM)
        if not CF.CreateGame(LEVEL_ID).KillEntity(player_id):
            print("[STGE] Doom KillEntity failed: " + player_id)


def _tick(_):
    for player_id in tuple(_tracked):
        if player_id not in _ready or (player_id not in _pending and _restore_record(player_id) is not None):
            continue
        effect = _effect(player_id)
        if effect is None:
            _tracked.discard(player_id)
            continue
        duration = effect.get("duration_f")
        if duration is None:
            # The target engine exposes duration_f; do not truncate an integer
            # second and incorrectly kill up to one second early.
            continue
        if 0 <= duration <= 0.2:
            _finish(player_id)


def _added(event):
    data = event.data
    if data.get("effectName") == DOOM:
        player_id = data.get("entityId")
        if player_id in server_api.GetPlayerList():
            _tracked.add(player_id)


def _refreshed(event):
    _added(event)


def _removed(event):
    if event.data.get("effectName") == DOOM:
        _tracked.discard(event.data.get("entityId"))


def _ate(event):
    data = event.data
    item = data.get("itemDict") or {}
    name = item.get("newItemName", item.get("itemName"))
    if name == "minecraft:milk_bucket":
        player_id = data["playerId"]
        CF.CreateEffect(player_id).RemoveEffectFromEntity(DOOM)
        _tracked.discard(player_id)


def _died(event):
    player_id = event.data["id"]
    _tracked.discard(player_id)
    pending = _pending.get(player_id)
    if pending is not None and pending["stage"] in ("switching", "killing"):
        pending["stage"] = "dead"


def _respawned(event):
    player_id = event.data["playerId"]
    if _restore_record(player_id) is not None:
        ExecLater(0, _restore_mode, player_id)


def _mode_changed(event):
    player_id = event.data.get("playerId")
    pending = _pending.get(player_id)
    if pending is None:
        return
    if pending["stage"] == "switching" and event.data["newGameType"] == _GAME_TYPE.Survival:
        ExecLater(0, _try_kill, player_id, pending)
    elif pending["stage"] == "restoring":
        ExecLater(0, _restore_mode, player_id)


def _left(event):
    player_id = event.data["id"]
    _ready.discard(player_id)
    _tracked.discard(player_id)
    # Recovery remains in player ExtraData. Rejoining restores without killing.
    _pending.pop(player_id, None)


def initialize():
    global _initialized
    if _initialized:
        return
    _initialized = True
    AddEffectServerEvent.Listen()(_added)
    RefreshEffectServerEvent.Listen()(_refreshed)
    RemoveEffectServerEvent.Listen()(_removed)
    PlayerEatFoodServerEvent.Listen()(_ate)
    PlayerDieEvent.Listen()(_died)
    PlayerRespawnFinishServerEvent.Listen()(_respawned)
    GameTypeChangedServerEvent.Listen()(_mode_changed)
    DelServerPlayerEvent.Listen()(_left)
    OnSimTickServerEvent.Listen()(_tick)
    loader = require_module("tooldelta.extensions.player_loader_utils")
    loader.AddPlayerCompletelyLoadedServerCallback(_loaded)
    # Scan already-present effects immediately, including hot-loaded worlds.
    for player_id in server_api.GetPlayerList():
        if _effect(player_id) is not None:
            _tracked.add(player_id)
    for player_id in tuple(loader.loaded_players):
        _loaded(player_id)
