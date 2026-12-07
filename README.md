# Zram Swap for Leaf

**迷你龙 Pocket 1 的 zram 设置工具。查看实际状态，调整容量，并与 Leaf 服务管理同步。**

**An on-device zram manager for MiniLoong Pocket 1 running Leaf. Inspect actual swap state, resize compressed swap, and use Leaf's service controls.**

[中文说明](README.zh-CN.md) · [English guide](README.en.md) · [Release 下载页 / Downloads](https://github.com/ttwings/Zram-Swap-Leaf/releases/latest) · [安装包 / Install ZIP](https://github.com/ttwings/Zram-Swap-Leaf/releases/download/v0.2.0/Zram-Swap-0.2.0-mlp1.zip)

<table>
<tr><th>中文 / Chinese</th><th>English</th></tr>
<tr>
<td><img src="docs/images/settings-zh.png" alt="在迷你龙上运行的中文 Zram Swap 设置页" width="480"></td>
<td><img src="docs/images/settings-en.png" alt="English Zram Swap settings rendered on the handheld" width="480"></td>
</tr>
</table>

以上为掌机实际运行页面截图，不是概念图。 / These screenshots were captured from the running handheld app.

## 功能 / Features

| 中文 | English |
| --- | --- |
| 从应用列表进入设置页，无需 SSH | Open settings directly from Apps; no SSH needed |
| 查看真实启用状态、容量、用量和内存占用 | Inspect kernel swap state, capacity, usage, and physical RAM use |
| 容量可选 128–1024 MB | Choose capacity presets from 128 to 1024 MB |
| 选择内核支持的算法及换页倾向 | Select an available compression algorithm and swappiness |
| 区分本次运行和随 Leaf 启动 | Separate session operation from autostart |
| 中文 / English 界面切换 | Persistent Chinese / English UI selection |
| 内存检查、操作互斥、失败回滚 | Memory preflight, serialized operations, and recovery on failure |

## 安装 / Install

请下载 Release 的 `Zram-Swap-0.2.0-mlp1.zip`；`Source code` 是开发源码。 / Download `Zram-Swap-0.2.0-mlp1.zip` from the release assets; `Source code` archives are for development.

1. 下载上面的安装 ZIP，解压到主卡根目录，合并 `Apps` 文件夹。 / Extract the install ZIP to the primary SD card root, merging `Apps`.
2. 确认路径为 `Apps/mlp1/ZramTuner.pak/launch.sh`。 / Check that this path exists.
3. 打开 Leaf 的 **应用 → Zram Swap**。 / Open **Apps → Zram Swap** in Leaf.
4. 如需开机启用，设置“随 Leaf 启动”；立即启用则切换“当前运行状态”。 / Set **Start with Leaf** for autostart, or **Session swap** to start now.

更新已有版本时，先停止服务，再覆盖文件并重启 Leaf，以重新读取服务清单。 / When upgrading, stop the service, replace the files, and restart Leaf to reload the service manifest.

## 系统设置中的状态 / State in system settings

Leaf 的原生服务列表显示 `running`、`stopped`、`failed` 等状态；`auto` 表示开机自启。此 pak 使用相同的服务接口，并监测 zram 是否意外停止。

Leaf's native Services list shows process states such as `running`, `stopped`, and `failed`; `auto` marks autostart. This pak uses the same service interface and checks for unexpected zram shutdown.

**原生列表的容量和用量字段没有改动；详细数据在应用页面查看。 / Capacity and usage are shown in the app, not added to Leaf's native Services list.**

## 兼容性 / Compatibility

| Component | Tested |
| --- | --- |
| Device | MiniLoong Pocket 1 (`mlp1`) / 迷你龙 |
| OS | LoongOS 1.4.0.52 |
| Leaf | 0.14.1-beta.1 |
| Kernel | Linux 5.10.209, aarch64 |
| Python | System Python 3.10.5 |
| Graphics | System SDL2 + SDL2_ttf, Wayland, Leaf CJK font |

其他设备和固件尚未验证。 / Other devices and firmware versions are untested.

## 配置与开发 / Configuration and development

配置保存在 `.userdata/mlp1/zram.conf`，兼容旧版 `SIZE_MB`、`ALGO`、`SWAPPINESS`、`PRIORITY` 参数。界面语言保存于 `.userdata/mlp1/zram-tuner/ui.json`。

Configuration stays in `.userdata/mlp1/zram.conf`, retaining the original setting names. The language preference is stored separately in `.userdata/mlp1/zram-tuner/ui.json`.

```sh
python -m unittest discover -s tests -v
python scripts/build.py
```

构建只使用 Python 标准库。运行应用依赖掌机已有的运行库，不需要在掌机安装 Python 包。 / Packaging uses only Python's standard library. The app uses libraries already installed on the handheld; no pip installation is needed there.

详细操作见双语指南；测试记录见 [verification.md](docs/verification.md)。 / See the language guides and [verification notes](docs/verification.md).

## 使用说明 / Practical notes

调整前先退出游戏。zram 的逻辑容量不等于新增物理内存，也不保证提高帧率。可用内存不足时，工具会拒绝关闭或调整；发生错误时以页面显示的实际状态为准。

Exit your game before resizing. Logical zram capacity is not additional physical RAM and does not guarantee higher FPS. If available RAM is insufficient, the tool refuses to stop or resize swap. Check the actual state shown in the app after any error.

此工具是独立社区项目，与 Leaf、LoongOS 官方没有隶属关系。 / This is an independent community tool, not an official Leaf or LoongOS project.
