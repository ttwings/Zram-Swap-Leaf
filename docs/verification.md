# 验证记录 / Verification

Date / 日期: 2026-12-03; final UI and backend checks repeated / 最终界面与后端复查: 2026-12-07

## Environment / 环境

MiniLoong Pocket 1 (`mlp1`), LoongOS 1.4.0.52, Leaf 0.14.1-beta.1, Linux 5.10.209 aarch64, Python 3.10.5. Graphics used the installed Wayland compositor, SDL2, SDL2_ttf, and Leaf Source Han Sans CN font.

## Automated checks / 自动检查

10 backend tests passed / 后端 10 项检查通过：

1. Preserve existing swap pages for unchanged settings / 参数相同时不重建交换空间。
2. Reject unsafe changes before mutating the device or config / 内存不足时不修改设备和配置。
3. Preserve original swap when swapoff fails / 卸载失败时保留原状态。
4. Restore old size, algorithm, priority, and swappiness after activation fails / 启用失败后恢复原参数。
5. Restore live settings when saving fails / 保存失败后恢复运行配置。
6. Restore pre-service swappiness after resize and stop / 调整后关闭仍恢复最初换页倾向。
7. Do not reset active swap or report a successful stop after swapoff fails / 关闭失败时不重置设备、不误报成功。
8. Reject invalid configuration without executing shell code / 不执行配置中的命令。
9. Handle BusyBox swapon without priority support / 兼容无优先级参数的 BusyBox。
10. Enabling autostart preserves the session state / 设置自启不改变本次运行状态。

```sh
python -m unittest discover -s tests -v
```

## On-device checks / 实机检查

| Check / 检查 | Result / 结果 |
| --- | --- |
| Start supervised service / 启动受管理服务 | Active, 512 MB, lzo-rle |
| Resize 512 → 768 MB / 增大容量 | Kernel and saved configuration both 768 MB |
| Resize 768 → 512 MB / 恢复容量 | Kernel and saved configuration both 512 MB |
| Session stop / 本次关闭 | Kernel swap removed, service stopped, autostart retained |
| Save settings while off / 关闭时保存 | Remained off |
| Session start / 本次开启 | Active, 512 MB, service running |
| Disable autostart / 关闭自启 | Persistent flag off, kernel swap removed |
| Enable autostart / 开启自启 | Persistent flag on, session remained off |
| Restore final state / 恢复最终状态 | Active, 512 MB, lzo-rle, swappiness 100, autostart on |
| Chinese and English rendering / 中英文显示 | Rendered and captured from actual device |
| Input event decoding / 按键事件 | Physical Loong A/B mapping and d-pad SDL events verified |
| Apps entry and physical operation / 应用入口与实体操作 | User confirmed on 2026-12-07: settings page opens, selection and Back work / 用户确认页面和按键均正常 |

The screenshots in this repository were rendered by the actual handheld app, using the device's live kernel status. They are not mockups.

仓库截图来自掌机上实际运行的程序，读取真实内核状态，不是概念图。

On 2026-12-07 the final UI files were installed with a device-side backup. All 10 backend tests passed again, and fresh Chinese, English, and confirmation screenshots were captured from the handheld. The running service remained at 512 MB, lzo-rle, with autostart enabled.

2026-12-07 已在掌机备份后安装最终界面文件，重新通过全部 10 项后端测试，并重新采集中文、英文和确认对话框截图。服务保持运行：512 MB、lzo-rle、自启开启。

## Limits / 范围

No other handheld or firmware version has been validated. These checks do not measure game FPS, guarantee uninterrupted operation under memory pressure, or test recovery from power loss. Reboot persistence remains untested. Physical operation should be checked again on other firmware versions.

其他机型、其他固件尚未验证。本次没有进行游戏帧率基准测试，也不保证极端内存压力、断电时可以恢复。尚未验证重启后的自启行为；不同固件仍应再次核对实体按键。
