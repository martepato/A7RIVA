# A7M3 Developer Tools

For macOS 13 or later. The app bundles the three original release ZIPs of v0.01 (r5, r6 and r7), and can also open the local QEMU menu and FL simulation.

- **Export ZIP**: saves a copy named by revision as `Sony_A7M3-v0.01-r5.zip`, `Sony_A7M3-v0.01-r6.zip` or `Sony_A7M3-v0.01-r7.zip`. Only the file name changes; the contents stay as they are. The app first checks the SHA-256 of the bundled package.
- **Batch check**: you can select several old downloads, standalone modules or loader readbacks at once; results added from different folders are shown together. Files are identified by content, not by file name. The tool does not extract or execute the selected files.
- **Scope**: these ZIPs are different revisions of the Creative Look module and cannot be stacked. The verified baseline for r7 is a matching r6, the in-camera loader, the menu resources and the camera body color tables. Stock 4.04 cannot be first-installed with these ZIPs. The tool does not connect to the camera or flash it.

## Local development and simulation

1. **Implement the feature**: camera-side changes are compiled under `payloads/` into the ARM module `a7fl.so`. The menu prototype is compiled separately under `ui/` into an ELF for simulation. The two are not the same artifact.
2. **Look at the UI**: open "QEMU simulation" in the app, choose "Stock menu model" or "FL Creative Look model", and click "Start QEMU". If the local repository's `ui/build/` already has a model it is found automatically; when the app is opened elsewhere, click "Choose local ELF" to specify it manually. This needs `qemu-system-arm` installed with Homebrew, which shows the 640×480 LCD in a separate window.
3. **Check release artifacts**: switch to "Release packages", compare ZIPs, modules or existing readbacks, and export by revision. QEMU results can only verify the simulation model; they cannot be taken as evidence that a release ZIP runs on Sony firmware.

Generating the model from source requires locally unpacked Sony 4.04 UI resources, Python Pillow and `arm-none-eabi-gcc`. From the repository root, set `A7M3_FIRMWARE_ROOT` to the unpacked directory, then run `python3 ui/build.py` or `python3 ui/build.py --fl`. For more keys and offline tests see [QEMU menu lab](../../docs/ui.md). The app ZIP does not contain the model ELF, Sony resources or QEMU.

The QEMU simulation has networking disabled and does not forward USB. The UTM used in earlier real-camera experiments hosted the Linux USB environment, which is a different thing from the menu simulation here. This tool does not start UTM and does not take over the camera.

## Building the macOS app

On a Mac with Swift 6 and the macOS SDK, run `bash tools/package-library/build.sh`. By default it takes the three original ZIPs from the local `.lab/release-assets/`; a directory with the same subdirectory layout can also be passed to the build script:

| Revision | Relative path inside the directory |
| --- | --- |
| r5 | `v0.01/Sony_A7M3-v0.01.zip` |
| r6 | `v0.01-r6/Sony_A7M3-v0.01.zip` |
| r7 | `v0.01-r7/Sony_A7M3-v0.01.zip` |

Output goes to `.lab/package-library/`. The build verifies the three ZIPs and produces an app containing arm64 and x86_64 plus a distribution ZIP; the app is ad hoc signed and not notarized by Apple. The app executable supports `--catalog` and `--check auto <file path>` for offline checking.
