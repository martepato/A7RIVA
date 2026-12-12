> This page records the previous SD import/delete integrated package. The current v0.01 is the [FL7 Wet Plate B&W full package](wet-plate-release.md); for the Save/Delete page numbers and the module and menu hashes, the new notes are authoritative.

# Sony A7M3 v0.01 full integrated package: deletable looks and instant SD import

This package keeps FL through FL6, independent parameters, the five-point curve, post-capture grain, positive and negative halation, positive and negative vignette, and JPEG L/M/S support, and adds importing a selected file from the SD card, adding independent looks, confirmed deletion and dynamic name display. The public version is still v0.01; internal transaction versions are not released separately.

## First use: confirm the state of the camera body first

- **Pure stock ILCE-7M3 4.04:** there is currently no verified first-install procedure. Sony's [official 4.04 updater](https://www.sony.com/electronics/support/software/00257843) is for installing the stock system software; a successful upgrade does not by itself add this project's "Import from SD card" menu.
- **This project's Creative Look module already installed:** open MENU → Camera Settings 1 → page 14; if "Import from SD card" is already there, you can use recipes directly with the steps below. If this entry is missing, you cannot judge from the version number alone whether the update tools in the package can be used.

First-install acceptance needs to start from a stock 4.04 body that has never had this project installed, using a supported installation method; after a cold boot, check the menu entry, import a sample, save, and remove power and restart to confirm the recipe is still there, and finally take a test JPEG and play it back. Upgrade records from an already-modified body cannot substitute for this acceptance.

## On-camera use

On Windows or Mac, the [SD recipe tool package](../dist/Sony_A7M3-SD-Recipe-Tool.zip) can be used to validate and copy recipes. The package includes six film looks and operating instructions.

1. Copy `recipes/Portrait-grain-1.a7look` to the root directory of the camera's SD card. Without a card reader, you can connect the camera to the computer in "Mass Storage" mode to copy it, then eject safely and unplug USB.
2. MENU → Camera Settings 1 → page 14; enter via "Import from SD card", at the same level as "Creative Look". Select the file with the left/right keys, check the file name, confirm the import, then confirm again; it has succeeded only when you see the separate "Complete" prompt.
3. Without a restart, enter "Creative Look"; "Portrait Grain 1" (`人像颗粒 1`) is immediately added at the end of the drop-down list. That name is also shown once it is selected. You can switch looks consecutively without saving each time in between; after adjusting, to keep the final selection and parameters, do Save → Confirm and see Complete.
4. To delete, first select that look, choose "Delete" on page 4, check the name and confirm. Cancel does not delete. The original FL through FL6 can also be deleted; after deletion they disappear from the list and stay that way; the SD card file is not deleted. With the matching `.a7look` they can be re-imported as independent looks. Deleting a menu item does not remove its underlying color algorithm.

The file name can be changed freely, but the extension must be `.a7look`; the content must conform to the `A7FL-LOOK/1` JSON format, and changing only the extension is not enough. Each added recipe contains a stable ID, a display name, a base FL and the full 16 parameters, has its own save record, and does not overwrite the original FL. Old `A7FL-PATCH/1` parameter-override files are not the added-look format and should not be used at this entry. At runtime up to 16 custom looks are supported; filling to the limit has not yet been verified item by item on the camera. For the detailed format and development record see `docs/look-recipes.md`.

The example uses the FL6 color base and grain 1, with the other values written explicitly in the file; it creates a new look and does not modify the built-in FL6. What is imported is a recipe; it cannot be used to import a new image algorithm or an arbitrary LUT.

## Package contents

- `a7fl.so`: the current integrated module, installed on the development camera and fully read back.
- `locales/`: Chinese and English incremental patches that generate the current menu from the previous public six-look edition's menu resources.
- `tools/apply_release_locales.py`: generates the menu resources offline; `source/`: the complete project source matching the manifest commit, with build and staged-deployment tools.
- `recipes/`: test recipes for added independent looks; `docs/`: usage notes, historical verification and the simulated color chart.
- `release-manifest.json`, `SHA256SUMS`: version, source commit and file checksums.

