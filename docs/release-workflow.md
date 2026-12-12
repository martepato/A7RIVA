# Current v0.01: FL7 Wet Plate B&W full integrated package

For download and installation scope, the [current full package notes](wet-plate-release.md) are authoritative; for the build, the same-kernel L/M/S real-shot verification and the update steps see the [wet plate workflow](wet-plate-jpeg.md). This time v0.01 is kept: the same-named ZIP overwrites the old package, main and the tag are updated, and no separate r is released. The content below is kept as a record of historical versions; its old hashes, old page numbers or old pre-images must not be applied to carry out this update.

Public packaging uses `tools/package_wet_release.py --acceptance <local user acceptance record> --out <output directory>/Sony_A7M3-v0.01.zip`. The tool verifies the actual installation readback, configuration preservation, same-kernel JPEG evidence, and the user's menu/switch/cold-boot confirmation, and requires that the source is committed and the working tree is clean. The final post-reboot status readback is still deferred; the manifest and the body text record this explicitly, and no machine acceptance is fabricated. After uploading, download again and check the ZIP hash, and check that main, v0.01 and the manifest commit agree.

---

# v0.01 six-look integrated edition · JPEG L/M/S

The same-named full ZIP of [v0.01](https://github.com/robinshie/Sony_A7M3/releases/tag/v0.01) contains the auto-size module, incremental menu patches, source and documentation. The currently accepted upgrade starts from the previous six-look edition and schema 6 configuration and updates only the module; see the corresponding sections for the [installation requirements](six-look-release.md) and the [on-camera acceptance](jpeg-size-adaptation.md). The three-look edition workflow below is kept as a historical record.

---

# v0.01 / r16 positive and negative vignette: release, verification and update

The version number stays v0.01, and the same-named ZIP overwrites the old r15 halation asset. Adds "Vignette (Capture)" −9...+9: negative values darken the corners, positive values brighten them, 0 is off, and the center is preserved. FL, FL2 and FL3 are saved independently, and grain, halation, the five-point curve and the save Confirm/Cancel/Complete flow are kept. The manifest distinguishes it from old packages with `module_revision=r16` and `feature_revision=r16-vignette`.

Verified for **full frame, 3:2, JPEG large size L (6000×4000)**. The same kernel completed three shots at −9/0/+9 under fixed exposure, and each JPEG passed comparison against its own pre-encode samples. For the persistent version the user confirmed that the menu, the positive and negative vignette effect and retention of +9 across a reboot are normal; on re-check the module, the kernel and the saved values agree, with 2 shots processed successfully and 0 failed. r16 also fixes the previous generation's problem where startup failed and the Creative Look entry disappeared when the confirmed color table was retained.

Grain, halation and vignette are all post-capture processing and do not apply to live view or RAW. The combined effect has not yet been timed in real shots; wait for each shot to finish saving before taking the next. The existing halation −9/+9 adds about 23/25 seconds, and strength 9 of the old grain version about 9 seconds. Real-shot results for other sizes, continuous shooting and all levels are not yet covered. Sharpness, Sharpness Range and Clarity still only save their parameters; the visual effect of the five-point curve still awaits a separate comparison.

## Download and verification

1. Download **Sony_A7M3-v0.01.zip** from the [v0.01 Release](https://github.com/robinshie/Sony_A7M3/releases/tag/v0.01).
2. Run `shasum -a 256 Sony_A7M3-v0.01.zip` and check it against the Release body.
3. After unpacking, enter Sony_A7M3-v0.01 and run `shasum -a 256 -c SHA256SUMS`; everything should be OK.
4. The manifest should show `module_revision=r16` and `feature_revision=r16-vignette`. The module is 120,468 bytes, SHA-256 `9fcaf13e5bcc5914d5721d797f16c3b059dc6f9b0cb99c94eda7632176306fe8`.

The ZIP contains the accepted, read-back a7fl.so (with the post-capture grain/halation/vignette kernel embedded), the Chinese notes, the version manifest, the verification and workflow documents, and the checksum files; the source is provided by the same v0.01 tag. The asset does not contain stock language files, photos, settings backups or packages bound to this machine. The old Package Library GUI only knows r5/r6/r7 and cannot verify r16.

## Update route for the experimental camera

The upgrade requires the exact pre-image of the **r15 halation upgrade edition**: module SHA-256 `a44876fb9136b4fe31c9d82ad143bf87d9b10c3d05fc8b0ba77f0348a6c3324d` with the corresponding language resources and the existing loader. The new Chinese and English entries for "Vignette (Capture)" have to be generated from local stock resources, and then installed in the order Simplified Chinese, English, module. **Overwriting only the module from the ZIP is not enough to complete the upgrade.** Stock 4.04, r14, the grain-only r15 and earlier project versions cannot use this update directly; Sony's official updater cannot load this ZIP. Every device must obtain its own original data and a matching baseline; the public asset is not a universal initial installer.

Required environment: Python 3, PyUSB, the Sony-PMCA source and its dependencies, libusb; on Mac, UTM's A7 III USB Lab and a Micro-USB data cable. Building additionally needs the ARM GNU toolchain, QEMU, Clang, and legally obtained local Sony 4.04 stock resources. For environment setup and USB assignment see the [on-camera operation manual](updater.md); for resource generation and the kernel and menu build options see the [vignette record](vignette.md).

The deployment script is bound to this development environment's r15 halation readback directory and test evidence; it is not a universal tool that runs right after downloading the ZIP. In a configured development environment, after preparing this machine's old pre-image, the new vignette resources, the kernel self-test, the bridge and the three-level JPEG evidence:

```sh
# See vignette.md for the full build options; the candidate must already be verified.
python3 deploy_fl_vignette.py --build-dir .lab/native-module-vignette-capture
# Replace the path with the new package actually generated by the previous step; each package can be executed only once.
python3 deploy_fl_vignette.py --package /absolute/path/update-r16-vignette-PACKAGE \
  --host-identity-check --write-device
```

If UTM is not in the default install location, set A7M3_UTMCTL to point to utmctl; Python uses the environment with the full dependencies. When the model, version, pre-image or transaction does not match, stop and investigate; do not remove the checks. This machine has already completed r16 and this transaction cannot be executed again; the next candidate is re-bound against the current r16 module and language resources. Schema 5 reads old configurations compatibly, the new vignette defaults to 0, and the new format is written after a confirmed save; old versions cannot read schema 5, and rolling back needs the matching pre-upgrade settings backup.

```mermaid
flowchart TD
    A[r15 halation exact pre-image and this machine's backup] --> B[Generate vignette language resources and the verified combined module]
    B --> C[Bind same-kernel three-level JPEG and boot-recovery evidence]
    C --> D[Generate the new upgrade package and verify offline]
    D --> E[Micro-USB mass storage, assigned to UTM]
    E --> F{Model, version, pre-image, transaction match?}
    F -->|Yes| G[Back up and update Simplified Chinese, English, module in order]
    F -->|No| X[Stop and check]
    G --> H[Full readback, restore read-only, check configuration unchanged]
    H --> I[Cold boot, positive/negative vignette real shots, save and reboot check]
    I --> J[Read-only re-check of module and kernel, record acceptance]
```

## Use and on-camera acceptance

Go to MENU → Camera Settings 1 → page 14 → Creative Look and select FL3. Page 3 has, in order, Light Tones, White Point, **Grain (Capture), Halation (Capture), Vignette (Capture)**, Save. To verify vignette on its own, first set grain and halation to 0, set vignette to −9/0/+9 in turn, and Save → Confirm; shoot in M mode with fixed exposure, white balance and composition, keeping visible detail in the corners. Wait for each shot to finish saving before taking the next, compare the corners in playback, and check the last saved value after a reboot. Each of the three FLs saves the three parameters separately; this round's real-shot acceptance of the persistent version used FL3.

On this machine, retention of +9 across a reboot was confirmed, and after trying it out the user chose to save −9; the read-only check shows schema 5, generation 55, FL3 grain 0, halation 0, vignette −9, matching the running values. The previous slot, generation 54, retains +9. Kernel diagnostic=0, 2 shots processed successfully, 0 failed. For the full tests, boot-recovery events and acceptance record see the [vignette evidence](vignette.md).

## Regenerating the public asset

After committing the source, package using the accepted readback and the private acceptance record; the tool checks the fixed module and kernel identity, the evidence hashes, the on-camera acceptance and a clean Git working tree, and selects only the module and public documents:

```sh
python3 tools/package_release.py \
  --module /absolute/path/new-module-readback.so \
  --acceptance /absolute/path/acceptance-final.json \
  --out .lab/release-v001-vignette/Sony_A7M3-v0.01.zip
```

Do not upload this machine's upgrade directory, which contains the owner's settings, backups or transactions. The public ZIP is generated from the accepted module; after uploading, download it and check the hash, and confirm that the manifest's source commit, main and the v0.01 tag agree. The public version still keeps the experimental pre-release marking.

## Standalone QEMU UI model

An existing ELF can be opened with `python3 ui/run-ui.py --guest ui/build/fl-demo/a7m3-ui.elf`; for build dependencies see the [QEMU menu experiment](ui.md). The standalone UI model is not equivalent to the r16 resident module, and does not verify the ISP or real pixel processing. The native menu, save and boot-recovery tests are run by research/native_module.py; vignette straight-out-of-camera output is verified separately with real shots.

## Updating the stock system with the Sony tool

1. **Confirm the camera body and version.** Check the model label on the body, then look at the current version under "MENU → Setup → Version → Body". An applicable A7M3 on stock 4.03 or earlier can be updated with the steps below; if it is already 4.04 there is no need to update again. Do not try update packages for other models.
2. **Download and start the tool, without connecting the camera yet.** Confirm on Sony's corresponding page that your operating system is supported. On Mac, first open the camera driver DMG and run `SonyCameraDriver.pkg`; handle any system-extension or restart prompts according to the official instructions. Then open `Update_ILCE7M3V404.dmg` and run `SystemSoftwareUpdater`. On Windows, simply run `Update_ILCE7M3V404.exe`. If you get a driver permission prompt, follow the [Sony Mac installation instructions](https://www.sony.com/electronics/support/software/00257843).
3. **Prepare the camera.** Insert a fully charged NP-FZ100, remove the memory card, and detach the vertical grip (if any). On the camera, select "Mass Storage" under "MENU → Setup → USB Connection". Keep the computer on mains power and prevent it from going to sleep during the update.
4. **Connect USB when prompted.** Turn the camera on and connect it directly to the computer with a data cable. Once the USB mode prompt appears on the camera, click "Next" in the updater and check the current version and the version after the update; continue only when both the body and the target version check out. If writing has not started and the tool has not recognized the device, first check the USB mode, the data cable and the USB port on the computer, then troubleshoot according to Sony's corresponding page.
5. **Wait for completion.** Once the update starts, the camera restarts automatically and shows progress. Do not unplug USB, remove the battery or power off. Wait until the camera has started again, the LCD is back and the updater lets you click "Finish"; unplug USB only after clicking it. If the update does not complete or reports an error, follow the troubleshooting instructions on the [Sony Mac](https://www.sony.com/electronics/support/software/00257843) or [Sony Windows](https://www.sony.com/electronics/support/software/00257839) page.
6. **Re-check the version.** Under "MENU → Setup → Version → Body" on the camera, confirm that it is 4.04. This result means the stock system update is complete; it does not mean the project's r16 is installed.
