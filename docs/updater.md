# Build, flash, verify and restore

Scope: Sony **ILCE-7M3 4.04**, camera body internal build ID `37114_13.2026020901`. The current implementation modifies two title records in the Simplified Chinese resource. Other models, versions, disk layouts and writes to arbitrary partitions are not supported. Use it only on a camera body you are authorized to operate.

## 1. Prepare local materials

- Python 3.9 or later, QEMU (`qemu-system-arm`), GNU Arm Embedded Toolchain (`arm-none-eabi-gcc` and `arm-none-eabi-ld`), and a BSD tar with newc support.
- The real-camera channel requires an Apple Silicon Mac, UTM with Apple Virtualization USB passthrough, libusb, a Micro‑USB data cable and sufficient battery charge. This USB path was tested on macOS 27.2 / UTM 5.0.8. For compatibility see the [UTM USB documentation](https://docs.getutm.app/guest-support/sharing/usb/).
- The QEMU tests use the Linux `vmlinuz-lts` from [Alpine ARMv7](https://dl-cdn.alpinelinux.org/alpine/v3.22/releases/armv7/) and `bin/busybox` from the unpacked ARMv7 minirootfs (the script also reads the adjacent `lib/ld-musl-armhf.so.1`); a statically linked ARMv7 BusyBox can be supplied instead. Keep the files' execute permissions.
- Extract `FirmwareData_ILCE7M3V404.dat` read-only from the [Sony Mac 4.04](https://support.sony.jp/electronics/support/software/00380674) installer image; there is no need to run the updater. Unpack it with [fwtool.py](https://github.com/ma1co/fwtool.py/tree/cdba742b73eed5981480c326aeb30033aabf0223). This project directly tested the DAT from the Mac package; the Windows EXE is not used as unpacking input.

```sh
git clone https://github.com/robinshie/Sony_A7M3.git
cd Sony_A7M3
mkdir -p .lab
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
git clone https://github.com/ma1co/fwtool.py.git .lab/fwtool
git -C .lab/fwtool checkout cdba742b73eed5981480c326aeb30033aabf0223
python -m pip install -r .lab/fwtool/requirements.txt
git clone https://github.com/ma1co/Sony-PMCA-RE.git .lab/Sony-PMCA-RE

shasum -a 256 .lab/FirmwareData_ILCE7M3V404.dat
python .lab/fwtool/fwtool.py unpack -f .lab/FirmwareData_ILCE7M3V404.dat -o .lab/sony-4.04
export A7M3_FIRMWARE_ROOT="$PWD/.lab/sony-4.04/firmware.tar_unpacked"
sony_dev="$A7M3_FIRMWARE_ROOT/0700_part_image/dev"
```

SHA‑256 of the tested DAT: `7f5c9597ee8ceb5a80255976a6e8cd8035639b4362dd7bd328ca2f6401846bda`. If `nflasha7_unpacked` and `nflasha15_unpacked` are missing after unpacking, first check the DAT version and the unpack output.

All intermediate files are saved under `.lab/` by default. `A7M3_LAB` can point to a separate directory; keep a separate directory and backup for each camera. `A7M3_ARM_CC`, `A7M3_ARM_LD` and `A7M3_QEMU` can also be used to specify local tool paths.

## 2. Prepare the UTM USB lab machine

`prepare_utm.py` generates an offline `.utm` package with no virtual hard disk from a local [Alpine aarch64 virt](https://dl-cdn.alpinelinux.org/alpine/v3.22/releases/aarch64/) and [Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE). It needs `boot/vmlinuz-virt` and `boot/initramfs-virt` from the virt ISO, plus offline aarch64 APKs of the same Alpine release. In an Alpine aarch64 environment of the same release, after enabling main and community, the complete dependencies can be downloaded with `apk fetch --recursive --output /path/to/apks python3 py3-usb py3-pycryptodome libusb apk-tools-static`. Use BSD tar to extract `sbin/apk.static` from the `apk-tools-static` package. Do not mix releases or architectures.

```sh
python prepare_utm.py \
  --kernel .lab/alpine-virt/boot/vmlinuz-virt \
  --initrd .lab/alpine-virt/boot/initramfs-virt \
  --apk-static .lab/apk-static/sbin/apk.static \
  --apks .lab/apks --pmca .lab/Sony-PMCA-RE
open ".lab/A7 III USB Lab.utm"
```

Start `A7 III USB Lab` in UTM and wait for the guest to show `USB_LAB_READY`. The host communicates with the offline guest through UTM's second PTY (serial index 1). This serial port is a local shell dedicated to this lab machine; do not point it at a virtual machine used for other purposes. If UTM is installed elsewhere, set `A7M3_UTMCTL`; if the guest was renamed, set `A7M3_VM`. The host uses Homebrew libusb; for a non-default install the dylib can be specified with `A7M3_LIBUSB`, and PMCA source kept elsewhere can be specified with `A7M3_PMCA_DIR`.

```sh
python a7m3.py serial-check
```

Connect the camera with Micro‑USB and set it to "Mass Storage". In the macOS top-bar "Virtual Machine Accessories" assign `ILCE-7M3` to UTM, then run `python a7m3.py status`. The camera must be the only target Sony device. The tool switches the USB mode through maintenance commands and hands the interface back to the Mac; the ordinary USB storage volumes are only the SD card and PMHOME.

## 3. Back up and build

First run one read-only QEMU test to verify the backup and readback payload; the ARMv7 kernel and rootfs in the paths below are supplied locally by you:

```sh
python a7m3.py qemu-test --read-only \
  --kernel .lab/armv7/vmlinuz-lts \
  --busybox .lab/armv7/root/bin/busybox \
  --sony-root "$sony_dev/nflasha7_unpacked"

python a7m3.py backup
```

`backup` saves and checks the BK4 settings backup, then reads the 300 MiB `/dev/nflasha15` and verifies the CRC of each of the 75 4 MiB blocks. It does not overwrite an existing complete backup or partial files. If you already have the original backup of the same camera body, you can copy `a7m3-live-usr-nflasha15.bin` and `a7m3-settings-backup.bin` into `.lab/` without reading again. Keep a separate copy of the complete original backup.

```sh
python a7m3.py build \
  --resource "$sony_dev/nflasha15_unpacked/share/app/string_simplifiedchinese.uxc" \
  --title '我的相机/固件实验'
python a7m3.py check
python a7m3.py qemu-test \
  --kernel .lab/armv7/vmlinuz-lts \
  --busybox .lab/armv7/root/bin/busybox \
  --sony-root "$sony_dev/nflasha7_unpacked"
```

The title must be "four Chinese characters/four Chinese characters", keeping the UTF‑8 byte length and the original file layout; first confirm in the [QEMU menu experiment](ui.md) that the font can display it. The build needs no USB and generates `a7m3-4.04-usr-custom.img` and `patch.json`. QEMU checks this specific payload in an isolated ARM Linux virtual machine; the test uses disposable files, not the real camera. After every rebuild with a changed title, run the complete `qemu-test` again.

## 4. Write and read back

```sh
python a7m3.py verify-original
python a7m3.py flash --write-device
# Power off and disconnect USB, power on again, and check the title on the first page of Shooting Settings 1 in the Simplified Chinese MENU.
# Then reconnect to UTM and restore mass storage mode:
python a7m3.py verify
```

Before writing, the model, internal firmware build ID, original backup, partition capacity, partition header, original bytes of the target sector and the QEMU record are checked. Only one 512-byte sector is written, followed by a sync and readback; if the write or the immediate readback is abnormal, the payload attempts to write the original bytes back. **Do not power off or unplug the cable during the write.** If the command is interrupted or fails, first read back to check the state; do not retry the write directly. If the camera cannot boot or enter USB maintenance mode, this tool cannot recover it.

## 5. Restore

```sh
python a7m3.py restore --write-device
# Power off and disconnect USB, power on again and reconnect:
python a7m3.py verify-original
```

Keep the `patch.json` from the time of flashing, the original backup and the QEMU verification files. Restore only accepts a target sector that exactly matches the modified version from that time. To switch to another set of titles, first restore the original, restart and verify, and then build the new modified version. If the USB switch times out but a write was never reported, check the virtual machine and cable state; if a power-off restart is needed, first follow [Sony's instructions for disconnecting USB](https://helpguide.sony.net/ilc/1720/v1/en/contents/TP0001629824.html) to make sure the access lamp is off.