After unpacking, run `shasum -a 256 -c SHA256SUMS`. To rebuild the menu resources:

```sh
python3 tools/apply_release_locales.py \
  --baseline-dir /absolute/path/to/previous-v001-six-look-locales \
  --output-dir /absolute/path/to/new-custom-look-locales
```

The generator checks the pre-image hashes and writes only to a new local directory; it does not flash the camera. The SHA-256 of the current Chinese and English menus are `abd89f064761b234623e603a461588f7433dbf1a282e669d413866ac26a7d33b` and `36bed3b1be93c6fc1ecea704ea487d4baec315543a599e7d01846e87b59feb42` respectively.

## Installation and verification scope

This is a full feature package, not Sony officially signed firmware or a one-click installer with no prerequisites. It depends on this project's loader, matching 4.04 stock resources, the menu, and this machine's backup evidence. Neither direct installation on stock 4.04 nor an A7C port has been accepted. Do not rename `a7fl.so` and put it on the card to pass it off as an official upgrade file.

The current development camera was installed through the step-by-step upgrades for SD import, independent looks and the name fix. The source tool for the last step is `source/deploy_live_list.py`, strictly bound to the previous module a6545d13 and local evidence; it cannot be replayed directly against old public versions. A cross-version installation should first read the current module, languages and settings, build a migration package against the matching pre-image, back up, preflight, write and fully read back, and then do cold-boot acceptance. The recipe library A7CU is independent of the original six A7FL looks, and the installation preserves the configuration. The package does not contain personal settings, photos, complete stock firmware, partition backups or virtual machine images.

Development camera acceptance on 2026-11-16: selecting a file from SD, confirming the import, the added independent item, delete cancel and confirm, retention across reboot, and the names in the drop-down and after selection were all normal. The current module hash is `30474345352eaed6b1feb8f33e389278febaeb6c3fc493dc2355ab560ca591a4`; the full readback matches, it runs without errors, and the bytes of the original six looks' dual slots are unchanged. After testing ended, the user switched looks of their own accord or left the selection unsaved; no claim is made that the currently saved selection is still a custom look.

L/M/S final-image results carry over from the previous edition's real-shot verification with the same kernel; this round's new acceptance covers the menu, import, deletion and name saving. Post-capture effects are limited to the verified full-frame 3:2 JPEG L/M/S; RAW, live grain/halation/vignette, APS-C and 16:9 have not been verified. Sharpness, Sharpness Range and Clarity are only confirmed to be adjustable and saved; no exact match to any brand's colors is promised. Please wait until post-capture processing finishes; strong combined effects can lengthen the save time noticeably.

## This full package update

Supports deleting the original FL through FL6, immediately updating an already-opened list after an SD import, and consecutive look switching without saving first. Instant display and consecutive switching have been verified on the development camera; a read-only check confirmed that the deleted state of the original FL2/FL3/FL4 and the three re-imported independent recipes were saved, the module has no errors, and the dual-slot bytes of the original six looks' parameters are unchanged. At the end of testing the final selection was still unsaved; this readback cannot be taken as evidence that the final selection was saved.

`recipes/defaults/` provides zero-adjustment recipes for the six base color looks (Sharpness Range is 3); they are not a snapshot of the development camera's personal parameters. Copy the `.a7look` files you need to the card root to import them; names may repeat, recipe IDs may not. Modifying an already-imported file does not automatically sync the recipe in the camera.

When an original FL is deleted, the independent library is upgraded from schema 1 to a same-length schema 2 that records the deletion bitmap. The current version reads both formats compatibly; old modules cannot interpret schema 2. Rolling back must be handled together with the matching configuration backup; it is not enough to swap back the old module. The public package does not contain personal parameters or camera body backups. Existing matching Chinese and English menu resources do not need to be regenerated.
