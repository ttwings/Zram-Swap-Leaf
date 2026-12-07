# Zram Swap — 中文说明

[English](README.en.md) · [项目首页](README.md) · [Release 下载页](https://github.com/ttwings/Zram-Swap-Leaf/releases/latest) · [下载安装包](https://github.com/ttwings/Zram-Swap-Leaf/releases/download/v0.2.0/Zram-Swap-0.2.0-mlp1.zip)

请下载 Release 附件中的 `Zram-Swap-0.2.0-mlp1.zip`。GitHub 自动生成的 `Source code` 是开发源码；另附 `SHA256SUMS.txt` 供校验。

![掌机上的中文设置页面](docs/images/settings-zh.png)

## 安装

适用于运行 **Leaf 的迷你龙 Pocket 1 / mlp1**。将安装 ZIP 解压到主卡根目录，合并 `Apps` 文件夹。确认启动文件的位置：

```text
Apps/mlp1/ZramTuner.pak/launch.sh
```

从 **应用 → Zram Swap** 打开。更新旧版本时，先停止原服务，再覆盖文件并重启 Leaf，使其重新读取服务清单。旧配置 `.userdata/mlp1/zram.conf` 会保留。

## 操作

| 按键 | 用途 |
| --- | --- |
| 上 / 下 | 选择一行 |
| 左 / 右 | 修改参数 |
| A | 选择、确认 |
| B | 返回、取消 |
| X | 刷新状态 |

A、B 使用与 Leaf 相同的迷你龙实体按键映射。在“语言 / Language”行切换中文、英文，工具会记住选择。

## 设置项

- **当前运行状态**：控制本次是否开启，不改变开机自启设置。
- **配置容量**：可选 128、256、384、512、640、768、1024 MB，默认 512 MB。
- **压缩算法**：只列出内核支持的算法。`auto` 优先选择 lz4，其次是 lzo-rle、lzo 等。本次测试固件支持 lzo、lzo-rle、zstd，因此自动选择 lzo-rle。
- **换页倾向**：控制 Linux 使用交换空间的倾向，默认 100。关闭时恢复开启前记录的数值。
- **随 Leaf 启动**：设置开机自启。开启只保存下次启动设置；Leaf 的关闭自启操作也会停止当前服务，确认框会说明。
- **保存并应用设置**：实际应用成功后保存参数。当前关闭时只保存，不自行开启。

![应用前确认](docs/images/confirm-zh.png)

## 怎样看状态

页面每秒读取 `/proc/swaps` 和 `/sys/block/zram0`，显示实际启用状态、容量、交换空间用量、实际算法、zram 占用的物理内存和可用内存。它们与“配置容量”和“随 Leaf 启动”是不同的数据。

**系统设置 → 系统 → 服务** 中使用同一个服务 `org.custom.zramtuner`，Leaf 会缩写显示为 `zramtuner`。`running` 表示服务进程在运行，`auto` 表示已设置开机自启。

原生列表仍使用 Leaf 提供的状态字段，没有新增容量、用量字段；详细数据在本工具页面查看。本项目不替换 Leaf 启动器。

## 调整和恢复

请先退出游戏再调整。调整时需要先把交换页搬回物理内存，再重新建立 zram。可用内存不足以容纳已使用交换空间及 64 MB 预留时，工具会拒绝调整或关闭。

操作会互斥执行。容量、算法和有效优先级未改变时，不重新建立 swap。操作失败后会尝试恢复原来的运行配置；恢复也失败时明确报告错误。断电和内核故障不能由应用程序保证恢复。

本机 BusyBox 的 `swapon` 不支持 `-p` 参数，工具会识别并使用系统默认优先级；配置中的 `PRIORITY` 仍保留，供其他兼容系统使用。

zram 容量是逻辑交换空间，不是新增物理内存。容量增大不保证游戏帧率提高。

## 日志

```text
.userdata/mlp1/logs/zram-ui.log
.userdata/mlp1/logs/services/org.custom.zramtuner/org.custom.zramtuner.log
.userdata/mlp1/zram-tuner/last-result.json
```

反馈问题时，请说明型号、系统和 Leaf 版本、失败操作及相关日志片段。公开日志前先删除个人信息。

## 构建与验证

```sh
python -m unittest discover -s tests -v
python scripts/build.py
```

无需交叉编译。已验证环境和测试范围见 [验证记录](docs/verification.md)。
