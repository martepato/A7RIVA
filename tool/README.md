# Sony A7M3 Tool · v0.01

A GUI shared by Windows, macOS and Linux, located in the repository's `tool/`. On start it automatically opens a browser window on this computer; no login, no file uploads. For recipe management the source version only needs Python 3.10+; experimental flashing additionally needs the USB libraries and the connection environment for the platform, see below.

**The development version is connected to a real experimental stock 4.04 install backend.** It includes per-camera backup, module/language staging, icon/config/loader activation, WBI handling and full readback. First install on a stock camera and Windows USB on real hardware have not been accepted; it must not be treated as a stable flasher. The old v0.01 full package does not apply to this entry; the dedicated `Sony_A7M3-Stock404-Experimental.zip` is required. The previously released GUI is still the recipe-management version and does not have the new capabilities described here.

This round of development did not connect to or modify the existing modified camera. A build that includes the candidate ships the dedicated ZIP and its SHA256 in `installer/`; without that directory only the GUI is provided and a matching candidate must be obtained separately.

## Experimental stock first-install entry

1. The native tool packages already include Python and the USB libraries; for the source package first run `python -m pip install -r requirements-usb.txt`. Recipe management does not need these extra libraries.
2. **Windows**: uses the libusb service-mode interface. The ordinary card-reader driver cannot complete the switch to service mode. Following the [Sony-PMCA-RE upstream service-mode notes](https://github.com/ma1co/Sony-PMCA-RE/blob/master/pmca/commands/usb.py), configure interface drivers for `054C:0C02` (mass storage) and for `054C:0336` (Sony USB Device), which appears afterwards; the upstream notes use libusb-win32. Each of the two modes needs a matching driver; being able to read the SD card in Explorer does not show the setup is complete. Handle only these two Sony devices; do not replace the driver of a USB controller or of other disks. This tool does not install drivers automatically; the current Windows driver combination still awaits acceptance on real hardware. For the Windows limitations of libusb see the [official notes](https://github.com/libusb/libusb/wiki/Windows).
3. **Mac**: the existing UTM switching path is not yet integrated into the new GUI's mass-storage entry. First switch to service mode from the existing experimental environment, then release the device from UTM to the Mac; the GUI only accepts a `054C:0336` that is already on the Mac. UTM and the GUI must not hold it at the same time. Ordinary Mac users without this environment cannot do a first install directly for now.
4. In "Stock first install", select the dedicated candidate ZIP, enter the full SHA-256 from the same package, and read the experimental notice. On Windows/Linux, check the switch option if a switch from mass storage mode is needed. Connect only one camera.
5. Click "Read camera body and back up". The tool checks the model, the internal version and the five stock files, and refuses cameras that already have the module or the project configuration installed; it saves this camera's original files, BK4 settings and WBI pre-image. This step runs a read-only check payload and does not write firmware.
6. After the backup passes, `ready` and the backup path on the computer are shown. You can cancel at this point; nothing is written until you type "Install to stock 4.04" and click confirm. The session ends if there is no confirmation within 10 minutes. Backups are saved by default in the current user's `Documents/A7M3 Tool Backups/`; they contain personal camera body data, do not upload them publicly.
7. Write order: check the pre-images again → stage module/language → icons → config → loader → handle this camera's WBI snapshot → read everything back. If a valid WBI header is present, only the 1024-byte pre-image read this time is bound, the first 512 bytes are cleared, and the adjacent 512 bytes are verified unchanged. If the header is already empty the write is skipped.
8. `awaiting-cold-boot` only means the writes and readbacks passed. Acceptance of power-cycle boot, menu, SD import, save, JPEG L/M/S and retention after another power cycle still has to be done on the camera body; the software does not automatically mark it as first-install accepted.

Errors are shown as `error`; this run's backup, write intent and per-stage reports are kept. Do not click retry repeatedly, clear the install log, or apply historical update packages. Failure recovery of one stage does not mean the whole first install has returned to stock; the current GUI does not yet provide recovery for the whole procedure after a power-loss interruption. An experimental install may leave the camera unable to boot, and saving a backup does not guarantee recovery.

![Tool interface (screenshot shows the Chinese UI)](screenshot.jpg)

## Which download to choose

| File | How to use |
| --- | --- |
| `Sony_A7M3-Tool.zip` | Source package shared by the three platforms; install Python 3.10+ first |
| `Sony_A7M3-Tool-Windows-AMD64.zip` | Standalone package for Windows x64; extract all files and open `A7M3-Tool.exe` |
| `Sony_A7M3-Tool-macOS-arm64.zip` | Standalone package for Apple Silicon Macs; extract all files and open `Start-macOS.command` |
| `Sony_A7M3-Tool-macOS-x86_64.zip` | Standalone package for Intel Macs; same as above |
| `Sony_A7M3-Tool-Linux-x86_64.zip` | Standalone package for Linux; run `./A7M3-Tool` |

A native package exists only after it has been built on the corresponding system/architecture. `tool-gui.yml` handles the Windows x64, Mac arm64 and Linux x64 builds; Intel Mac can be built on a matching machine. The existence of the CI configuration does not mean each platform has been accepted; go by the Actions results and the release assets. The source ZIP is not renamed to an exe or app.

The standalone packages include Python; do not copy only the executable out of them, directories such as `_internal` must be kept too. The packages have no Windows commercial signature or Apple notarization; check the project source and the checksums, and do not turn off system security protections to run them. After the browser is closed the background service keeps running; to quit, click "Quit tool" at the top right or press Ctrl+C in the terminal it was started from.

## Getting started for beginners

### Windows source package

1. Install Python 3.10 or newer from the [Python website](https://www.python.org/downloads/), keeping the Python Launcher.
2. Extract the whole `Sony_A7M3-Tool.zip` into an ordinary folder; it cannot be run directly from inside the ZIP.
3. Double-click `Start-Windows.cmd`. The default browser opens the tool page.
4. If it reports that Python cannot be found, run `py -3 app.py` in a terminal in that directory. Starting the GUI and managing recipes need neither administrator rights nor a replaced USB driver; for the driver requirements of the experimental install see above.

### macOS source package

1. Install Python 3.10+; the old Python bundled with macOS does not necessarily meet the requirement.
2. Extract all files and double-click `Start-macOS.command`.
3. If the script has no execute permission, change to the extracted directory in a terminal and run `sh Start-macOS.command`; you can also run `python3 app.py` directly. The launcher looks for Homebrew's Python first, then checks the default Python.

### Linux source package

Install Python 3.10+ and a desktop browser, extract, and run `sh start-linux.sh`. Without a graphical environment you can run `python3 app.py --no-browser` and open the address printed in the terminal with a browser on the same computer. The tool listens only on `127.0.0.1` and provides no remote LAN service.

## Creative Look already installed: copying recipes to the camera

1. On the camera select "USB Connection → Mass Storage" and connect it to the computer with a Micro-USB data cable; or put the SD card into a card reader. On Mac, do not assign the camera to UTM for this step.
2. Confirm the file manager can open the card. In the tool's "Recipes and SD card" click "Scan" and select the correct card root directory. If scanning finds nothing, enter it by hand, for example `E:\` on Windows, `/Volumes/Untitled` on Mac, `/media/<user>/<card name>` on Linux. The root directory should contain `DCIM`, `AVF_INFO` or `PRIVATE`; do not select the inside of `DCIM`, and do not select PMHOME.
3. Check the recipes; you can also click "Add .a7look" to select your own files. The tool comes with six base recipes and six film recipes.
4. Click "Copy selected to SD card", check the target path and the file list, and confirm. The tool validates all input first, then creates the files and performs a full readback. Identical recipes already present are skipped; same name with different content, or a different file with a duplicate ID, stops the copy and nothing is overwritten automatically.
5. Wait for the activity log to show copy/readback complete, **safely eject** in the system file manager, and unplug USB after the access lamp goes out. The tool does not eject the disk automatically.
6. Camera MENU → Camera Settings 1 → page 14 → "Import from SD card", at the same level as Creative Look. Pick a file with left/right, confirm the file name, confirm the import, and see "Complete".
7. Enter "Creative Look", select the newly added name, and after adjusting run Save → Confirm. Shoot a JPEG and play it back, then restart to check it was saved.

Copying to the SD card and importing into the camera body are two steps; changing a file on the card does not automatically update a look already imported into the camera. The file name is arbitrary, but the extension must be `.a7look` and the content must be `A7FL-LOOK/1`; changing only the suffix is not enough. The card list holds at most 32 recipes and the camera at most 16 custom looks (the full count has not been accepted item by item on a real camera). This tool does not delete files on the card and does not modify the camera's existing parameters.

## Editing/sharing new recipes

Click a recipe name; on the right you can edit the name, the stable ID, the base FL and all 16 parameters. When making a new look use a different ID and file name, for example `autumn-warm-02` and `Autumn-warm-02.a7look`; the ID is limited to lowercase English letters, digits, hyphens and underscores, at most 48 characters. The name is at most 63 UTF-8 bytes; Chinese characters usually take 3 bytes each.

- "Apply to copy list" only keeps the edits for this session; afterwards check the recipe and copy it to the card.
- "Save recipe as" has the browser download it to the computer, so it can be shared with other users who have the project feature installed.
- Switching recipes with unapplied edits prompts first; copying while there are still unapplied edits stops, to avoid copying old values.

This is a parameter editor and provides no photo effect preview. Recipes reference the existing base colors of FL to FL6; new algorithms or arbitrary LUTs cannot be imported. The verified range of grain, positive/negative halation and positive/negative vignette is full-frame 3:2 JPEG L/M/S; they are post-capture processing, and strong effects may increase the save time. For Sharpness, Sharpness Range and Clarity only adjusting and saving are confirmed; no promise can be made on that basis that the three change the photo. The built-in film recipes are approximate looks and do not promise to replicate brand algorithms.

## Verifying the v0.01 full feature package

In "Full package verification" select the `Sony_A7M3-v0.01.zip` downloaded from the [project Release](https://github.com/robinshie/Sony_A7M3/releases/tag/v0.01), optionally enter the SHA-256 given on the release page, then click verify.

The tool checks the external hash of the whole ZIP (when entered), all `SHA256SUMS` entries, and the length and hash of the module in the manifest, and shows the source commit and the required baseline. It does not extract or run code from the package. The hashes shipped inside the package only prove internal consistency and are no substitute for verifying the source. Passing verification does not mean compatibility with a particular camera body, let alone that anything has been installed.

`Sony_A7M3-Tool.zip` and the old `Sony_A7M3-SD-Recipe-Tool.zip` are computer tools, not full firmware packages, so they do not pass the firmware package format check here.

## Verification status and work still to be done

The existing historical deployment scripts are bound to the development camera's exact pre-images, private backups, loader, menu and acceptance evidence, and cannot be replayed directly on a stock camera. The GUI does not call these scripts and does not change their check conditions.

The current experimental backend has a real USB session and write calls. Still to be done:

1. The two enumeration modes, driver combination and transfer on real Windows hardware; automatic UTM handover for the Mac GUI.
2. Mapping/COW/resource read behavior in the Sony kernel, and the whole recovery path after a failure or power loss.
3. Verifying the entry, SD import, save, shooting and retention after another power cycle following a cold boot of a pure stock camera.

Real mapping and file writes on ARM Linux have been tested end to end, while the mount calls are still simulated in the test environment; this cannot replace acceptance on Sony hardware. It cannot currently be called an accepted multi-platform first flasher. For the detailed record see `docs/stock-first-install.md` in the repository.

## Development, testing and packaging

Run from the repository root:

```sh
python3 -m unittest discover -s tool -p 'test_*.py' -v
python3 tool/app.py
python3 tool/build.py
```

The third command produces `dist/Sony_A7M3-Tool.zip` and a `.sha256` of the same name, containing only public code, pages, documentation and the 12 recipes, with no photos, camera body backups, Sony stock firmware or virtual machines. The package and the repository source use the same recipe parser.

Build a standalone package on the target system:

```sh
python3 -m venv .venv-tool
# Activate the environment: Windows .venv-tool\Scripts\activate; Mac/Linux source .venv-tool/bin/activate
python -m pip install 'pyinstaller>=6.10,<7'
python tool/build.py --native
```

The output is `dist/Sony_A7M3-Tool-<system>-<architecture>.zip`. A native package has to be built on the corresponding operating system, see the [PyInstaller build notes](https://pyinstaller.org/en/stable/operating-mode.html). The GitHub Actions workflow `Build A7M3 GUI tool` provides the three-system builds, unit tests and artifact upload; it does not overwrite the firmware Release automatically.

After building run `python tool/smoke_bundle.py dist`; it starts from the freshly extracted native package and checks the bundled recipes, copy and readback in an isolated directory, and a clean exit. CI runs this step too. Locally on Mac, 19 tests, source GUI edit → copy → readback, verification of the 605 files of the real release ZIP, and native package startup have passed. The tests only write to isolated directories and did not touch a user SD card or flash a camera.

The HTTP service binds to the loopback address and uses a random token generated at start plus Host and Origin checks; only the tool window can call the operation endpoints. Recipe file names, parameters, ZIP paths and sizes are all validated, and imported content is not executed. The activity log stays only in the current page and is downloaded only when "Export log" is clicked; before sharing you can check the paths and recipe names in it yourself.

Test coverage: recipe validation, duplicates and conflicts, partial copy failure, the on-card count limit, full readback, malicious ZIP paths/duplicate entries/symlinks, hash tampering, HTTP authorization and the absence of a flashing endpoint. Real Windows/Linux USB mount tests on the current device and a pure stock first install are outside the conclusions of these offline tests.
