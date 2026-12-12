# QEMU menu lab

This is a standalone ARM interface model that uses the fonts, some icons, and layout data from the locally unpacked 4.04 firmware. The simulated LCD is **640×480**, defaults to Simplified Chinese, and can be switched to English. It covers six tabs, 38 pages, and the common main operation entry points; it does not run the stock Sony interface, and is not connected to a real camera, a real live-view sensor, a memory card, or a network.

First prepare the tools and the local unpacked directory as described in [section 1 of the real-camera manual](updater.md#1-prepare-local-materials). Running only the menu lab requires no UTM, camera backup, or camera connection.

```sh
export A7M3_FIRMWARE_ROOT="$PWD/.lab/sony-4.04/firmware.tar_unpacked"
python ui/build.py
python ui/run-ui.py
```

macOS uses Cocoa's Zoom to Fit. If the startup window is still cropped by Retina, refer to the Cocoa fix patch in the [stock boot lab](../boot-lab/README.md), then use `--qemu /path/to/qemu-system-arm` to point at the rebuilt QEMU. You can also use `--display` to select another graphics backend supported by that QEMU.

| Key | Action |
| --- | --- |
| M / Esc | Menu / Back |
| Arrow keys / Enter | Navigate / Confirm |
| 1–6 / Page Up, Page Down | Quick tab selection / Page turn |
| F | Switch tabs in the menu; open Fn or Quick Navi in live view |
| L / D | Switch between Chinese and English / Change the DISP display |
| Space / R | Simulated capture / Start or stop simulated movie recording |
| P / I / Z / Delete | Playback / Index / Magnify / Delete test image |

Edit `ui/playground.json` and run `python ui/play.py`. The title uses the form "four Chinese characters/four Chinese characters"; the highlight color only affects the model inside QEMU. Run `python ui/run-ui.py` to return to the regular version.

FL color simulation: run `python3 ui/play-fl.py` (optionally with `--qemu /path/to/qemu-system-arm`), enter through "Creative Look", which sits at the same level as "Creative Style", then select "FL Experimental". Fn also keeps separate style and look entries. After confirming, the simulated live-view color patches pass through the ARM-side 3D LUT; for details see [FL preview and code locations](fl-look.md#launch-the-interactive-qemu-simulation). The FL model splits the color page to make room for the added row, for 39 pages in total; this is pixel processing in the standalone UI model and does not mean it has been hooked into the Sony ISP.

FL automated test (start a separate headless simulation instance):

```sh
python3 ui/play-fl.py --build-only
python3 ui/run-ui.py --headless --guest ui/build/fl-demo/a7m3-ui.elf \
  --qmp /tmp/a7m3-fl-test.sock --serial .lab/fl-test-serial.log
# In another terminal:
python3 ui/verify-fl.py /tmp/a7m3-fl-test.sock .lab/fl-test-serial.log .lab/fl-ui-shots
```

Eight-adjustment page: left/right switches items, up/down changes the value, C/Delete resets, Enter confirms, Esc cancels. Confirmed settings are kept until this QEMU run exits; for the adjustment names and ranges see the [FL adjustment notes](fl-look.md#the-eight-adjustments-and-what-they-do). The value test needs another freshly started FL instance:

```sh
python3 ui/run-ui.py --headless --guest ui/build/fl-demo/a7m3-ui.elf \
  --qmp /tmp/a7m3-adjust-test.sock --serial .lab/adjust-test-serial.log
# In another terminal:
python3 ui/verify-fl-adjust.py /tmp/a7m3-adjust-test.sock .lab/adjust-test-serial.log .lab/adjust-ui-shots
# Optional: host memory and algorithm checks (requires build --fl first)
clang -std=c11 -O1 -g -fsanitize=address,undefined -I ui/build/fl-demo \
  ui/test_fl_adjust.c -o .lab/test-fl-adjust
.lab/test-fl-adjust
```

Automated test:

```sh
mkdir -p .lab
python ui/run-ui.py --headless --qmp .lab/ui.sock --serial .lab/ui-serial.log
# Run in another terminal; terminate the QEMU above when done.
python ui/verify-ui.py .lab/ui.sock .lab/ui-serial.log .lab/ui-shots
```

References: [Sony real-shot menus](https://www.sony.jp/ichigan/products/ILCE-7M3/feature_5.html), [MENU operation](https://helpguide.sony.net/ilc/1720/v1/zh-cn/contents/TP0001663893.html), [menus and default settings](https://helpguide.sony.net/ilc/1720/v1/zh-cn/contents/TP0001668562.html), [Fn button](https://helpguide.sony.net/ilc/1720/v1/zh-cn/contents/TP0001631340.html).
