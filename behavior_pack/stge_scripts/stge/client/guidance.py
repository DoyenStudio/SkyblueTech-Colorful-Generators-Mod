# coding=utf-8
"""SkyblueTech in-game guidebook entries for Generator Expansion."""
from stge_scripts.stge.common.bridge import require_module
from stge_scripts.stge.common.catalog import GENERATOR_KEYS
from stge_scripts.stge.common.fuel_recipes import FUEL_COLLECTIONS

_initialized = False

# Concise player-facing descriptions for all 16 regular generators, matching
# the tone and formatting of SkyblueTech's built-in guidebook.
_GENERATOR_PAGES = {
    "generator_survival": (
        '造价低廉的入门级燃烧发电机， 可燃烧<item id="minecraft:coal">煤炭、 '
        '木材等常见可燃物（不含熔岩桶）。\n\n'
        '虽然发电功率较低， 但<text color="§2" t="单份燃料燃烧时间极长、 总发电量远高于熔炉发电机">， '
        '非常适合前期省煤供能。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_furnace": (
        '常规固体燃料发电机， 可燃烧<item id="minecraft:coal">煤炭、 木炭、 '
        '木质物品等常见燃料（不含熔岩桶）， 输出功率适中。\n\n'
        '它同时也是制作大多数进阶发电机的<text color="§9" t="核心基础部件">。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_culinary": (
        '消耗各类<item id="minecraft:cooked_beef"><text color="§6" t="食物">进行发电， '
        '适合配合农场与牧场稳定供能。\n\n'
        '食物的饱食度与饱和度越高， 发电功率与总电量越可观； '
        '腐肉、 蜘蛛眼等带有负面效果的食物无法使用。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_potion": (
        '消耗<item id="minecraft:potion"><text color="§d" t="药水">发电， '
        '并在消耗后将<item id="minecraft:glass_bottle">玻璃瓶返还到输出槽。\n\n'
        '酿造步骤越复杂的药水产能越高； 相比普通药水， '
        '<text color="§5" t="喷溅型">与<text color="§5" t="滞留型">药水能提供更强的功率与总电量。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_tnt": (
        '消耗<item id="minecraft:tnt"><text color="§4" t="TNT">或'
        '<item id="minecraft:gunpowder">火药进行较高功率发电。\n\n'
        '<text color="§c" t="注意："> 运行期间会在周围随机引发小型爆炸。 '
        '爆炸不会破坏方块也不会起火， 但会对附近生物与玩家造成伤害， 放置时请留出安全距离。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_lava": (
        '消耗<item id="minecraft:lava_bucket"><text color="§4" t="熔岩">持续发电。\n\n'
        '可手持熔岩桶直接向机器装填， 也可通过<text color="§9" t="流体管道">自动输入熔岩。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_pink": (
        '消耗各类<item id="minecraft:pink_dye"><text color="§d" t="粉红色材料">发电， '
        '如粉红染料、 粉红羊毛、 粉红陶瓦、 粉红玻璃与粉红郁金香等。\n\n'
        '单件材料产能不高， 但原料易得， 也是启动彩虹发电机不可或缺的一环。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_netherstar": (
        '消耗<item id="minecraft:nether_star"><text color="§5" t="下界之星">进行'
        '极高功率与超大总电量的发电。\n\n'
        '<text color="§c" t="危险："> 工作时会持续使周围 5 格内的生物与玩家陷入'
        '<text color="§4" t="凋零">状态（末影螨除外）， 建议远离活动区并配合自动化供料。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_ender": (
        '消耗<item id="minecraft:ender_pearl"><text color="§3" t="末影珍珠">或'
        '<item id="minecraft:ender_eye"><text color="§3" t="末影之眼">发电。\n\n'
        '末影之眼不仅总发电量更高， 发电功率也是末影珍珠的两倍， 适合搭配小黑塔持续供能。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_redstone": (
        '同时消耗<item id="minecraft:redstone"><text color="§4" t="红石">与'
        '<item id="minecraft:lava_bucket"><text color="§6" t="熔岩">进行高功率发电， '
        '是熔岩发电机的进阶形态。\n\n'
        '红石放入物品槽， 熔岩可通过手持熔岩桶交互或<text color="§9" t="流体管道">注入。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_overclock": (
        '与熔炉发电机使用相同类型的固体燃料（不含熔岩桶）， '
        '但会以<text color="§c" t="极快的速度瞬间燃尽燃料">来换取极高的瞬时功率。\n\n'
        '单份燃料的总发电量远低于熔炉发电机， 适合在燃料充裕时追求爆发式供电。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_dragonsbreath": (
        '消耗<item id="minecraft:dragon_breath"><text color="§5" t="龙息">持续长时间发电， '
        '并在消耗后将<item id="minecraft:glass_bottle">玻璃瓶返还到输出槽。\n\n'
        '<text color="§c" t="注意："> 非和平难度下， 运行时偶尔会在附近生成'
        '<text color="§d" t="末影螨">， 请注意防护。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_ice": (
        '消耗<item id="minecraft:snowball"><text color="§3" t="雪球">、 雪块、 雪层、 '
        '<item id="minecraft:ice">冰或浮冰发电， 适合搭配刷雪机稳定供能。\n\n'
        '<text color="§3" t="环境效果："> 工作时会逐渐在周围降下积雪， 并将附近的水源冻结成冰。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_death": (
        '消耗<item id="minecraft:bone">骨头、 骨块、 '
        '<item id="minecraft:rotten_flesh">腐肉或'
        '<item id="minecraft:wither_skeleton_skull">凋灵骷髅头发电， '
        '适合消耗刷怪塔的产出。\n\n'
        '<text color="§c" t="危险："> 运行时紧贴机器站立会令玩家染上'
        '<text color="§4" t="厄运">状态， 倒计时结束将会致命； '
        '及时饮用<item id="minecraft:milk_bucket"><text color="§2" t="牛奶">可解除。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_enchant": (
        '消耗带有附魔的<item id="minecraft:enchanted_book"><text color="§5" t="附魔书">'
        '或各类附魔装备来产生红石能。\n\n'
        '附魔越稀有、 等级越高， 提供的总电量越多； '
        '发电会<text color="§c" t="消耗整件物品">， 不会保留原装备或书本。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
    "generator_slime": (
        '需要同时放入<item id="minecraft:slime_ball"><text color="§2" t="黏液球">与'
        '<item id="minecraft:milk_bucket">奶桶才能启动， 发电功率较高。\n\n'
        '每次消耗后会将<item id="minecraft:bucket">空桶返还到输出槽。\n\n'
        '点击<style color="§9"><link id="fuels" text="查看可用燃料"><style color="R">。'
    ),
}


def _open_fuels(key):
    collection = FUEL_COLLECTIONS.get(key)
    if collection is not None and len(collection) > 0:
        require_module("client.ui.recipe_checker").PushRecipeCheckerUI(collection)


def _open_recipe(item_id):
    require_module("client.ui.recipe_checker").CheckRecipe(item_id)


def _split_toc(pages_define, prefix, first_pages, sections):
    res = list(first_pages) if first_pages is not None else []
    for index, start in enumerate(range(0, len(sections), 9)):
        res.append(
            pages_define.TOCPage(
                list(sections[start : start + 9]),
                identifier="%s_%d" % (prefix, index + 1),
            )
        )
    return pages_define.PageGroup(prefix, res)


def _make_fuel_callback(key):
    return lambda _: _open_fuels(key)


def initialize():
    global _initialized
    if _initialized:
        return

    guidance = require_module("client.export.guidance")
    p = guidance.pages_define
    speed_card_id = require_module("common.export.machinery").Upgraders.BASIC_SPEED_UPGRADER

    basics_pages = p.PageGroup(
        "stge:basics",
        [
            p.TextPage(
                "基础说明",
                '本附属的 16 种常规发电机均可在界面中点击<text color="§9" t="配方按钮">查看可用燃料。\n\n'
                '常规发电机提供 1 个升级槽， 可放入 1 张<item id="%s">'
                '<style color="§9"><link id="speed_card" text="基础速度卡"><style color="R">'
                '来加快发电速度， 单份燃料的总发电量保持不变。\n\n'
                '所有发电机均支持<text color="§4" t="红石控制">， 可在“一直开启”、 “红石启动”、 '
                '“红石关闭”与“红石脉冲”四种模式间切换。' % speed_card_id,
                hyperlink_cbs={
                    "speed_card": lambda _: _open_recipe(speed_card_id),
                },
            ),
            p.TextPage(
                "运行提示",
                '部分发电机在工作时会触发<text color="§c" t="特殊环境效果或危险副作用">'
                '（如爆炸、 凋零、 厄运、 结冰或生成末影螨）， 建议布置前先查看对应页面。\n\n'
                '会返还<text color="§3" t="玻璃瓶">或<text color="§3" t="空桶">的发电机， '
                '当输出槽已满时会暂停消耗新燃料， 及时导出空容器即可持续运转。\n\n'
                '若机器能量已满， 继续待机仍会缓慢损耗正在燃烧的燃料， '
                '可配合<text color="§4" t="红石控制">或储能设备减少浪费。',
            ),
        ],
    )

    regular_sections = []
    for key in GENERATOR_KEYS:
        item_id = "stge:" + key
        page_group = p.PageGroup(
            "stge:" + key + "_description",
            [
                p.TextPage(
                    p.UnfinishedItemName(item_id),
                    _GENERATOR_PAGES[key],
                    hyperlink_cbs={"fuels": _make_fuel_callback(key)},
                ),
                p.MachineryWorkstationRecipePage(item_id),
            ],
        )
        regular_sections.append(
            p.TOCPageSection(item_id, 0, None, page_group)
        )

    regular_generators_toc = _split_toc(
        p,
        "stge:regular_generators_toc",
        [
            p.TextPage(
                "常规发电机",
                '本附属共包含 <text color="§c" t="16 种常规发电机">， '
                '涵盖基础燃烧、 食物、 药水、 流体、 附魔与稀有材料等多种发电方式。\n\n'
                '在目录中选择任意发电机， 可查看燃料说明、 注意事项与合成配方。',
            ),
        ],
        regular_sections,
    )

    rainbow_generator_pages = p.PageGroup(
        "stge:rainbow_generator_description",
        [
            p.TextPage(
                p.UnfinishedItemName("stge:rainbow_generator"),
                '彩虹发电机是本附属的<text color="§d" t="终极发电设备">， 自身无需燃料， '
                '运转时可释放高达 <text color="§5" t="25,000,000 RF/t"> 的惊人能量， 并绽放彩虹光束。\n\n'
                '启动条件： 你所放置的<text color="§c" t="全部 16 种常规发电机同时处于运转状态">'
                '（允许跨维度摆放， 只要所在区块保持加载即可）。\n\n'
                '打开界面可直观查看 16 种发电机的运行状态； 同时运转多台彩虹发电机时， '
                '每增加一台都需要额外配齐一整套 16 种常规发电机。',
            ),
            p.MachineryWorkstationRecipePage(
                "stge:rainbow_generator",
                extra_text='先在后续页面合成<text color="§d" t="上半部分">与'
                '<text color="§9" t="下半部分">， 再于机件加工台拼合。',
            ),
            p.MachineryWorkstationRecipePage(
                "stge:rainbow_generator_top",
                extra_text='彩虹发电机（上半部分）的合成配方。',
            ),
            p.MachineryWorkstationRecipePage(
                "stge:rainbow_generator_bottom",
                extra_text='彩虹发电机（下半部分）的合成配方。',
            ),
        ],
    )

    creative_chest_pages = p.PageGroup(
        "stge:creative_chest_description",
        [
            p.TextPage(
                p.UnfinishedItemName("stge:creative_chest"),
                '<text color="§c" t="本物品仅存于创造模式。">\n'
                '创造模式箱子可在测试发电产线时<text color="§2" t="无限供应指定物品">。\n\n'
                '在创造模式下将任意物品放入左侧模板槽， 右侧输出槽就会持续补满同种物品'
                '（保留附魔、 耐久与名称）， 也可直接通过漏斗或物品管道抽取。',
            ),
        ],
    )

    root_toc = p.PageGroup(
        "stge:guide",
        [
            p.TextPage(
                "彩虹能量",
                '《蔚蓝科技：彩虹能量》新增了从《ExU 2》中引入的 16 种各具特色的<text color="§c" t="彩虹色发电机">， '
                '以及汇聚全部发电力的终极设备——<text color="§d" t="彩虹发电机">。\n\n'
                '所有发电机均可在<text color="§9" t="机件加工台">（或电动机件加工台）中制作， '
                '产生的<text color="§c" t="红石能">可直接通过线缆或紧邻方式向机器供能。\n\n'
            ),
            p.MainTOCPage(
                [
                    p.MainTOCPageSection(
                        "minecraft:redstone", 0, "基础说明", basics_pages
                    ),
                    p.MainTOCPageSection(
                        "stge:generator_furnace", 0, "常规发电机", regular_generators_toc
                    ),
                    p.MainTOCPageSection(
                        "stge:rainbow_generator", 0, "彩虹发电机", rainbow_generator_pages
                    ),
                    p.MainTOCPageSection(
                        "stge:creative_chest", 0, "创造箱子", creative_chest_pages
                    ),
                ],
                identifier="stge:guide_main_toc",
            ),
        ],
    )

    guidance.AddAddition(
        p.MainTOCPageSection("stge:rainbow_generator", 0, "彩虹能量", root_toc)
    )
    _initialized = True
