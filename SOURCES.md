# 来源与固定版本

## Extra Utilities 2

机制及原始贴图来自 RWTema 的 [Extra Utilities 2](https://github.com/rwtema/Extra-Utilities-2-Source/tree/9e478a1f48b559c404747c663cbb29bd8acf93d9)。

- 源版本：1.9.9。
- 固定提交：9e478a1f48b559c404747c663cbb29bd8acf93d9。
- 公共实现：1.10.2/src/main，1.12 工程复用该实现。
- 机制依据：MachineInit、XUMachineGenerators、TileMachineProvider、TileRainbowGenerator、EnergyBaseRecipe、FoodEnergyRecipe、BrewingEnergyRecipe、DischantEnergyRecipe、PinkRecipe、PotionDoom、TileCreativeChest、BlockCreativeChest。
- 材质依据：assets/extrautils2/textures/machine 及 rainbow_generator 系列，通过原色调和图标叠加；创造模式箱子原样使用 chest_creative、chest_creative_side、chest_creative_front 三张贴图，方块几何按 BlockCreativeChest 的主体和锁扣尺寸重建。
- 源仓库 LICENSE.md 为 “All rights reserved (sorry)”。移植未变更原素材许可，也没有将其重新许可为开源素材。

彩虹射线依据固定版本 `TileRainbowGenerator.render`、`preRender`、`shouldRenderInPass` 和 `MCTimer.renderTimer` 重写。网易版的客户端模型、GLSL 和加法混合材质由本附属实现。[射线顶点、颜色与渲染状态](https://github.com/rwtema/Extra-Utilities-2-Source/blob/9e478a1f48b559c404747c663cbb29bd8acf93d9/1.10.2/src/main/java/com/rwtema/extrautils2/tile/TileRainbowGenerator.java#L323-L423)

## Java 1.12 对照参数

只核对食品、燃烧、酿造和附魔常量及计算语义，没有把额外 Java 源码放入附属。

[MCP940 固定版本源码](https://github.com/WangTingZheng/mcp940/tree/d0c030a4139ce7cf3f284b180f0d9ea87bdf8141/src/minecraft/net/minecraft)，提交 d0c030a4139ce7cf3f284b180f0d9ea87bdf8141。

[微软药水附加值文档](https://learn.microsoft.com/en-us/minecraft/creator/documents/create-custom-potions?view=minecraft-bedrock-stable) 用于 Java 药水到基岩物品 aux 的映射。

## 蔚蓝科技与 ToolDelta

- 《蔚蓝科技》提供机器、电网、配方与界面接口。前置模组缺失时的聊天提示参考同系列太阳能板附属的实现（提交 `68f7c31`）。
- [ToolDeltaMod lite](https://github.com/SuperScript-PRC/ToolDeltaMod/commit/6401401dc22526c57554b40ca49106e5df987632) 提供脚本加载、事件和原生组件接口。

## 网易与原版资源

标签使用[网易官方自定义标签格式](https://mc.163.com/dev/mcmanual/mc-dev/mcguide/20-%E7%8E%A9%E6%B3%95%E5%BC%80%E5%8F%91/15-%E8%87%AA%E5%AE%9A%E4%B9%89%E6%B8%B8%E6%88%8F%E5%86%85%E5%AE%B9/18-%E8%87%AA%E5%AE%9A%E4%B9%89%E6%A0%87%E7%AD%BE.html)：netease_tags 目录，每个 JSON 使用 type、identifier、items，支持原版 ID、标签引用及多模组合并。

末影螨派生行为参考当前原版定义，死亡经验为零；客户端复用原版末影螨几何、贴图和动画。官方 ServerBlockEntityTickEvent 文档明确方块实体每秒 20 tick。
