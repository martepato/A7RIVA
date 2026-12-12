# Wet plate B&W JPEG post-capture processing

This feature adds a standalone FL7 Wet Plate B&W to the existing "Creative Look" on A7M3 4.04, and provides a "Wet plate B&W (after capture)" switch for the original FL through FL6 and for independent looks imported from SD. Existing looks default to Off on the first upgrade, and their colors, curves, grain, halation, vignette and deletion state are kept. FL7's B&W processing is always on, and its other parameters can be adjusted; once deleted it does not reappear at every power-on.

This is a high-contrast digital B&W effect with blue-leaning sensitivity weights, not a full simulation of chemical wet plate photography. It only changes the pixels before JPEG encoding; it does not require live view to turn B&W, and does not modify RAW.

## Use

Go to MENU → Camera Settings 1 → page 14 → Creative Look, select FL7 Wet Plate B&W in the look list, and choose "Save → Confirm" on page 4. At the end of page 3 is "Wet plate B&W (after capture)"; other looks can switch it independently, and for FL7 it is fixed On. The Delete entry has moved to page 5; the SD import entry at the same level is kept.

The scope actually verified so far is full frame, 3:2, JPEG L (6000×4000), M (3936×2624), S (3008×2000). After a shot, wait for the access lamp to go out before taking the next. Wet plate processing needs extra time; with effects such as grain and halation the times add up. Other aspect ratios, crops, continuous shooting and video are not covered by this round's verification.

## Processing and saving

It reuses the verified post-capture image ownership and cache synchronization flow: after grain, halation and vignette, the actual UYVY source frame is processed pixel by pixel and then handed back to the stock scaling/JPEG encoding. B&W luminance uses weights of 10% red, 32% green and 58% blue with a fixed high-contrast piecewise curve, and chroma is set to neutral. M/S use the actual source canvas and output size, leaving the inter-row padding area unchanged.

The existing six-look A7FL settings record is still schema 6, 128 bytes; the B&W switches go into the independent A7CU dual slots, which are upgraded to schema 3, with the file length still 2848 bytes. At startup FL7 is appended only once, keeping the existing independent looks and the current selection. Old modules cannot read schema 3; when rolling back, the matching pre-installation configuration backup must be used, and swapping in the old module alone is not enough.

The existing `.a7look` import format is still A7FL-LOOK/1, and the file syntax has not been extended with a B&W switch; imported looks default to Off, and it can be set and saved in the camera.

## Build and verification

The implementation is in `payloads/a7-wet-plate.h`, `payloads/a7-fl-module.c`, the independent recipe library and `research/kernel_probe/capture_wet.c`. Private stock files, photos and camera backups are stored only in `.lab/`, which is ignored by Git.

1. Build the dedicated kernel with `research/capture_kernel_probe.py build --route wet`, keeping the image size, ownership and cache checks. It uses a different callback identifier from the old temporary module.
2. After the kernel's temporary self-test and control-bridge verification, take real L/M/S shots. `capture_wet_fetch.py` checks the before/after samples of the same frame, and `capture_wet_jpeg_test.py` checks the downloaded JPEGs' dimensions, neutral chroma across the whole image, and sampled source luminance.
3. `native_wet_integration_test.py --kernel <same kernel directory>` compiles the full module containing that kernel and runs the stock ARM menu-node, switch, save and cold-boot recovery tests. It is not equivalent to on-camera button/display acceptance.
4. `native_wet_finalize.py --bridge <on-camera control bridge proof> --catalog-snapshot <pre-installation read-only recipe catalog>` verifies the hashes of all source files and artifacts, tests preservation of the existing library and the FL7 append, and allows binding only after the real JPEG evidence passes.
5. After passing the update core for the current exact pre-image and the host fault tests, `deploy_wet_plate.py` generates the private candidate. The installation order is Simplified Chinese language, English language, feature module; each file is independently preflighted, backed up, written and fully read back; the four original configuration files and the two independent library files are preserved during installation.
6. After installation, remove power completely, then do acceptance of the on-camera menu, the switch, JPEG, and save/restore. Until this step is complete, the stable v0.01 release asset is not overwritten.

The internal update number is used to constrain the pre-image and the journal; it is not a separate public r version. This upgrade path is only for this machine, which already has Creative Look installed and whose current module SHA-256 is `30474345352eaed6b1feb8f33e389278febaeb6c3fc493dc2355ab560ca591a4`; it is not a first-install tool for pure stock 4.04.

## On-camera test progress on this machine (2026-11-18)

The L/M/S real-shot source samples from the same kernel passed the pixel check against the JPEGs; the full menu package has been installed and read back file by file, and the original six configuration files were unchanged byte-for-byte during installation. The user then confirmed that FL7 B&W, the B&W switch on existing looks and saving across reboot are all normal. The last read-only status query after the reboot hit a USB pipe error and is to be read after the port is reconnected; this state is recorded separately from the menu/photo acceptance the user has already completed. This time the same v0.01 is updated with the full package, and the deferral of the final status readback is kept in the release manifest.
