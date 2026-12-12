# Real-camera FL approximation trial version

For the later in-camera menu integration and the current installation status see the [real-camera Creative Look module](native-creative-look.md). This page keeps the early experimental flow in which the Mac loads the LUT.

Early experiment on 2026-11-11: `native-fl-inspired-v0` was loaded through the maintenance interface onto this project's ILCE-7M3 4.04, and both the direct read and the complete BK4 snapshot match the candidate table. **In this trial version the Mac switches the in-camera color table; it does not include the real-camera "Creative Look" menu or the eight adjustments.** It is not the A7 IV stock FL, and the first version is not required to match its colors exactly.

## How to use it now

Wait for the camera's access lamp to go out and then unplug USB; keep the camera powered on and in the current shooting style, and shoot and play back JPEGs normally. There is no need to look for a new FL menu. The first round only verified the current shooting mode; movies, other styles, continuous shooting and long-duration use have not been accepted.

This version replaces the content of stock table 0, so modes using the same table may be affected together; it does not yet have an independent enable state. The existing RW menu, icons and the +1, −1, −1 recipe were not modified.

No `saveBackup` persistent save command was sent. **Whether it is retained after power loss is unverified, and it also cannot be assumed that a restart always reverts it automatically.** To turn the effect off, use the restore command below.

## Quick build, load and restore

Use Python 3, the existing ARM GNU/QEMU environment and the already configured UTM/PMCA USB channel. Firmware, settings and results all stay in `.lab/`; do not commit them.

```sh
python3 a7m3.py lut-snapshot

python3 research/native_fl.py \
  --snapshot /absolute/path/to/verified-original-settings.bin \
  --avcam "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha3_unpacked/av-cam.bin" \
  --pmca "$A7M3_PMCA_DIR" \
  --out .lab/native-fl-new

export A7M3_LUT_EXPERIMENT="$PWD/.lab/native-fl-new"
python3 a7m3.py fl-apply --write-device
python3 a7m3.py fl-status
python3 a7m3.py fl-restore --write-device
```

The prepared package must be built from the stock LUT snapshot taken before the experiment; it cannot be built on top of a snapshot with FL already enabled. Use a new directory each time the recipe changes. The build automatically runs the stock machine-code QEMU tests; before loading it checks the hashes of the source, recipe, inputs, ELF, logs and candidate settings, and verifies the camera body's internal version and the previous values of the four tables. The restore package should always be kept.

`fl-apply` writes only property `0x30004`; the interface transfers the complete 1280 bytes, of which 1115 bytes differ this time and the final 65 bytes are unchanged. The other three LUTs must match the stock backup. Before every write the current complete BK4 and the transaction log are first saved to disk; on a write failure or a readback mismatch it attempts to restore the original values. An unknown previous value stops the operation; nothing is overwritten blindly. If USB is interrupted completely, it may still be necessary to reconnect and run the restore.

## Approximation algorithm and limits

`research/native_fl.py` uses the existing `recipes/fl-inspired-v0.json`: tone curve, color matrix, overall desaturation and per-hue adjustments in the green/cyan/blue directions. Each stock node is first expanded according to the nonlinear chroma coordinates in the stock SD branch, the recipe delta is then computed in an assumed display RGB model, and finally the result is compressed back into the in-camera 5×9×9, three-plane format.

The color space uses an experimental interpretation of Rec.709-like Y/Cb/Cr and display RGB; the stock compress/expand functions have been executed and verified, but the color space, transfer function and hardware interpolation of the whole ISP have not been measured. It is not an exact sRGB Cube to Sony LUT converter. Nodes outside the RGB gamut only receive the recipe delta, and RGB clipping error is not written into the stock calibration table.

The blend strength of this version is 0.65; the maximum per-node deltas relative to the stock values are 8, 12 and 12 code units respectively, and the final range is limited to −64...63. Strength zero returns a stock table that is byte-for-byte identical. No sharpening, clarity, grain or halation was added, and RAW files were not modified as if they were RGB.

## Existing evidence

- Stock code: 103,680 node packing checks, 180 generate/copy checks, 512 selector checks, 8 register RAM segment copies and 8,194 chroma compress/expand checks passed. QEMU does not emulate the Sony ISP.
- Host checks: 5 approximation algorithm tests and 8 transaction and failure-recovery tests passed; with a real BK4 as offline input, the complete file is identical after a load/restore round trip, and all 26,642 properties were checked. This part uses a fake camera and is not a USB write.
- Real-camera diagnostic: first only 27 chroma data bytes were changed. The user reported seeing a color change when shooting; the baseline and diagnostic JPEGs have been retrieved. The two shots were taken a long time apart and used auto white balance, so they cannot be used to calibrate color precisely. The diagnostic table was subsequently restored and read back identical.
- Real-camera FL v0: the 1115-byte candidate change has been loaded, and the direct read of the four tables and the complete snapshot check passed. Finished photos from this FL version have not yet been retrieved, and the user's "that's ok then" is not treated as complete image-quality or restart acceptance.

Next priorities to fill in: real JPEG shots with this version, confirmation of normal color after turning it off from the Mac, an in-camera same-level menu and independent switch, independent table storage, the eight adjustments, and persistence across power loss. Keep the independent menu and existing parameter behavior of "Retro Wardrobe".
