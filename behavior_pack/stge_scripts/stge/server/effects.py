# coding=utf-8
"""EU2 working effects; called once after a generator actually produces RF."""
import math
import random

import mod.server.extraServerApi as server_api
from stge_scripts.tooldelta.srv import CF, LEVEL_ID
from stge_scripts.tooldelta.internal import GetServer
from stge_scripts.stge.common.effect_events import GeneratorParticles
from . import doom

BLAST_ENTITY = "stge:generator_blast"
DRAGON_ENDERMITE = "stge:dragon_endermite"
_ENDERMITES = frozenset(("minecraft:endermite", DRAGON_ENDERMITE))
_ENUM = server_api.GetMinecraftEnum()


def initialize():
    doom.initialize()


def _entities(machine, radius):
    return CF.CreateGame(LEVEL_ID).GetEntitiesInSquareArea(
        None,
        (machine.x - radius, machine.y - radius, machine.z - radius),
        (machine.x + 1 + radius, machine.y + 1 + radius, machine.z + 1 + radius),
        machine.dim,
    ) or []


def _visual(machine, kind, points):
    center = (machine.x + 0.5, machine.y + 0.5, machine.z + 0.5)
    viewers = []
    for player_id in server_api.GetPlayerList():
        if CF.CreateDimension(player_id).GetEntityDimensionId() != machine.dim:
            continue
        pos = CF.CreatePos(player_id).GetPos()
        if pos is not None and sum((pos[i] - center[i]) ** 2 for i in range(3)) <= 1024:
            viewers.append(player_id)
    if viewers:
        GeneratorParticles(machine.dim, kind, points).sendMulti(viewers)


def _range_visual(machine, radius, kind, count, elapsed_ticks=1):
    previous = getattr(machine, "_stge_effect_visual_ticks", 0)
    ticks = previous + elapsed_ticks
    machine._stge_effect_visual_ticks = ticks
    if ticks // 4 == previous // 4:
        return
    points = []
    for _ in range(count):
        point = [
            machine.x - radius + random.random() * (2 * radius + 1),
            machine.y - radius + random.random() * (2 * radius + 1),
            machine.z - radius + random.random() * (2 * radius + 1),
        ]
        axis = random.randrange(3)
        point[axis] = machine.xyz[axis] + (-radius if random.randrange(2) else radius + 1)
        points.append(point)
    _visual(machine, kind, points)


def _empty_collision(block_info, pos, dim):
    # The engine's own TwoPersonEmoteControllerServer uses these exact min/max
    # zero vectors for empty collision. Never guess whether nonempty bounds are
    # local or world coordinates; conservative rejection is documented.
    collision = block_info.GetBlockCollision(pos, dim)
    if not isinstance(collision, dict):
        return False
    return (
        collision.get("min") in ([0, 0, 0], (0, 0, 0))
        and collision.get("max") in ([0, 0, 0], (0, 0, 0))
    )


def _trials(speed):
    # One native speed card means 1.5 original trials on average.
    return int(speed) + (1 if random.random() < speed - int(speed) else 0)


def _tnt(machine, speed):
    info = CF.CreateBlockInfo(LEVEL_ID)
    for _ in range(_trials(speed)):
        if random.randrange(41):
            continue
        for attempt in range(10):
            pos = tuple(machine.xyz[i] + 0.5 + random.gauss(0, 1.5) for i in range(3))
            block_pos = tuple(int(math.floor(v)) for v in pos)
            if attempt != 9 and block_pos == machine.xyz:
                continue
            # ModSDK exposes no explosion-resistance query. Empty collision is
            # the conservative replacement for the source's first five probes.
            if attempt < 5 and not _empty_collision(info, block_pos, machine.dim):
                continue
            GetServer().CreateEngineEntityByTypeStr(
                BLAST_ENTITY, pos, (0, 0), dimensionId=machine.dim,
            )
            return


def _netherstar(machine, speed, elapsed_ticks=1):
    players = set(server_api.GetPlayerList())
    amplifier = int(math.floor(math.sqrt(5 + speed))) - 1
    for entity_id in _entities(machine, 5):
        engine_type = CF.CreateEngineType(entity_id)
        if engine_type.GetEngineTypeStr() in _ENDERMITES:
            continue
        entity_type = engine_type.GetEngineType()
        if entity_id in players or (
            entity_type is not None and entity_type & _ENUM.EntityType.Mob == _ENUM.EntityType.Mob
        ):
            # The native binding accepts seconds; duration_f preserves 20.5 s.
            CF.CreateEffect(entity_id).AddEffectToEntity("wither", 20.5, amplifier, True)
    _range_visual(machine, 5, "netherstar", 8, elapsed_ticks)


