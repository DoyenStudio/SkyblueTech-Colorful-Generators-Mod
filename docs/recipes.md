# 发电机制作配方

19 个发电机输出全部登记到宿主的**机件加工台**与**电动机件加工台**。配方元数据统一为铁扳手等级 `LEVEL_IRON`、铁钳等级 `LEVEL_IRON`、加工次数 8；电动加工台继续遵循宿主自己的焊锡、耗能与时长规则。每张配方产出 1 件。创造模式箱子 `stge:creative_chest` 沿用源模组的无配方规则，不计入这 19 项制作产物。

九宫格使用 0-based 槽位；下表每一行按从左到右排列，每格消耗 1 件，除彩虹完整机的空格外均必须有相应材料。

```text
0 1 2
3 4 5
6 7 8
```

## 材料替换

| EU2 专属原材料 | 本附属材料 | 涉及配方 / 数量 |
| --- | --- | --- |
| 机器方块 `machine.blank` | `skybluetech:machinery_frame` 机器框架 | 熔炉发电机中央 1 个 |
| 魔法木头 `magical_wood` | `minecraft:bookshelf` 书架 | 祛魔发电机外围共 5 个 |
| 共振红石水晶 `REDSTONE_CRYSTAL` | `skybluetech:redstoneflux_core` 红石通量核心 | 彩虹上半中央 1 个 |
| 共振红石水晶 `REDSTONE_CRYSTAL` | `skybluetech:skyblue_core` 蔚蓝核心 | 彩虹下半中央 1 个 |

不再移植这些被替换零件的 EU2 制作链。下表的“G”表示本附属熔炉发电机 `stge:generator_furnace`，“L”表示本附属熔岩发电机 `stge:generator_lava`；“炉”是原版熔炉。

“作”=作物候选标签，“肉”=熟肉候选标签，“骨材”=骨头/腐肉候选标签。同一配方各格独立匹配，五个作物或骨材格可以混搭。

## 全部 19 张九宫格

| 输出 key / 名称 | 第一行 0/1/2 | 第二行 3/4/5 | 第三行 6/7/8 |
| --- | --- | --- | --- |
| `generator_survival` 生存者发电机 | 圆石 / 圆石 / 圆石 | 圆石 / 铁锭 / 圆石 | 红石 / 炉 / 红石 |
| `generator_furnace` 熔炉发电机 | 铁锭 / 铁锭 / 铁锭 | 铁锭 / 机器框架 / 铁锭 | 红石 / 炉 / 红石 |
| `generator_culinary` 厨用发电机 | 作 / 作 / 作 | 作 / 肉 / 作 | 红石 / G / 红石 |
| `generator_potion` 药水发电机 | 烈焰棒 / 烈焰棒 / 烈焰棒 | 烈焰棒 / 酿造台 / 烈焰棒 | 红石 / G / 红石 |
| `generator_tnt` TNT发电机 | 火药 / 火药 / 火药 | 火药 / TNT / 火药 | 红石 / G / 红石 |
| `generator_lava` 熔岩发电机 | 金锭 / 金锭 / 金锭 | 金锭 / 熔岩桶 / 金锭 | 红石 / G / 红石 |
| `generator_pink` 粉红发电机 | 粉红染料 / 粉红染料 / 粉红染料 | 粉红染料 / 粉红羊毛 / 粉红染料 | 红石 / G / 红石 |
| `generator_netherstar` 下界之星发电机 | 凋灵骷髅头 / 凋灵骷髅头 / 凋灵骷髅头 | 凋灵骷髅头 / 下界之星 / 凋灵骷髅头 | 红石 / G / 红石 |
| `generator_ender` 末影发电机 | 末影珍珠 / 末影珍珠 / 末影珍珠 | 末影珍珠 / 黑曜石 / 末影珍珠 | 红石 / G / 红石 |
| `generator_redstone` 高热红石发电机 | 红石 / 红石 / 红石 | 红石 / 红石块 / 红石 | 红石 / L / 红石 |
| `generator_overclock` 超频发电机 | 青金石 / 青金石 / 青金石 | 青金石 / 金块 / 青金石 | 红石 / G / 红石 |
| `generator_dragonsbreath` 龙息发电机 | 紫珀块 / 紫珀块 / 紫珀块 | 紫珀块 / 末地烛 / 紫珀块 | 红石 / G / 红石 |
| `generator_ice` 霜冻发电机 | 雪球 / 雪球 / 雪球 | 雪球 / 冰 / 雪球 | 红石 / G / 红石 |
| `generator_death` 不死发电机 | 骨材 / 骨材 / 骨材 | 骨材 / 蜘蛛眼 / 骨材 | 红石 / G / 红石 |
| `generator_enchant` 祛魔发电机 | 书架 / 书架 / 书架 | 书架 / 附魔台 / 书架 | 红石 / G / 红石 |
| `generator_slime` 史莱姆发电机 | 黏液球 / 黏液球 / 黏液球 | 黏液球 / 史莱姆块 / 黏液球 | 红石 / G / 红石 |
| `rainbow_generator_top` 彩虹上半 | 厨用机 / 不死机 / 龙息机 | 祛魔机 / 红石通量核心 / 末影机 | 熔炉机 / 霜冻机 / 熔岩机 |
| `rainbow_generator_bottom` 彩虹下半 | 下界之星机 / 超频机 / 粉红机 | 药水机 / 蔚蓝核心 / 高热红石机 | 史莱姆机 / 生存者机 / TNT机 |
| `rainbow_generator` 完整彩虹 | 空 / 空 / 空 | 上半 / 空 / 下半 | 空 / 空 / 空 |

