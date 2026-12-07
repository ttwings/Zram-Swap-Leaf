# Zram Swap — English guide

[中文](README.zh-CN.md) · [Overview](README.md) · [Releases](https://github.com/ttwings/Zram-Swap-Leaf/releases/latest) · [Install ZIP](https://github.com/ttwings/Zram-Swap-Leaf/releases/download/v0.2.0/Zram-Swap-0.2.0-mlp1.zip)

Download `Zram-Swap-0.2.0-mlp1.zip` from the release assets. GitHub's `Source code` archives are for development. `SHA256SUMS.txt` is also attached for verification.

![English settings on the handheld](docs/images/settings-en.png)

## Install

This pak is for **MiniLoong Pocket 1 / mlp1 running Leaf**. Extract the install ZIP to the primary SD card root, merging `Apps`. The launcher must be at:

```text
Apps/mlp1/ZramTuner.pak/launch.sh
```

Open **Apps → Zram Swap**. For an upgrade, stop the existing zram service before replacing files, then restart Leaf to reload service metadata. Existing configuration stays in `.userdata/mlp1/zram.conf`.

## Controls

| Control | Action |
| --- | --- |
| Up / Down | Select a row |
| Left / Right | Change a setting |
| A | Select / confirm |
| B | Back / cancel |
| X | Refresh status |

The physical Loong A and B buttons follow Leaf's mapping. Select **语言 / Language** to switch between Chinese and English; the app remembers your choice.

## Settings

- **Session swap** starts or stops zram for the current session, without changing the autostart preference.
- **Configured capacity** offers 128, 256, 384, 512, 640, 768, and 1024 MB. The default is 512 MB.
- **Compression** lists algorithms actually available in the kernel. `auto` prefers lz4, then lzo-rle, lzo, and other available choices. This tested firmware offers lzo, lzo-rle, and zstd.
- **Swappiness** controls how readily Linux swaps pages. The default is 100. Stopping restores the value recorded before zram was enabled.
- **Start with Leaf** controls autostart. Enabling it does not start the current session. Leaf's disable operation also stops the service; the app explains this before confirmation.
- **Save & apply** saves settings only after they have been applied successfully. When zram is off, it saves without starting swap.

![Confirmation before applying settings](docs/images/confirm-zh.png)

## Read the status correctly

The header reads `/proc/swaps` and `/sys/block/zram0` every second. It shows whether swap is actually active, capacity, used swap, actual algorithm, physical RAM used by zram, and available RAM. These values are distinct from the configured capacity and service autostart flag.

Leaf's **Settings → System → Services** list uses the same supervised service: `org.custom.zramtuner`, shortened to `zramtuner` in the list. `running` describes the service process, while `auto` describes the autostart preference. Detailed capacity and usage remain in this app; this project does not replace the Leaf launcher.

## Resizing and recovery

Exit your game before resizing. Existing pages must be moved back into RAM before swap is rebuilt. A conservative memory check refuses the change if available RAM cannot hold used swap plus a 64 MB reserve.

Operations are serialized. An unchanged size, algorithm, and effective priority do not rebuild swap. Failures attempt to restore the previous live configuration; if recovery also fails, the error is reported. Power loss and kernel failures cannot be recovered by application code.

The tested BusyBox `swapon` lacks `-p`. The tool detects this and uses the system's default priority, retaining `PRIORITY` in the configuration for other compatible systems.

## Logs

```text
.userdata/mlp1/logs/zram-ui.log
.userdata/mlp1/logs/services/org.custom.zramtuner/org.custom.zramtuner.log
.userdata/mlp1/zram-tuner/last-result.json
```

If reporting a problem, include your device, OS and Leaf versions, what action failed, and relevant log excerpts. Remove personal information from logs before posting them.

## Build and verify

```sh
python -m unittest discover -s tests -v
python scripts/build.py
```

No cross compiler is required. See [verification notes](docs/verification.md) for the tested environment and limits.
