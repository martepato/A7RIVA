# Sony A7 III 4.04 Menu Experiment

Chinese menu modification, QEMU verification and local USB update tools for the Sony α7 III (**ILCE-7M3**) 4.04. The example changes "Image Quality/Image Size" (`影像质量/影像尺寸`) to "My Camera/Firmware Experiment" (`我的相机/固件实验`). This change has been flashed on one real camera, followed by a power-off restart, visual confirmation of the menu and a USB readback.

**Current release: [v0.01 complete integrated edition · FL7 Wet Plate B&W](https://github.com/robinshie/Sony_A7M3/releases/tag/v0.01).** Adds a standalone FL7 high-contrast black-and-white JPEG look, plus a "Wet plate B&W (after capture)" switch for each existing/imported look, off by default. Keeps FL–FL6, independent parameters, the five-point curve, grain/halation/vignette, same-level SD import, delete, dynamic names, the live list and continuous switching; it is still the same single complete package, and no separate r version is released.

**Download contents:** the integrated module, cumulative Chinese and English menu patches and the incremental patches against the previous version, the offline generator, complete source code, public recipes, instructions and checksum files. See [Usage and installation scope of this release](docs/wet-plate-release.md) and [Wet plate build and tests](docs/wet-plate-jpeg.md). It depends on the matching project loader, resources and deployment pre-images; it is not a one-click direct installer for stock firmware.

**Verification status:** L/M/S black-and-white real shots with the new kernel module and the JPEG checks passed; the complete package install readback passed, with the original configuration unchanged; the user confirmed that FL7, the B&W switch and persistence across restart work correctly. The final post-restart status readback was postponed at the user's request because of a USB error, and the manifest states this truthfully. Post-capture processing has been verified for full-frame 3:2 JPEG L/M/S; RAW, live black-and-white, APS-C and 16:9 are outside the scope of this round. Sharpness Range, Clarity and similar items cannot be assumed to affect the picture merely because they can be saved.

![Simulated color chart of the Sony A7 III stock look and the six creative looks](docs/images/classic-look-comparison.png)

Same input color chart and default adjustment values, simulated with the integrated edition's preview color table; not real-camera JPEGs. For details see [Feature and color comparison](docs/edition-comparison.md).

| What you want to do | Start here |
| --- | --- |
| Use the Windows/Mac/Linux Chinese GUI to edit recipes, copy to an SD card and verify the complete package; the development branch contains the experimental first-install entry | [Cross-platform A7M3 Tool and beginner steps](tool/README.md) |
| Experimental backend for first install on stock 4.04, real activation, Windows USB and the remaining on-camera acceptance | [First-install candidate record (not yet accepted on a real camera)](docs/stock-first-install.md) |
| View menus in QEMU, adjust the display and try changing titles | [QEMU menu experiment](docs/ui.md) |
| Check the integrated edition, review the update flow, open QEMU and learn the official Sony update steps | [Operating steps and flowcharts](docs/release-workflow.md) |
| Compare stock 4.04, the current v0.01 and the FL1–FL6 integrated edition | [Feature and color comparison](docs/edition-comparison.md) |
| View the "Retro Wardrobe" stock menu and recipe patch (the v3 name and positioning fix has been flashed and passed restart acceptance) | [Creative Style experiment](docs/creative-style.md) |
| Continue developing the complete film algorithm and research in-camera image processing entry points | [Algorithm development TODO](TODO.md) |
| Generate the FL approximation experimental 3D LUT, preview photos and run quick tests | [FL local algorithm](docs/fl-look.md) |
| Export, edit and preview the six-look recipes and generate import candidates | [Six-look recipes](docs/look-recipes.md) |
| Load/restore on a real camera the FL approximation trial table switched from the Mac | [Real-camera FL trial](docs/native-fl.md) |
| Native "Creative Look" menu, five LUT adjustments and saving (camera body operation and readback verified) | [In-camera menu module](docs/native-creative-look.md) |
| Reproduce the stock ARM tests of the extended Gamma control interface | [In-camera color interface research](docs/color-interface.md) |
| Build and verify the RW icon fix for Retro Wardrobe | [Icon fix](docs/style-icons.md) |
| Build images, back up, flash, read back or restore locally | [Real-camera operations manual](docs/updater.md) |
| See the test coverage and the official updater's limitations | [Validation record](docs/validation.md) |
| Research stock kernel boot and the boot image | [Stock boot experiment](boot-lab/README.md) |

The local tools build a complete 300 MiB `/usr` partition image from this camera's original backup. The example image differs by **44 bytes**, and on the real camera only the single **512-byte sector** containing them is written. This is not a whole-camera flash image, and no Sony officially signed DAT is generated. Both the image build and the QEMU menu experiment can be completed without connecting a camera.

The repository contains only source code, documentation and patches. Obtain the original 4.04 from the [Sony website](https://www.sony.com/electronics/support/e-mount-body-ilce-7-series/ilce-7m3/downloads); the required firmware, fonts and icons are all read from your local copy. Keep camera settings backups, partition images, virtual machines, build artifacts and logs in the ignored directory `.lab/`, and do not commit them to GitHub.

The project source code is under the [MIT License](LICENSE). The [machine patch](boot-lab/a7m3-qemu.patch) and [Cocoa patch](boot-lab/cocoa-retina-fit.patch) for QEMU follow the [GPL-2.0-or-later](licenses/GPL-2.0.txt) and [MIT terms](licenses/QEMU-Cocoa.txt) of their respective upstream files.
