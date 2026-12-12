> The current v0.01 adds **FL7 Wet Plate B&W** and an independent post-capture B&W switch for each look on top of the six looks below. See the [full package notes](wet-plate-release.md) for details. The six-look color chart below still shows the original color recipes and does not include FL7; post-capture B&W has been verified with real shots for JPEG L/M/S.

# A7 III 4.04: stock versus the six-look integrated edition

The current public entry point is the [v0.01 six-look integrated edition](https://github.com/robinshie/Sony_A7M3/releases/tag/v0.01). The six-look integrated edition adds FL4, FL5 and FL6 on top of r16, keeps the original three color looks and the menu, and extends the post-capture effects to JPEG L/M/S. Internal build numbers are used to locate differences; user on-camera acceptance is complete, the same v0.01 entry point is used, and users only need to look at this edition's feature list and applicable baseline.

| Feature | Sony stock 4.04 | Previous three-look edition (r16) | Six-look integrated edition |
| --- | --- | --- | --- |
| Stock "Creative Style" | Stock menu and options | Kept, with "Retro Wardrobe" added | Same as r16 |
| Separate "Creative Look" | No such project menu | Off, FL, FL2, FL3 | Original options + FL4, FL5, FL6 |
| Adjust, confirm, cancel and restore on reboot | Each feature uses the stock menu | Three FL looks saved independently | Six looks saved independently; can read in the old three looks' parameters |
| Contrast, Highlights, Shadows, Fade, Saturation | Set separately via stock features | Used in the Creative Look live view and capture paths | Carried over, with three new LUTs |
| Five-point curve | No project five-point curve | Black Point, Dark Tones, Midtones, Light Tones, White Point | All six can be adjusted independently; the new looks shoot normally; the curve effect awaits a separate comparison |
| Grain, positive/negative halation, positive/negative vignette | No project post-capture controls for these three | Full-frame 3:2 JPEG L accepted; does not change RAW or live view | Full-frame 3:2 JPEG L/M/S real shots and final-image comparison pass; applied post-capture |
| Sharpness, Sharpness Range, Clarity | Set separately via stock features | Adjustable and saved in this menu | Carried over; not verified to change the image |
| Update scope | Sony official full update package | Project upgrade for a configured r15 halation edition | Replaces only the module, from the previous six-look edition and schema 6; no direct-install package for stock yet |

## New color looks

![Simulated color chart of Sony A7 III stock and the six Creative Looks](images/classic-look-comparison.png)

Generated in an assumed YCbCr display model using the same synthetic color chart, each look's default adjustment values and the integrated edition's real preview LUTs. This image is a simulated comparison, not on-camera JPEGs; it does not include the lens, the sensor, the real ISP, or post-capture grain, halation and vignette.

| Look | Character | Suited to |
| --- | --- | --- |
| FL4 Classic Negative | Cooler shadows, warmer upper range, richer midtone color | Street, fashion and retro scenes in daylight |
| FL5 Classic Documentary | Lower saturation overall, more pronounced blue-green shadows, restrained highlights | Documentary, street scenes, overcast days |
| FL6 Natural Portrait | Soft contrast, slightly warm skin and highlights, highlights held back | Portraits, soft light and light-colored clothing |

All three are project color looks, modeled respectively on the feel of [Fujifilm Classic Neg.](https://www.fujifilm-x.com/global/products/film-simulation/classic-neg/), [Classic Chrome](https://www.fujifilm-x.com/global/products/film-simulation/classic-chrome/) and the [Hasselblad Natural Colour Solution](https://www.hasselblad.com/learn/hasselblad-natural-colour-solution/). The factory colors, the original FL1–FL3 and the new looks can be compared on the same simulated color chart. The generation method is described below; for the actual result, in-camera JPEGs with fixed exposure and white balance are authoritative.

## Build and acceptance

For the write and cold-boot acceptance of the current L/M/S version see the [size adaptation record](jpeg-size-adaptation.md).

2026-11-15: the previous six-look candidate was written to the development camera, and the module (124,980 bytes) and the Chinese and English resources all read back fully identical. The original two configuration slots and two working records were preserved byte-for-byte. The user confirmed that the six entries, shooting and playback with the three new looks, independent saving of parameters and retention across reboot are normal; the readback confirmed it is resident without errors.

Module SHA-256 for this round: `5fb33e6955b81e02144463e6fb7e09aaa042b3e4df536fd9523854a91d2fa6d5`. The upgrade uses `deploy_six_looks.py`, which verifies the r16 pre-image file by file, keeps the old files and a separate journal, and writes only after verifying that the current settings can be migrated. An executed package cannot be replayed. Only the one public version name v0.01 is used here; installation transaction numbers are used to trace evidence.

Use the existing r16 build inputs and append `--six-looks`. First run `research/native_fl_classic_strings.py` to generate the added names, then verify the language resources with `research/native_resource_fixture.py --classic-looks --before .lab/native-fl-vignette-strings --after .lab/native-fl-classic-strings --usr "$SONY_USR"`. For the full r16 prerequisite inputs and dependencies see the [vignette record](vignette.md). The output `.lab/native-module-six-looks/` is separate from r16.

Offline acceptance checks that the three original color tables are restored byte-for-byte for Off, that the six parameter sets are independent, and the migration of the old 128-byte settings. The new format also uses 128 bytes; after the first confirmed save, old versions do not support the new format. Rolling back requires keeping the pre-upgrade settings and working records. The QEMU tests use the stock menu components and a simulated capture path.

The build report keeps `ready_for_staging=false`; the dedicated six-look installation path separately checks this candidate's full test evidence and the accepted r16 pre-image, and it is not rewritten as accepted on the real camera. On-camera acceptance must at least check that the old FL1–FL3 settings still exist; shoot four full-frame 3:2 JPEG L frames of the same scene with "Off, FL4, FL5, FL6" at fixed exposure and fixed white balance; check that the new looks really change live view and the JPEG; save different values for each of the three new looks, then remove power, restart and check. Only after passing is v0.01 overwritten with a single package containing the current features. Direct initial installation on stock 4.04 is a separate deliverable; the current public package needs a [matching existing loader and project installation baseline](release-workflow.md).

Color chart comparison: after installing Pillow, run `python3 research/classic_look_preview.py --build .lab/native-module-six-looks --output .lab/classic-look-comparison.png`. It compares the color looks in an assumed YCbCr display model using the same synthetic input and the real preview LUTs from the build; it does not include the lens, the sensor, the real ISP or post-capture texture.
