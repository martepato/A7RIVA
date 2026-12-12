# Stock kernel boot experiment

The QEMU experimental board here implements part of the RAM map, interrupts, timers, a serial port and an LCD used to display a test image. The stock update-mode kernel can boot to a diagnostic shell; the main firmware gets into init and then fails at the eMMC initialization stage. It does not fully emulate Sony's storage controller, live view, display and key hardware. To operate menus use the [standalone interface model](../docs/ui.md).

Apply `a7m3-qemu.patch` to the source root of [QEMU 11.1.3](https://www.qemu.org/download/). On macOS you can additionally apply `cocoa-retina-fit.patch`, which fixes Retina scaling not matching the framebuffer correctly when first opened. Build `arm-softmmu`, enabling Cocoa, Pixman, PNG and the system libfdt as needed.

```sh
git apply /path/to/Sony_A7M3/boot-lab/a7m3-qemu.patch
git apply /path/to/Sony_A7M3/boot-lab/cocoa-retina-fit.patch
./configure --target-list=arm-softmmu
ninja -C build
```

Go back to the repository root, prepare the [local unpacked directory](../docs/updater.md#1-prepare-local-materials), and then run:

```sh
python boot-lab/run-camera.py updater --firmware "$A7M3_FIRMWARE_ROOT" \
  --qemu /path/to/qemu/build/qemu-system-arm
```

Adding `--show-boot-logo` displays a static boot image from local resources and requires ImageMagick; changing to `main` lets you observe the main firmware boot. The script does not connect to host disks, the network or a camera. Experiment run files are in `.lab/run-*` by default.
