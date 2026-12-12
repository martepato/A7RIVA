# Stock 4.04 first-install candidate

2026-11-16: the real experimental stock first-install backend and GUI are now wired in, including Windows/Linux libusb sessions, per-camera backup, module and language staging, icon/config/loader activation, WBI pre-image binding handling, and full readback. **This is an executable experimental candidate, not a stable flasher that has passed acceptance on a stock camera.** Only the already-modified development camera is available at present; this round did not enumerate, connect to, or modify it.

The existing v0.01 and GUI Release stay as they are. This page is a backend development record, not a how-to for ordinary users to flash with.

## Which files are needed to get from stock to the current feature set

| File under `/usr` | What is installed | Current verification |
| --- | --- | --- |
| `lib/a7fl.so` | Six color looks, curves, post-capture effects, SD import, independent looks, deletion, dynamic names | Uses the accepted `30474345…` module; the rebuilt hash is unchanged |
| `lib/viewUnified2.so` | Stock menu modifications and the boot/menu loader | 662 bytes changed from stock to target, touching 4 pages of 4 KiB |
| `lib/CautionConfig.so` | Stock menu config patch | 2 bytes changed, touching 1 page |
| `share/app/image_cmn_43.uxc` | RW icon resource | 5741 bytes changed, touching 13 pages |
| `share/app/string_simplifiedchinese.uxc` | Simplified Chinese full extended-menu resource | Final file generated directly from stock, with no dependency on intermediate versions |
| `share/app/string_english.uxc` | English full extended-menu resource | Same as above |

The page counts above are file-offset statistics, **not process virtual addresses or a disk sector table that can be written directly**. In particular, a file pre-image comparison must not be applied directly to relocated data pages.

The diff package contains only the target module, the file diffs and a manifest; it does not contain a whole-camera image, personal configuration, serial number, calibration, photos or settings backups. At startup the target module goes through the existing default-settings initialization flow and does not copy the development camera's recipe bank. The path that initializes to Off when settings are missing is covered in the ARM tests; actual startup on a stock camera has not been verified.

## Local build and rehearsal

Requires Python 3.10+ and `debugfs/e2fsck` from e2fsprogs; the ARM staging program also needs `arm-none-eabi-gcc/ld`, and the module regression needs QEMU. The Python diff parser uses only the standard library and runs on Windows, macOS and Linux. The image and ARM rehearsals were run only on the current Mac this round.

The development directory also needs the existing local stock backup, the RW resources, the currently accepted module, the languages and the corresponding evidence. The repository does not provide Sony stock files; when these inputs are missing the commands fail rather than skipping verification.

Run from the repository root; the output path must be a **new directory that does not yet exist** inside `.lab/`:

```sh
python3 -m unittest discover -s tools -p test_stock_install_bundle.py -v
python3 research/native_install_test.py
python3 research/native_custom_integration_test.py
python3 research/stock_first_install.py --out .lab/stock-first-install-new
python3 research/stock_stage_build.py \
  --stock .lab/a7m3-live-usr-nflasha15.bin \
  --candidate .lab/stock-first-install-new/stock-404-candidate.zip \
  --out .lab/stock-first-install-new/arm-stage
```

The module regression must finish before the staging program is built, so that it binds the latest test proof. Do not rebuild dependent proof files in parallel.

`stock_first_install.py` checks the filesystem prefix of the local original backup; this is a fixed development input and does not require that other camera bodies' full backups match the development camera's. Future device preflight should identify by model, build number and per-file pre-image, and save that camera's own backup.

Outputs:

- `stock-404-candidate.zip`: the complete diff candidate from the stock files to the current files; it is neither an official DAT nor an upgrade package for the existing deployment scripts.
- `rehearsal/installed.img`: the end state of an installation performed only on a local image copy.
- `rehearsal/restored.img`: the end state after undoing the candidate and checking the stock files.
- `rehearsal-proof.json`: results for all files, the tail, space, independent readback and filesystem checks.
- `arm-stage/stock-stage-only.so`: the ARM staging stage bound to the stock pre-image; **it handles only the module and the two languages, and running it alone will not install all features**. The experimental install controller chains the later stages; it is not uploaded and run on its own.

All generated files stay only in `.lab/`. The local image must not be distributed as "universal whole-camera firmware" or written to another camera.

## Verification performed

- Fixed stock `/usr` image: 873 regular files/symlinks. Only the five expected files change, and the module plus two original-language backups are added; the remaining files and the partition tail are unchanged.
- Target files exported with a separate `debugfs` and compared byte-for-byte; `e2fsck -fn` passed at every installation stage and at the restore stage.
- After restore, the content, mode and owner of the 873 original files match the baseline. Metadata such as ext2 free space and timestamps is not required to be byte-for-byte identical across images.
- Stock free space 9,796,608 bytes; module/language staging requirement (including margin) 925,696 bytes; margin in the installed end state 8,887,296 bytes. The approach of copying the whole main menu library does not have enough space.
- Existing file-transaction core: 160 fault-injection points, 18,980 checks passed. What is covered is the host syscall model and ARM linking; it cannot be equated with a real power-loss recovery test.
- Current module ARM menu/import/delete/consecutive-selection/boot regressions pass; the generated binary is still `30474345352eaed6b1feb8f33e389278febaeb6c3fc493dc2355ab560ca591a4`.
- Diff round-trip, wrong pre-image, repeated execution, corrupted ranges, duplicate ZIP entries, unknown targets and tampered declarations are rejected.