def _clear_spawn(pos, dim):
    info = CF.CreateBlockInfo(LEVEL_ID)
    start = (pos[0] - 0.2, pos[1], pos[2] - 0.2)
    end = (pos[0] + 0.2, pos[1] + 0.3, pos[2] + 0.2)
    for x in range(int(math.floor(start[0])), int(math.floor(end[0])) + 1):
        for y in range(int(math.floor(start[1])), int(math.floor(end[1])) + 1):
            for z in range(int(math.floor(start[2])), int(math.floor(end[2])) + 1):
                block_pos = (x, y, z)
                block = info.GetBlockNew(block_pos, dim)
                if block is None or block.get("name") in (
                    "minecraft:water", "minecraft:flowing_water",
                    "minecraft:lava", "minecraft:flowing_lava",
                ) or not _empty_collision(info, block_pos, dim):
                    return False
    # The native query accepts integer corners. This broad phase rejects any
    # entity in the covered block volume instead of passing fractional tuples.
    query_start = tuple(int(math.floor(v)) for v in start)
    query_end = tuple(int(math.ceil(v)) for v in end)
    return not CF.CreateGame(LEVEL_ID).GetEntitiesInSquareArea(
        None, query_start, query_end, dim,
    )


def _dragon(machine, elapsed_ticks=1):
    if CF.CreateGame(LEVEL_ID).GetGameDiffculty() == _ENUM.GameDiffculty.Peaceful:
        return
    if random.randrange(1200) >= elapsed_ticks:
        return
    pos = tuple(machine.xyz[i] + 0.5 + random.gauss(0, 3) for i in range(3))
    if not _clear_spawn(pos, machine.dim):
        return
    entity_id = GetServer().CreateEngineEntityByTypeStr(
        DRAGON_ENDERMITE, pos, (0, random.uniform(-180, 180)), dimensionId=machine.dim,
    )
    if entity_id is None:
        return
    start = tuple(v + 0.5 for v in machine.xyz)
    # A short curved purple trail replaces the Java-only spline packet.
    control = tuple((start[i] + pos[i]) * 0.5 + random.uniform(-1, 1) for i in range(3))
    points = []
    for step in range(17):
        t = step / 16.0
        points.append([
            (1 - t) ** 2 * start[i] + 2 * (1 - t) * t * control[i] + t ** 2 * pos[i]
            for i in range(3)
        ])
    _visual(machine, "dragon", points)


def _freeze_candidate(machine):
    info = CF.CreateBlockInfo(LEVEL_ID)
    state_comp = CF.CreateBlockState(LEVEL_ID)
    for _ in range(40):
        while True:
            delta = tuple(random.randint(-9, 9) for _ in range(3))
            distance_sq = sum(v * v for v in delta)
            if distance_sq <= 81:
                break
        pos = tuple(machine.xyz[i] + delta[i] for i in range(3))
        block = info.GetBlockNew(pos, machine.dim)
        if block is None:
            continue
        name = block.get("name")
        if name == "minecraft:air":
            if info.MayPlace("minecraft:snow_layer", pos, _ENUM.Facing.Up, machine.dim):
                if info.SetBlockNew(pos, {"name": "minecraft:snow_layer", "aux": 0}, 0, machine.dim):
                    return
        elif name in ("minecraft:water", "minecraft:flowing_water"):
            states = state_comp.GetBlockStates(pos, machine.dim)
            if states is not None and states.get("liquid_depth") == 0:
                if info.SetBlockNew(pos, {"name": "minecraft:ice", "aux": 0}, 0, machine.dim):
                    return
        elif name == "minecraft:snow_layer":
            states = state_comp.GetBlockStates(pos, machine.dim)
            if states is None or "height" not in states:
                continue
            height = states["height"]
            layers = height + 1
            if height < 7 and (9 - math.sqrt(distance_sq)) * 1.25 > layers:
                states["height"] = height + 1
                if state_comp.SetBlockStates(pos, states, machine.dim):
                    return


def _ice(machine, speed):
    for _ in range(_trials(speed)):
        if random.randrange(1024) == 0:
            _freeze_candidate(machine)


def _death(machine, elapsed_ticks=1):
    players = set(server_api.GetPlayerList())
    for entity_id in _entities(machine, 1):
        if entity_id in players:
            doom.apply_to(entity_id)
    _range_visual(machine, 1, "death", 16, elapsed_ticks)


def on_generator_work(machine, speed, elapsed_ticks=1):
    key = machine.key
    if key == "generator_tnt":
        _tnt(machine, speed * elapsed_ticks)
    elif key == "generator_netherstar":
        _netherstar(machine, speed, elapsed_ticks)
    elif key == "generator_dragonsbreath":
        _dragon(machine, elapsed_ticks)
    elif key == "generator_ice":
        _ice(machine, speed * elapsed_ticks)
    elif key == "generator_death":
        _death(machine, elapsed_ticks)
