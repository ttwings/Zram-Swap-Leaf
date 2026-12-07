Zram Swap 0.2.0 — MiniLoong Pocket 1 / Leaf
========================================

Install
Extract the install ZIP to the primary SD card root and merge the Apps folder.
The launcher must be at Apps/mlp1/ZramTuner.pak/launch.sh.
For an upgrade, stop the service first, replace the files, then restart Leaf.
Open Apps > Zram Swap. No SSH commands are required for normal use.

Controls
Up/Down selects a row, Left/Right changes settings, A confirms, B returns,
and X refreshes. Select the Language row to switch between Chinese and English.
Physical A/B follow Leaf's MiniLoong button mapping.

Session swap starts or stops zram now without changing autostart.
Start with Leaf sets autostart. Enabling it leaves the current session alone.
Disabling it also stops the running service, following Leaf's native behavior.
Save & apply commits changes after successful application. If swap is off,
it saves settings for the next start and leaves swap off.

Presets: 128 / 256 / 384 / 512 / 640 / 768 / 1024 MB. Default: 512 MB.
auto selects an algorithm supported by the kernel. On the tested firmware,
lzo-rle is selected. Default swappiness: 100.
The tested BusyBox swapon lacks priority support; system default priority is used.

State
The header reads actual kernel swap state, capacity, usage, algorithm, physical
RAM use, and available RAM. Configured capacity and autostart are separate.
Leaf Settings > System > Services shows running/stopped/failed and auto.
Capacity and usage are available in the app; this pak does not replace Leaf.

Exit your game before resizing. Resizing moves used swap pages back into RAM.
Insufficient available RAM causes the operation to be refused. Failures attempt
to restore the previous live state and report any recovery failure.
Logical swap capacity is not additional physical RAM and does not guarantee FPS.

Files
Configuration: .userdata/mlp1/zram.conf
UI language: .userdata/mlp1/zram-tuner/ui.json
Last result: .userdata/mlp1/zram-tuner/last-result.json
UI log: .userdata/mlp1/logs/zram-ui.log
Service log: .userdata/mlp1/logs/services/org.custom.zramtuner/

Tested: MiniLoong Pocket 1, LoongOS 1.4.0.52, Leaf 0.14.1-beta.1.
Uses system Python 3, SDL2, SDL2_ttf, Wayland, and Leaf's Chinese font.
Other devices and firmware versions have not been validated.

Source and bilingual documentation:
https://github.com/ttwings/Zram-Swap-Leaf
