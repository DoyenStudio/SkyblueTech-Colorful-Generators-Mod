# coding=utf-8
import math
from mod.client.extraClientApi import GetLocalPlayerId
from stge_scripts.tooldelta.cli import CF, LEVEL_ID
from stge_scripts.tooldelta.events.client.world import OnScriptTickClient
from stge_scripts.stge.common.effect_events import GeneratorParticles

_initialized = False
_last_doom_second = None
_PARTICLES = {
    "netherstar": "stge:netherstar_aura",
    "death": "stge:death_aura",
    "dragon": "stge:dragon_trail",
}


def _particles(event):
    player_id = GetLocalPlayerId()
    if CF.CreateGame(player_id).GetCurrentDimension() != event.dimension:
        return
    name = _PARTICLES.get(event.kind)
    if name is None:
        return
    particle_system = CF.CreateParticleSystem(LEVEL_ID)
    for pos in event.points:
        particle_system.Create(name, tuple(pos))


def _countdown(_):
    global _last_doom_second
    for effect in CF.CreateEffect(GetLocalPlayerId()).GetAllEffects() or []:
        if effect.get("effectName") != "stge:doom":
            continue
        second = int(math.ceil(effect.get("duration_f", effect.get("duration", 0))))
        if second != _last_doom_second and second > 0 and (second <= 10 or second % 10 == 0):
            CF.CreateGame(LEVEL_ID).SetTipMessage("§4死神将在 %d 秒后降临。§r" % second)
        _last_doom_second = second
        return
    _last_doom_second = None


def initialize():
    global _initialized
    if _initialized:
        return
    _initialized = True
    GeneratorParticles.Listen()(_particles)
    OnScriptTickClient.Listen()(_countdown)
