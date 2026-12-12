# Sony A7M3 v0.01 full integrated package · FL7 Wet Plate B&W

This package integrates FL through FL7, independent parameters, the five-point curve, JPEG L/M/S post-capture grain / positive and negative halation / positive and negative vignette, SD import, deletion, dynamic names and the instant list. It adds the standalone "FL7 Wet Plate B&W" and a "Wet plate B&W (after capture)" switch for each existing look. It continues to use v0.01 and the same-named full ZIP; no separate r version is released.

## On-camera use

MENU → Camera Settings 1 → page 14 → "Creative Look".

- **Shoot B&W directly:** select FL7 Wet Plate B&W, go to page 4 "Save → Confirm", and shoot JPEG after you see Complete. B&W is always on for FL7.
- **Add B&W to an existing look:** select an original or imported look, set "Wet plate B&W (after capture)" at the end of page 3 to On, and Save → Confirm. Turning it off and saving again restores that look's color output. Each look is saved independently, and the default is Off on the first upgrade.
- **Live view:** it can stay in color; B&W is applied after capture, before JPEG encoding. This switch does not modify RAW.
- **Delete:** select the look, page 5 "Delete", then Confirm or Cancel. The original FL through FL6, custom looks and FL7 can all be deleted; once deleted, FL7 does not reappear at every power-on.
- **SD import:** put the recipe in the card root, choose the `.a7look` from "Import from SD card" at the same level as Creative Look, check the file name and confirm. After the import completes it appears in the list immediately and you can switch consecutively; the final selection and parameters still need to be saved.

Tested so far in real use: full-frame 3:2 JPEG L (6000×4000), M (3936×2624), S (3008×2000). Wait for the access lamp to go out after each shot before taking the next; stacking several post-capture effects lengthens the save time. RAW, live B&W, APS-C, 16:9, video and continuous shooting are outside this round's verification scope.

## Preservation and compatibility

The upgrade keeps the existing six color looks, all parameters, the independent import library and the existing deletion state; it does not revive looks that have already been deleted. FL7 is appended as an independent look on first startup and takes one custom slot; the limit is still 16. When the space is full the installation migration refuses, and you must first back up and free a look slot; user recipes are not deleted without permission.

The original six-look A7FL configuration is still schema 6. The A7CU independent library is upgraded to a same-length schema 3 that records the B&W switches and the one-time FL7 append state; old schema 1/2 are read compatibly. Old modules cannot read schema 3 directly, and rolling back must use the matching pre-installation configuration backup.

`.a7look` still uses `A7FL-LOOK/1`, containing the ID, name, base FL and the original 16 parameters; the file name is arbitrary, but the content must be valid. The current file format has not yet added a B&W switch field; turn it on in the camera after importing and save. Recipes do not carry arbitrary algorithms or LUTs. `recipes/defaults/` contains the six zero-adjustment base recipes (Sharpness Range 3), not the owner's personal parameters.

## Package contents and verification

- `a7fl.so`: the integrated module, written and fully read back, with the B&W processing kernel that passed this round's real shots embedded.
- `locales/`: cumulative Chinese and English incremental patches that generate the current resources from the six-look edition's language resources; `locales/from-previous/`: incremental patches for upgrading from the previous SD import/delete edition's resources.
- `tools/apply_release_locales.py`: the offline resource generator; `source/`: the complete source at the commit the manifest points to, with development and staged-deployment tools.
- `recipes/`, `docs/`: public recipes, usage and build notes, and the six-look simulated color chart. The color chart does not represent FL7 real shots.
- `release-manifest.json`, `SHA256SUMS`: source commit, version, verification scope and file hashes.

After unpacking, run `shasum -a 256 -c SHA256SUMS` in the `Sony_A7M3-v0.01` directory. On Windows you can use the recipe GUI's full-package verification feature; the old GUI in the current assets only handles the original 16 recipe parameters and does not edit the new B&W switch.

To generate the new files from the exact language resources of the **previous SD import/delete edition**:

```sh
python3 tools/apply_release_locales.py \
  --baseline-dir /absolute/path/to/previous-custom-locales \
  --patch-dir locales/from-previous \
  --output-dir /absolute/path/to/wet-locales
```

The earlier six-look resources use the default `locales` patch directory. After verifying the input hashes the tool only generates local files; it does not connect to or flash the camera.

## Installation scope

This is a full feature package, not a Sony officially signed DAT, a one-click first installer for stock 4.04, or A7C firmware. You cannot upgrade by just copying `a7fl.so` to the SD card. It needs the project loader already configured, matching languages and a per-camera backup; the old module SHA-256 for this acceptance is `30474345352eaed6b1feb8f33e389278febaeb6c3fc493dc2355ab560ca591a4`.

The existing development environment uses `source/deploy_wet_plate.py`: bound to this machine's pre-image and test evidence, it backs up first, writes in the order Simplified Chinese, English, module, then does a full readback and cold-boot acceptance. Replacing only the module is not enough to add the new menu text. The script is not a universal installer that can be used on any camera right after download; for older versions the pre-image must be checked first, and the protective conditions must not be removed to force a flash. The stock first-install source is still experimental development and has not been tested on a stock camera; this package does not contain the experimental first-install payload or authentication material.

For the installation tools and the USB/UTM environment see `docs/updater.md`; for this build workflow see `docs/wet-plate-jpeg.md`. The full ZIP does not contain the owner's photos, configuration, partition backups, virtual machines, the complete stock package or private installation transactions.

## Evidence for this release

2026-11-18: the L/M/S real-shot source samples from the same kernel passed the check against the JPEGs, with 3 processed successfully and 0 failed, and all three JPEGs are black-and-white. The full package's module and Chinese and English resources were written and read back file by file; the original six configuration files are byte-for-byte identical before and after installation.

The user then confirmed: "FL7 B&W is normal, the switch on existing looks is normal, retained across reboot." The machine status query after the last reboot hit a USB pipe error and the user chose to read back later, so **no claim is made that the final runtime count/status readback was completed**; this is not the same thing as the installation readback and the user's real-shot acceptance, which are complete. The release manifest marks these three kinds of evidence separately.

Module SHA-256: `ece2cf2c868ddb66cc3c18265abcdc398909e4796cc3c7836e63c47eac99ae31`. Simplified Chinese resource: `1753d4bb32a1def8ba58b58804bf51224249f2191bdf30619fe31889c9b39be0`; English: `9ac34660932e91e8af98cc0e690180b26a522aed085e42fbf076e81d6a82bb4b`.

For items such as Sharpness Range and Clarity, the image cannot be claimed as verified merely because the parameter can be saved; nor does this project promise an exact match to any brand's film. Wet Plate B&W is a digital look simulation and is not equivalent to chemical wet plate photography.
