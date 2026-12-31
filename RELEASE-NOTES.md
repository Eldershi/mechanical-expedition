# 远征 1.21.1-test.22

适用于 Minecraft 1.21.1、NeoForge 21.1.267 和 Java 21。

- 客户端与专用服新增六个独立的 Alex 洞穴维度，维度 ID 使用 `expedition_caves` 命名空间。主世界的 Alex 洞穴继续按现有规则生成。
- 客户端与专用服新增 `expedition-tick-stalls-neoforge-1.0.0.jar`。没有飞船、绳索等物理物体的维度会跳过 Sable 的物理计算，飞船组装或加载后立即恢复。TealLib 的方块在相邻区块尚未加载时直接保存外观，服务端无需停下等待。
- 客户端更新 `expedition-client-performance-neoforge-1.3.1.jar`，修复 macOS 上由 Distant Horizons 引起的随机崩溃，换维度时最容易出现。更新时移除旧版 `expedition-client-performance-neoforge-1.3.0.jar`。
- 客户端与专用服配套使用本版。两端安装 Create LazyTick 2.7.33 与 Efficient Hashing 1.0.2。漏斗、溜槽与工厂仪表按配置对空闲检查退避，流体更新、分液池、动力臂和动力合成器配方缓存四项优化关闭。已有世界若单独设置过时钟规则，请核对世界目录下的 serverconfig/createlazytick-server.toml。
- 专用服启用 Immersive Optimization 的实体调度，关闭方块实体和强加载区块优化。服务器使用 Structure Layout Optimizer、Fix Attack Lag 和配套的加载、缓存与网络组件。
- 从 test.21 更新专用服时，先停服并备份存档，解压配套服务端增量包，移出旧版 modernfix-neoforge-5.27.27+mc1.21.1.jar，再运行 python3 install-server-mods.py 安装校验锁定的模组。