所有输出 ID 都是 `stge:<key>`。彩虹上下半的“某某机”全部指本附属对应发电机，不是宿主已有的同名机器。

除两种基础机和完整彩虹外，14 种升级机的固定耗材结构为：外围材料 5 个、中央材料 1 个、红石 2 个、底机 1 台。高热红石的外围五格也是红石，因此共消耗红石 7 个；其底机为熔岩机。其他 13 种的底机均为熔炉机。

彩虹上、下半分别消耗 8 台不同发电机和 1 个指定核心；完整机再消耗上、下半各 1 件。Java 原版最后一步为无序合成；本附属按宿主加工台格局固定在槽 3 与 5。

## 三组原料候选标签

位置为行为包 `netease_tags/stge_*.json`，采用已确认的网易 item-tag 格式：

```json
{
  "type": "item",
  "identifier": "stge:crafting_crops",
  "items": ["minecraft:wheat", "minecraft:potato", "minecraft:carrot"]
}
```

| 标签 | 合法候选 |
| --- | --- |
| `stge:crafting_crops` | 小麦 `minecraft:wheat`、马铃薯 `minecraft:potato`、胡萝卜 `minecraft:carrot` |
| `stge:crafting_cooked_meat` | 熟猪排 `cooked_porkchop`、牛排 `cooked_beef`、熟鸡肉 `cooked_chicken`、熟羊肉 `cooked_mutton`、熟鳕鱼 `cooked_cod` / 旧名 `cooked_fish`、熟兔肉 `cooked_rabbit` |
| `stge:crafting_death_remains` | 骨头 `minecraft:bone`、腐肉 `minecraft:rotten_flesh` |

表中未写命名空间的物品均为 `minecraft:`。熟鳕鱼两个 ID 是同一种材料的引擎名称兼容，不增加一种肉类。原 EU2 1.12 的 `XUShapedRecipe.handleListInput` 将 `Items.COOKED_FISH` 转为 meta0，所以**制作厨用机的中央不接受熟鲑鱼**；厨用机运行时却能燃烧熟鲑鱼，两张规则独立。

没有把候选标签展开成“只能全放同一种”的配方；每个原料格仍独立使用宿主 `Input(tag, is_tag=True)` 匹配。

## 容器与注册行为

宿主机件加工台配方只有一个机器产物，制作完成时直接扣除原料，没有 Forge 的合成容器返还机制。因此**制作熔岩发电机时熔岩桶连桶消耗，不返空桶**。这一规则与发电机运行时的返瓶/返桶规则分开，后者见 [fuel-reference.md](fuel-reference.md)。

注册函数在宿主 ready 后于服务端、客户端分别执行；对手动与电动配方集合分别检查输出 ID，缺少时才追加，避免重复初始化增加重复条目。没有把任意宿主同名发电机替换成本附属配方。

## 来源

- [EU2 1.9.9 固定源码](https://github.com/rwtema/Extra-Utilities-2-Source/tree/9e478a1f48b559c404747c663cbb29bd8acf93d9)：`1.10.2/src/main/java/com/rwtema/extrautils2/backend/entries/XU2Entries.java` 的 `machineEntry.addRecipes`、`createSubMachineRecipe` 与 `rainbowGenerator.addRecipes`。
- [EU2 1.12 候选材料解析](https://github.com/rwtema/Extra-Utilities-2-Source/blob/9e478a1f48b559c404747c663cbb29bd8acf93d9/1.12/src/main/java/com/rwtema/extrautils2/compatibility/XUShapedRecipe.java)：`handleListInput`。
