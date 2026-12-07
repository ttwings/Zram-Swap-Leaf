Zram Swap 0.2.0 — 迷你龙 Pocket 1 / Leaf
======================================

安装
将 ZIP 中的 Apps 文件夹合并到主卡根目录，覆盖
Apps/mlp1/ZramTuner.pak。保留整个文件夹，不要只复制 launch.sh。
从应用列表打开 Zram Swap，即可进入设置页面。
如果 Leaf 还显示旧包，请刷新应用列表或重启 Leaf。

页面操作
方向键上下选择，左右调整，A 确定，B 返回，X 刷新。
修改后选择“保存并应用设置”，再次按 A 确认。
运行状态：只控制本次是否开启。
随 Leaf 启动：控制开机自启，与系统设置的服务开关同步。
“启用自启”只保存下次随 Leaf 启动的设置；如需立即开启，切换当前运行状态。
Leaf 的“禁用自启”同时停止服务，确认框会说明这一点。
界面语言可在“语言 / Language”行切换，自动记住选择。
关闭状态下应用设置只保存参数，不会自行开启 zram。

可设置容量：128 / 256 / 384 / 512 / 640 / 768 / 1024 MB。
默认 512 MB；容量是逻辑交换空间，不是额外物理内存。
算法 auto 根据内核实际支持列表选择，优先 lz4、lzo-rle、lzo。
本机固件实际支持 lzo / lzo-rle / zstd，auto 会选择 lzo-rle。
换页倾向默认 100，可在页面调整；关闭服务后恢复开启前的数值。

实际状态
页面每秒从 /proc/swaps 和 /sys/block/zram0 读取状态，显示
实际容量、已用交换空间、实际算法、压缩占用的物理内存、可用内存。
服务状态和开机自启通过 Leaf 原生服务控制接口读取。
如果服务进程与内核实际状态不一致，页面会明确提示。

系统设置 → 系统 → 服务
Leaf 原生列表会显示 zramtuner 的 running/stopped/failed 等运行状态；
auto 表示已设置随 Leaf 启动，并不代表仅凭这个标志就一定运行成功。
A 切换本次运行，X 切换开机自启（以 Leaf 当前页面按键提示为准）。
原生列表只提供服务状态，容量和用量请从应用页面查看。
pak 不替换 Leaf 的启动器，因此原生列表不会新增容量或用量字段。

调整容量
请先退出游戏。调整时会将交换页搬回内存，再重新建立 zram。
可用内存不足时拒绝调整；相同容量、算法和优先级不重新建立 swap。
实际应用成功后才保存配置。发生失败时尝试恢复原容量和算法；
如果恢复也失败，会显示错误，不会报告成功。
软件无法保证断电或内核故障时恢复，请以页面实际状态为准。

配置与日志
配置：.userdata/mlp1/zram.conf（兼容原包参数）
操作结果：.userdata/mlp1/zram-tuner/last-result.json
页面日志：.userdata/mlp1/logs/zram-ui.log
服务日志：Leaf 的 .userdata/mlp1/logs/services/org.custom.zramtuner/ 目录
旧日志 .userdata/mlp1/logs/zram.log 会保留。

兼容性
在迷你龙 Pocket 1、LoongOS 1.4.0.52、Leaf 0.14.1-beta.1 上验证。
使用系统自带 Python 3、SDL2、SDL2_ttf、Wayland 和 Leaf 中文字体。
不含模拟器，不修改模拟器配置，也不替换系统启动器。

命令行（一般无需使用）
./launch.sh status
./launch.sh check
./launch.sh apply 768 auto
./zram-tuner.sh status
旧 enable/disable 命令保留为底层操作；日常请使用页面，使服务同步。

源码
tools/backend.py：实际状态、配置、回滚、Leaf 服务控制
tools/ui.py：中文 SDL2 页面与按键
tools/main.py：入口