- [The Illusioner 1.3.0](https://www.curseforge.com/minecraft/mc-mods/the-illusioner) 在新生成的原版林地府邸下提供幻术师挑战。使用模组自带的触发方式、战斗和奖励。
- [The Beyond 1.0.1](https://modrinth.com/mod/the-beyond/version/aBH0IbX3) 的 Fumarole Uplands 局部出现在末地外岛。末地地形使用 Nullscape，主岛和龙战使用 YUNG’s Better End Island。
- [Raids: Enhanced 1.0.2](https://www.curseforge.com/minecraft/mc-mods/raids-enhanced/files/7676063) 和 Illager Invasion 共同生成袭击波次。袭击之兆 II–V 分别在最后一波加入钻机、魔像、电击手、飞艇。魔像的直接破坏会跳过 FTB Chunks 已认领的方块。
- 专用服和单人存档均会在 Chunky 初始化后启用 Distant Horizons 的 Chunky 监听。
- 七咒之戒使持戒者对怪物造成的伤害降低 40%。能够减轻或绕过这项诅咒的遗物和武器照常生效。专用服和单人存档使用相同规则。
- 从配套的 `1.21.1-test.20` 专用服升级时，先停服并备份存档。安装增量包后，移除旧版 `expedition-curse-rules-neoforge-1.0.0.jar`。

- 主菜单两侧的安山合金按钮顶边、小蓝按钮底边对齐中间按钮。间距统一为 4 个 GUI 像素，窄窗口自动换行。四个主要按钮的黑色描边占 1 个 GUI 像素。主菜单隐藏左下版本文字，原生版权文字贴右对齐。主菜单背景音乐关闭。Realms、Mods、Quark 和机械动力设置的文字或图标对齐到各自的按钮正面。
- 「饰品」打开统一的 Curios 样式面板。通用饰品、天境及其他饰品共用一张网格，每个槽位只显示一次。蝴蝶结在同一网格切换外观，右侧保留护甲和随身合成。配方仍可从 JEI 查看，原版配方书遵循 NERB 的现有设置。
- 七咒之戒的末影箱和磁戒开关分开排列。通用容器采用 Quark 的整理和转移按钮，普通点击转移全部，按住 Shift 转移匹配物品。
- 生存物品栏、饰品面板和精妙背包默认显示 TrashSlot 销毁槽。饰品页的销毁槽贴在右下角。
- 仓储管理员的下单选项移到独立一行，生产订单按钮避开地址收藏列。
- 降低第一人称火焰遮罩的位置和不透明度，保留燃烧提示。

- 客户端和专用服均加入 [Create Rancher 1.0.6](https://www.curseforge.com/minecraft/mc-mods/create-rancher)，作者为 Halex，许可为 MIT。集奶地板可以把牛奶送入机械动力流体管路。[乳品车间布局及操作](development/ports/1.21.1/world-server/dairy-workshop/)。

- 客户端和专用服均加入 [Create CIR Addition 3.5.0](https://github.com/CIR-Server/Create-CIR-Addition/releases/tag/v3.5.0)，作者为 CIR Server 和 Real_Infinistar，许可为 CC BY-SA 4.0。启用 Create 机器优化，关闭自动清理、量子环限制和 Boss 保护，并沿用整合包的宝石切割规则。

- 客户端包含 Mielon’s The Sift 2.0.6、远征 Sift 兼容模组和 Lightman’s Currency 2.3.0.6。多人游戏请在启动器中导入本版 MRPACK。

- 客户端使用 AsyncParticles 调度粒子、LDIP 限制伤害粒子，Create Efficient Visuals 负责工厂仪表及转速控制器。RuOK 保持快速物品渲染关闭。Gnetum 分三次绘制 HUD，HUD 与界面更新上限均为 20 FPS，关闭界面降采样。
- Lightload、Lightspeed 和 0Pack2Reload 用于启动与资源重载。客户端网络使用 Krypton FNP，异步日志保留诊断输出。
- EntityCulling 启用安全模式，沿用现有的剔除豁免。FastQuit、ByePregen 与 Bons and Furious 使用兼容设置。Better Biome Blend 处理生物群系颜色过渡。
- 客户端默认近景和模拟距离均为 8 区块，粒子设为「较少」，Distant Horizons 远景半径为 64 区块。Sodium、Gnetum 和叶片剔除使用快速树叶和天气渲染。默认关闭光影、云和实体阴影。
- 客户端加入 [Wakes Reforged 1.4.1](https://modrinth.com/mod/wakes-reforged/version/Z3Ic8n5N)。玩家和掉落物入水会产生波纹，游泳和划船会留下尾迹。
- 客户端按区块缓存盔甲架、装甲装载平台和折叠蒸汽外骨骼，区块的展示发生变化时更新缓存。Xaero 世界地图默认在后台持续更新。
- Xaero 小地图默认放在右上角，始终北朝上。左上角显示当前 FPS。
- Paxi 启用地形、装备、模组外观和汉化材质。Create: mcGUI、Create Style HNN 等材质包由启动器从作者发布地址下载。
- Stay True 和 Fresh Waystones 使用作者的 1.21 对应版本。Pinnacle 使用 1.21.1 版，宝石动画、附魔台声音及奶桶模型由独立资源包适配。
- 附魔台的台身、物品模型和悬浮书使用 Minecraft 原版外观。

- 卫星收发站、货运发射台、太空电梯、轨道空投炮和月面异界门使用《黄铜协奏曲》的控制器配方与装配布局。结构外观使用机械动力原版材质。
- 五类控制器和航线记录可沿用。已有端点按新布局重搭后可以继续运行。
- 机素防护沿用 Giselle 的随身氧气。机巧新生气密甲使用气罐组的专用自然空气格。
- 航天任务书接入地月补给、月球地牢调查和首次异界航行。

- 加入 12 座工业多方块。控制器配方和布局参照《黄铜协奏曲》，模型使用机械动力原版纹理。运行采用远征测试工序。
- 差速器通过三步 Create 序列组装，每轮产出两个，可制作工业高炉和大型差分机控制器。

[安装、构建及校验](development/ports/1.21.1/release/) · [设施与护甲操作](development/ports/1.21.1/world-server/space/) · [工业设施操作](development/ports/1.21.1/world-server/brass-industry/)
