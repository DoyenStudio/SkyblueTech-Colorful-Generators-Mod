# coding=utf-8
"""Shared layout metadata, formatting and animation helpers for MiniJEI & MEI."""

ENERGY_SEGMENTS = 17

_ARCHETYPES = {
    "item": {
        "inputs": (("item", 0),),
        "outputs": (),
        "compact_stats": False,
    },
    "fluid": {
        "inputs": (("fluid", 0),),
        "outputs": (),
        "compact_stats": False,
    },
    "fluid_item": {
        "inputs": (("fluid", 0), ("item", 0)),
        "outputs": (),
        "compact_stats": True,
    },
    "item_out": {
        "inputs": (("item", 0),),
        "outputs": (("item", 2),),
        "compact_stats": True,
    },
    "dual_out": {
        "inputs": (("item", 0), ("item", 1)),
        "outputs": (("item", 2),),
        "compact_stats": True,
    },
}

_MACHINE_SPECS = {
    "generator_survival": (
        "item", True,
        "§7低功率高总产能，单份燃料燃烧时间极长",
    ),
    "generator_furnace": (
        "item", True,
        "§7常规固体燃料发电",
    ),
    "generator_culinary": (
        "item", False,
        "§7按食物饱食度与饱和度计能，汤类不返碗",
    ),
    "generator_potion": (
        "item_out", False,
        "§7按酿造步数递增产能，返还玻璃瓶",
    ),
    "generator_tnt": (
        "item", False,
        "§c警告：运行时附近随机引发无损爆炸",
    ),
    "generator_lava": (
        "fluid", True,
        "§7每次消耗 50 mB 熔岩，支持管道或持桶注入",
    ),
    "generator_pink": (
        "item", False,
        "§7接受粉红染色材料、粉红染料与粉红郁金香",
    ),
    "generator_netherstar": (
        "item", False,
        "§5警告：运行时向周边 5 格施加凋零效果",
    ),
    "generator_ender": (
        "item", False,
        "§7末影珍珠 40 RF/t，末影之眼 80 RF/t",
    ),
    "generator_redstone": (
        "fluid_item", True,
        "§7每次消耗 1 个红石粉与 50 mB 熔岩",
    ),
    "generator_overclock": (
        "item", False,
        "§b4,000 RF/t 极速爆发；短燃燃料 0 tick 瞬发",
    ),
    "generator_dragonsbreath": (
        "item_out", False,
        "§d返还玻璃瓶；非和平模式有概率生成末影螨",
    ),
    "generator_ice": (
        "item", False,
        "§b效果：运行时随机在附近结冰与降雪",
    ),
    "generator_death": (
        "item", False,
        "§4警告：运行时靠近 1 格施加 60 秒厄运（喝奶可解）",
    ),
    "generator_enchant": (
        "item", False,
        "§7消耗整件附魔物品或附魔书，按稀有度与等级计能",
    ),
    "generator_slime": (
        "dual_out", False,
        "§7每次消耗 4 个黏液球与 1 桶牛奶，返还空桶",
    ),
}

GENERATOR_LAYOUTS = {}
for _key, (_archetype, _flame, _note) in _MACHINE_SPECS.items():
    _base = _ARCHETYPES[_archetype]
    GENERATOR_LAYOUTS[_key] = {
        "archetype": _archetype,
        "inputs": _base["inputs"],
        "outputs": _base["outputs"],
        "compact_stats": _base["compact_stats"],
        "flame": _flame,
        "note": _note,
    }
del _key, _archetype, _flame, _note, _base


def layout_for(key):
    return GENERATOR_LAYOUTS.get(key, GENERATOR_LAYOUTS["generator_furnace"])


def format_int(value):
    return "{:,}".format(int(round(float(value))))


def _trim_decimal(value, places):
    return ("{:.%df}" % places).format(value).rstrip("0").rstrip(".")


def format_compact_rf(total, compact=False):
    total = int(total)
    if total >= 1000000:
        return _trim_decimal(total / 1000000.0, 2) + "M RF"
    if total >= 100000 or (compact and total >= 10000):
        return _trim_decimal(total / 1000.0, 1) + "k RF"
    return format_int(total) + " RF"


def format_rate(total, ticks):
    if ticks <= 0:
        return "瞬发"
    rate = float(total) / float(ticks)
    if abs(rate - round(rate)) < 1e-6:
        return format_int(rate) + " RF/t"
    return _trim_decimal(rate, 1) + " RF/t"


def format_duration(ticks):
    if ticks <= 0:
        return "0 tick"
    seconds = float(ticks) / 20.0
    if seconds >= 100.0:
        return "%ds" % int(round(seconds))
    return _trim_decimal(seconds, 2) + "s"


def stat_texts(key, total, ticks):
    compact = layout_for(key)["compact_stats"]
    return (
        format_rate(total, ticks),
        format_compact_rf(total, compact=compact),
        format_duration(ticks),
    )


def power_hover_text(key, total, ticks):
    _ = key
    lines = ["§e发电输出"]
    if ticks > 0:
        lines.append("§7功率： §f" + format_rate(total, ticks))
    else:
        lines.append("§7功率： §f瞬发输出（0 tick）")
    lines.append("§7总产能： §f%s RF" % format_int(total))
    if ticks > 0:
        lines.append("§7耗时： §f%s（%d tick）" % (format_duration(ticks), int(ticks)))
    else:
        lines.append("§7耗时： §f0 tick（按启动刻结算）")
    return "\n".join(lines)


def progress_hover_text(key, ticks):
    lines = []
    if ticks > 0:
        lines.append("§7耗时： §f%s（%d tick）" % (format_duration(ticks), int(ticks)))
    else:
        lines.append("§7耗时： §f瞬发（0 tick）")
    note = layout_for(key).get("note")
    if note:
        lines.append(note)
    return "\n".join(lines)


def quantize_energy(level, segments=ENERGY_SEGMENTS):
    level = max(0.0, min(1.0, float(level)))
    if segments <= 0:
        return level
    count = int(level * segments + 0.5)
    if level > 0.0 and count == 0:
        count = 1
    return 3.0 * count / (3 * segments + 1)


def anim_period(ticks):
    if ticks <= 1:
        return None
    return max(6, min(60, int(ticks) // 4))
