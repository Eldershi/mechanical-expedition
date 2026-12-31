# 1.21.1 测试构建

Minecraft 1.21.1、NeoForge 21.1.267、Java 21。构建进入 `migration/1.21.1-neoforge` 或对应的 `v1.21.1-test.N`。

1. 使用已验证的客户端和专用服输入，运行 [测试实例安装器](../world-server/space/install.py)。安装器下载并校验独立发布的 [Create Style Foundry](https://github.com/Eldershi/create-style-foundry) 客户端材质包，并安装两端的配方覆盖。
2. 运行 `python3 development/ports/1.21.1/release/package_test.py validate` 检查分支和发布清单。升级了远征补丁所锁定的模组时，按[补丁更新步骤](../world-server/README.md#updating-a-mod-that-an-adapter-pins)同时重新编译补丁，否则检查不通过。
3. 运行 `python3 development/ports/1.21.1/release/package_test.py package --client <client> --server <server> --output <dir>`，生成客户端 MRPACK、服务端覆盖层 ZIP 和 SHA256SUMS。

客户端使用新建启动器实例导入，初始画面设置由 `client-options.txt` 提供。服务端覆盖层安装在已准备好的 NeoForge 专用服目录。客户端第三方模组和 Create MC GUI 由启动器从锁定的作者下载地址安装，远征自研模组随包提供。文件锁涵盖项目默认配置，世界、账号及验收副本的个人设置保存在本地。版本升级时从停止的验收副本执行 `lock` 子命令更新锁和索引。工具按文件名与 SHA-1 复用现有下载地址，`--catalog <json>` 可补充新的官方来源。

服务端覆盖层含 `server-mod-downloads.json` 时，解包后在服务端目录运行 `python3 install-server-mods.py`。脚本从锁定的官方来源获取模组，验证文件大小和 SHA-256，同时验证已存在的同名文件。

### 客户端渲染选装包

标准包沿用原生分辨率。选装包使用同版服务器，单独导入新实例。需要回退时切回标准实例。根据硬件手动选择一个配置，避免把两套帧生成模组装进同一客户端。

| 构建名 | 适用设备 | 世界画面 | 帧生成 |
| --- | --- | --- | --- |
| `mac-metal` | Apple Silicon | MetalFX 空间超分，单轴约 67% | 关闭 |
| `mac-metal-fg` | 支持 MetalFX 帧插值的 Apple Silicon | MetalFX 时间超分，单轴约 67% | MetalFX 2× |
| `windows-rtx` | Windows x64、NVIDIA RTX | DLSS 1.40×，预设 K | GGTU 2× 画质 |
| `windows-fsr2` | 其他兼容的 Windows x64 显卡 | FSR 2 1.40× | GGTU 2× 画质 |

Mac 版使用 [Metal Upscaler 0.5.0](https://www.curseforge.com/minecraft/mc-mods/metal-upscaler/files/9049617)，界面按屏幕分辨率绘制。默认关闭光影，开启光影后的远景合成效果待验证。调整渲染比例后重启客户端。插帧属于实验选项，开启时关闭 Gnetum 界面缓存。原生帧率已接近刷新率时，建议使用标准包。

Windows 版采用天空开拓者 0.2.4 优化助手 2.2 的画质档，启用 Photon SR、[Super Resolution OpenGL](https://www.curseforge.com/minecraft/mc-mods/super-resolution/files/9043248) 和 [GGTU 1.2.4](https://modrinth.com/mod/ggtu/version/uDBJlPvC)。SR 负责超分，OpenGL 呈现，SR 内置帧生成关闭。GGTU 负责异步插帧，默认按 Shift+G 切换。光影增加负载，插帧无法提高游戏逻辑速度。Windows 运行效果待实机验证。

从同一检出的标准 MRPACK 构建。Mac 适配器编译时，模组目录需要包含原版 Metal Upscaler，库目录需要包含 Minecraft、NeoForge、Mixin、SLF4J 和 LWJGL，可重复传入 `--libraries`。Windows 构建需要作者的原始优化助手 ZIP。工具只读取并校验其中的 Photon SR、预设和 lesiry 的两个 MIT 兼容模组。启动器下载其余模组和 RTX 所需的 NVIDIA 运行库。

```sh
cd development/ports/1.21.1
python3 client/build.py --adapter metal-depth --java-home <jdk21> --mods <mods> --libraries <libraries> --output <build>
python3 release/render_profiles.py <base.mrpack> mac-metal --adapter <build>/expedition-metal-depth-neoforge-1.0.0.jar --output <output>
python3 release/render_profiles.py <base.mrpack> windows-rtx --helper <helper-2.2-x64.zip> --output <output>
python3 release/test_render_profiles.py
```

同平台的另一档使用表中对应的构建名。构建工具检查标准包文件清单和哈希，保留服务端配套版本，选装标记写入客户端的 Modrinth 索引。

### 同步本地客户端

每次更新开发分支后，在本地发布工作树执行 `git pull --ff-only`，核对 `HEAD` 与远端跟踪提交一致。提交包含游戏内容时，关闭本机测试客户端并运行同一检出中的更新工具。

```sh
python3 development/ports/1.21.1/release/update_local_client.py --profile "<实例目录>" --from-ref "<当前已安装的提交或标签>"
python3 development/ports/1.21.1/release/update_local_client.py --profile "<实例目录>" --from-ref "<当前已安装的提交或标签>" --apply
```

首次运行提供 `--from-ref`。后续更新从实例中的安装记录读取上次同步的提交。预检会验证发布锁、准备文件，并列出将更新或移除的路径。应用后逐项校验哈希并记录已安装的提交。工具保留存档、`options.txt` 和个人资源包顺序中的额外条目。遇到有意保留的本机设置时，可重复使用 `--preserve <相对路径>`。发生冲突时先核对差异再更新。安装后启动客户端，检查本次改动涉及的功能。

客户端和专用服共用[生产覆盖层](production_overlay.py)中的工业配方、矿床、机器配方界面和同名物品兼容规则。部署专用服时使用与客户端一致的构建。锁中退役的旧模组由本地客户端更新工具移除，服务端覆盖层部署时也要清除对应旧版本。

客户端和专用服均关闭 Quark 的「替换脚手架」功能，脚手架沿用普通方块放置规则。

专用服通过 ServerCore 的 `dynamic.default-values.VIEW_DISTANCE` 使用 12 区块视距。客户端的渲染距离可在视频设置中调整。
