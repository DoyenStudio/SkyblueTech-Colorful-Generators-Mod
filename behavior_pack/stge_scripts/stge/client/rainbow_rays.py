# coding=utf-8
"""One local ray mesh per loaded, generating rainbow block."""
from mod.client.extraClientApi import GetLocalPlayerId
from stge_scripts.tooldelta.cli import CF, LEVEL_ID
from stge_scripts.tooldelta.events.client.block import (
    ModBlockEntityLoadedClientEvent, ModBlockEntityRemoveClientEvent,
)
from stge_scripts.tooldelta.events.client.world import DimensionChangeClientEvent
from stge_scripts.tooldelta.general import ClientInitCallback, ClientUninitCallback
from stge_scripts.tooldelta.internal import GetClient
from stge_scripts.tooldelta.utils.nbt import GetValueWithDefault
from stge_scripts.tooldelta.utils.timer import Repeat

_loaded = set()
_rays = {}


def _remove(key):
    entity = _rays.pop(key, None)
    if entity is not None:
        GetClient().DestroyClientEntity(entity)


@ModBlockEntityLoadedClientEvent.Listen()
def on_loaded(event):
    if event.blockName == "stge:rainbow_generator":
        _loaded.add((event.dimensionId, event.posX, event.posY, event.posZ))


def _update(key, game, block_info):
    pos = key[1:]
    block = block_info.GetBlockEntityData(pos) or {}
    if GetValueWithDefault(block.get("exData", {}), "stge:power", 0) <= 0:
        _remove(key)
        return
    if key in _rays:
        return
    center = tuple(coord + 0.5 for coord in pos)
    entity = GetClient().CreateClientEntityByTypeStr("stge:rainbow_rays", center, (0, 0))
    if not entity:
        return
    x, y, z = pos
    seed = float((425 + x + 31 * (y + 31 * z)) % 65521)
    if not CF.CreateActorRender(entity).SetEntityExtraUniforms(1, (seed, 0.0, 0.0, 0.0)):
        GetClient().DestroyClientEntity(entity)
        return
    CF.CreateModel(entity).SetEntityShadowShow(False)
    _rays[key] = entity


@ClientInitCallback()
@Repeat(0.1)
def update_rays():
    if not _loaded:
        return
    game = CF.CreateGame(GetLocalPlayerId())
    dim = game.GetCurrentDimension()
    block_info = CF.CreateBlockInfo(LEVEL_ID)
    for key in tuple(_loaded):
        if key[0] == dim:
            _update(key, game, block_info)


@ModBlockEntityRemoveClientEvent.Listen()
def on_removed(event):
    if event.blockName == "stge:rainbow_generator":
        key = (event.dimensionId, event.posX, event.posY, event.posZ)
        _loaded.discard(key)
        _remove(key)


@DimensionChangeClientEvent.Listen()
def on_dimension_change(event):
    if event.playerId == GetLocalPlayerId():
        for key in tuple(_loaded):
            if key[0] == event.fromDimensionId:
                _loaded.discard(key)
                _remove(key)


@ClientUninitCallback()
def on_exit():
    _loaded.clear()
    for key in list(_rays):
        _remove(key)
