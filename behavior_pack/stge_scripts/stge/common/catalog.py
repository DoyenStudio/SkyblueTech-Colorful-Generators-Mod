# coding=utf-8
"""Extra Utilities 2 generator identities and original buffer/transfer limits.

RF rates and recipe durations in this add-on use Java's 20 game ticks/second.
The target ServerBlockEntityTickEvent also runs at 20 ticks/second.
"""


class MachineSpec(object):
    def __init__(self, key, name, capacity, transfer_limit,
                 input_slots=(0,), output_slot=2, upgrade_slot=3, fluid=False):
        self.key = key
        self.id = "stge:" + key
        self.name = name
        self.capacity = capacity
        self.transfer_limit = transfer_limit
        self.input_slots = tuple(input_slots)
        self.output_slot = output_slot
        self.upgrade_slot = upgrade_slot
        self.fluid = fluid


GENERATOR_KEYS = (
    "generator_survival", "generator_furnace", "generator_culinary",
    "generator_potion", "generator_tnt", "generator_lava", "generator_pink",
    "generator_netherstar", "generator_ender", "generator_redstone",
    "generator_overclock", "generator_dragonsbreath", "generator_ice",
    "generator_death", "generator_enchant", "generator_slime",
)

SPECS = {}
for _spec in (
    MachineSpec("generator_survival", "生存者发电机", 10000, 1000),
    MachineSpec("generator_furnace", "熔炉发电机", 10000, 1000),
    MachineSpec("generator_culinary", "厨用发电机", 100000, 8000),
    MachineSpec("generator_potion", "药水发电机", 100000, 1000),
    MachineSpec("generator_tnt", "TNT发电机", 100000, 1000),
    # Slot 0 accepts buckets in the server's fluid-container adapter.
    MachineSpec("generator_lava", "熔岩发电机", 100000, 1000, fluid=True),
    MachineSpec("generator_pink", "粉红发电机", 100000, 100),
    MachineSpec("generator_netherstar", "下界之星发电机", 400000, 400000),
    MachineSpec("generator_ender", "末影发电机", 100000, 4000),
    MachineSpec("generator_redstone", "高热红石发电机", 100000, 1600, fluid=True),
    MachineSpec("generator_overclock", "超频发电机", 1000000, 1000000),
    MachineSpec("generator_dragonsbreath", "龙息发电机", 1000000, 8000),
    MachineSpec("generator_ice", "霜冻发电机", 100000, 1000),
    MachineSpec("generator_death", "不死发电机", 100000, 1000),
    MachineSpec("generator_enchant", "祛魔发电机", 100000, 1000),
    MachineSpec("generator_slime", "史莱姆发电机", 100000, 1000,
                input_slots=(0, 1)),
    MachineSpec("rainbow_generator", "彩虹发电机", 125000000, 125000000,
                input_slots=(), output_slot=None, upgrade_slot=None),
    MachineSpec("rainbow_generator_top", "彩虹发电机（上半部分）", 0, 0,
                input_slots=(), output_slot=None, upgrade_slot=None),
    MachineSpec("rainbow_generator_bottom", "彩虹发电机（下半部分）", 0, 0,
                input_slots=(), output_slot=None, upgrade_slot=None),
):
    SPECS[_spec.key] = _spec
del _spec

FLUID_CAPACITY = 4000
RAINBOW_RF_PER_TICK = 25000000