The offline `debugfs` link/delete operations are used only for the end-state rehearsal. A real installation must use the camera kernel's file operations and persistent journal; these commands must not be copied onto a mounted filesystem.

## Real activation and GUI package build

`research/stock_activate.c` uses transactions bound per file. The main menu/config must find a matching RX private mapping; the icon file sets up its own private mapping and rejects existing conflicting mappings. It scans other processes' paths and device/inode aliases and stops if another reader is found; before modifying, it verifies the old page and establishes COW, keeping the running old code intact. Activation goes icon → config → loader; the loader's helper code is written first and the entry branch page last. All modifications go through the VFS, and read-only is restored after fsync/readback; each stage has its own journal and is not replayed automatically.

The isolated ARM Linux test really executes mmap/mprotect, procfs checks, VFS writes and readback: 134 checks pass in total across the three components, including recovery from a short-write failure on every page, rejection on COW failure, and rejection of repeated execution. The mount state and the specified I/O failures are provided by a test shim, so this is not acceptance on the Sony 3.0 kernel or of power-loss recovery. All new payloads bind symbols locally, so that same-named helper functions in different stages do not reference each other.

Run after the local build steps above; `--firmware-lab` points to the local directory containing the ARM Linux test kernel, BusyBox and the stock root filesystem:

```sh
python3 research/stock_activate_build.py \
  --stock .lab/a7m3-live-usr-nflasha15.bin \
  --candidate .lab/stock-first-install-new/stock-404-candidate.zip \
  --out .lab/stock-activation-new
python3 research/stock_activate_test.py \
  --directory .lab/stock-activation-new --firmware-lab /path/to/firmware-lab \
  --stock .lab/a7m3-live-usr-nflasha15.bin \
  --installed .lab/stock-first-install-new/rehearsal/installed.img
python3 research/native_menu_wbi.py
python3 research/stock_installer_package.py \
  --candidate .lab/stock-first-install-new/stock-404-candidate.zip \
  --stage .lab/stock-first-install-new/arm-stage \
  --activation .lab/stock-activation-new --out .lab/stock-package-new
python3 tool/build.py --native --out .lab/stock-tool-new \
  --installer .lab/stock-package-new/Sony_A7M3-Stock404-Experimental.zip
```

`stock_installer_package.py` packages only after checking the source, candidate and payload hashes of each proof; it does not generate settings for another camera. The WBI template has only one 1024-byte pre-image binding slot, which the GUI fills in only after checking WBI0/WBI1, capacity, processes and adjacent sectors within the same connection of this run; while the template is unbound it will not match a real header. The compiler is needed only on the development side; Windows users do not need to compile ARM programs.

The GUI's `tool/first_install.py` owns the single session: verify the candidate's external SHA-256 → per-camera backup and stock pre-image → wait for a separate confirmation → check the pre-image again → stage → three-stage activation/readback → WBI → final readback. Confirmation is accepted only in the `ready` state; it is cancelled after a 10-minute timeout, and no write is automatically reconnected or retried. On failure the local evidence is kept. `awaiting-cold-boot` does not mark on-camera acceptance as successful.

The USB layer uses a minimal Sony-PMCA-RE source subset from the pinned upstream commit `a82f5baaa8e9c3d9f28f94699e860fb2e48cc8e0`, under `tool/vendor/`, keeping the MIT license and a hash manifest. The two VID/PID modes on Windows are opened separately; it stops if the model/build number does not match or if there are multiple devices. It does not replace the USB driver automatically. On Mac, the handover still has to be done manually with the existing UTM environment for now.

## Remaining acceptance before releasing a stable first installer

The [three-platform build record](https://github.com/robinshie/Sony_A7M3/actions/runs/43866534385) of 2026-11-16 passed: Windows x64, macOS arm64 and Linux x64 each ran the 34 GUI/session simulation tests, built the native program, then from the unpacked program loaded the libusb dynamic library, the authentication module and the hash library, started the local GUI, copied/read back a temporary recipe and exited. `--usb-runtime-check` explicitly does not enumerate devices; CI has no camera, so this result does not mean that physical Windows communication or a stock first install succeeded. The standalone program on the local Mac that includes the candidate package also completed the same startup check.

Experimental candidate SHA-256: `fdf9b39de2de1fa03b3b4c19907f1ee606b233b8e7399e7910d5206ac79373b6`. The tool source is on the `codex/stock-404-installer` development branch; main and the v0.01 stable assets have not been replaced.

1. Physical Windows USB, driver combinations, and the UTM handover for the Mac GUI.
2. The actual mapping/reader state of each stock resource in the Sony kernel; the current strict checks may refuse to run, and the checks must not be removed to force a flash. Full recovery after a power-loss interruption has not been completed.
3. Pure stock 4.04 → install → boot after power removal → SD import → save → JPEG L/M/S → retention after another power removal. Upgrade records from the existing modified camera cannot substitute for this.

The code already has real write paths; `flash_ready:false` on the low-level components and `hardware_verified:false` on the full package mean that there is no hardware acceptance yet, and must not be read as the package being permanently read-only. The public v0.01 stable assets are not being overwritten at present.
