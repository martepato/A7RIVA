# Custom film algorithm TODO

Updated: 2026-11-15. The current baseline is the r15 halation upgrade: independent parameters and five-point curve saving for FL/FL2/FL3, post-capture grain 0–9 and positive/negative halation −9...+9 are wired in. For full-frame 3:2 JPEG L, the three-level halation real shots, the persistent menu, shooting and playback, and restoring a negative value after restart passed acceptance; see the [halation record](docs/fl3-film-controls.md) and the [in-camera menu module](docs/native-creative-look.md). The next priorities are reducing the roughly 23–25 second halation processing time and adding tests for grain combined with halation, other JPEG sizes and continuous shooting; live grain/halation, RAW and the actual effect of the three items on the second page are still not done. A complete A7 IV color match still awaits research.

The early development roadmap and the status at that time are kept below; the latest evidence for completed items is the r15 record above, and descriptions of older versions are not to be treated as the currently flashed baseline. The user has since chosen post-capture processing for grain and halation; these two process the source image before JPEG encoding directly, and do not decode and then recompress a JPEG.

Goal: first implement standalone film-look processing on the Mac, then research in-camera integration on the A7M3 4.04. Ultimately the hope is that photos straight out of the camera have the custom algorithm applied. On 2026-11-11 the user explicitly required the remaining three items to take effect in live view as well; post-capture JPEG re-encoding is not used as a substitute this time. Movies are still evaluated separately. The first version can reuse RAW decoding and basic processing and does not rewrite the whole Sony ISP.

## Existing baseline

- [x] `40c39e9` on `main` already contains "Retro Wardrobe" v3: menu entry, name, positioning on re-entry, stock parameter calls and persistence.
- [x] On this camera a power-off restart, on-screen acceptance, and readback of the files, the running code and the +1, −1, −1 parameters have been completed.
- [x] ARM/QEMU component tests, incremental write, precondition content checks, readback and restore flows already exist.

Retro Wardrobe uses the neutral recipe of stock slot 3. There is also a trial of the FL approximation LUT loaded through the maintenance interface, with no grain or halation added; the in-camera image buffers have not yet been verified. The existing QEMU does not emulate the Sony sensor or ISP, and cannot be used to prove the processing speed of a real camera body.

## Start here next time

- [x] The fixed FL module with dual shooting tables was written and fully read back; after a cold boot the resident module, saved settings and source tables are consistent, and the user confirmed a visible difference when toggling. The new version's comparison JPEGs have not been retrieved, and sRGB and Adobe RGB have not been accepted separately.
- [x] The five color sliders are wired to tables 1/2, handling the two source table encodings separately; the default FL was strengthened, the full range, cancel, turning off, failure rollback and simulated restart recovery were verified, and the r5 single-module write and complete readback passed.
- [x] The r5 cold boot and Contrast −9/+9 real shots were confirmed by the user; read-only checks of the actual load, the two generations of saved records and the current shooting color table passed.
- [ ] Add separate real-shot tests of the effects of Highlights, Shadows, Fade and Saturation, as well as sRGB, Adobe RGB and restoring on turn-off.
- [x] Sharpness, Sharpness Range and Clarity on the second page can be adjusted and saved, and the user confirmed they are retained across restart; this does not mean the picture effects of the three items have been implemented.
- [x] Created the `feature/fl-and-style-icons` branch, keeping the current v3 image, restore package and validation records.
- [x] Located the extended Gamma message interface; the stock dispatch and packing code passed 154 QEMU checks. For the record see [In-camera color interface](docs/color-interface.md). The table contents and the final photo output have not been confirmed.
- [x] Found the AV-CAM `0x40f0` receiver and the separate 1025-u16 curve sampler, and verified them by executing stock code; see [In-camera color interface](docs/color-interface.md).
- [x] Connected the stock address hand-off fragment and the state packing function in a fixture, covering the switch, the override condition and the address copy; the complete call chain, color table read or application to photos has not been proven; see the `gamma_route.py` test in the same document.
- [x] Found the stock 5×9×9 LUT generation, selection and register write paths; read the source tables from an existing real-camera BK4 and completed the stock machine-code component tests; see [Stock 3D LUT](docs/native-3dlut.md). The color encoding and application to JPEG have not been confirmed.
- [x] The 27-byte LUT diagnostic change passed write, readback and restore on the real camera; the user reported a color change and the comparison photos have been retrieved. Auto white balance and changing light make this set of photos unsuitable for precise color calibration.
- [x] Generated and loaded a bounded FL approximation in-camera table; the 1115-byte change read back identical; a Mac restore command exists, and finished photos from this FL version have not been retrieved.
- [x] Implemented in the standalone QEMU model "Creative Look → FL Experimental" at the same level as Creative Style, with eight adjustments and actual simulated pixel changes; this is not a stock firmware menu and cannot be flashed directly.
- [x] Implemented and wrote the native r3 menu module: five color adjustments, dual-slot configuration saving and button success feedback; after restart the user completed the camera body operations, and the configuration and actual LUT readback are consistent.
- [x] Located the stock single-parameter sharpness request; on the real camera −3 / +3 were read back independently and −1 restored, keeping the original style slot; it has not been wired into the menu; see [the three spatial adjustments](docs/native-spatial-controls.md).
- [x] Implemented a standalone C spatial filter kernel; Mac ASan/UBSan and ARM/QEMU passed 12,250 comparison cases; it has not been connected to the camera body's photo buffer.
- [x] Implemented a temporary metadata recorder and exact restore. The v3 real shot recorded 7 small-size image calls, and the JPEG encode entry was not called; in v4 the photo assembly and write entries were each hit once, and both have been unhooked. Complete processable photo pixels have not yet been obtained; for details see the [spatial adjustment record](docs/native-spatial-controls.md).
- [x] Read back and removed the v5 complete description and the v6 call-time bounded sampler. The main image area on the write side contains JPEG markers and cannot be used directly as an uncompressed luma plane; all temporary hooks have been restored.
- [ ] Continue researching the live interface as the user chose, confirming the processing entry points for live view and for the finished photo separately; post-capture re-encoding is not marked as done for this round.
- [x] Statically located the YAP sync/shooting detail path and the low-pass source table; the stock selector and register packing passed the ARM fixture, and the actual hardware filtering is still unverified.
- [x] The user confirmed that live view, shooting and playback are normal under the YAP two-byte diagnostic; the original table `1,1` was explicitly restored, and the direct readback matches the complete BK4. The r3 firmware was not updated.
- [x] Checked the record location with the stock Tag2010 read/write fixture; the JPEG of this round records low-pass `0,0`, and earlier photos record `1,1`. Added an offline photo parameter parser; this is not a pixel-effect verification.
- [ ] Continue locating along the older live branch corresponding to the current `0x30017 + 0x38 = 0`; the newer SYNC computation cannot be used directly as evidence that live view is affected. Confirm the low-pass filter response and the five-level mapping.
- [ ] Complete the sharpness menu binding, asynchronous confirmation, turning off and boot recovery; locate the actual photo processing entry points for Sharpness Range and Clarity. A menu number that can merely be changed must not be marked as an implemented algorithm.
- [ ] Connect the extended pointer to the actual curve consumer, and confirm the source of the nonzero pointer, the address space, the lifetime and the effect on the final JPEG; only after confirming do a read-only export.
- [ ] Prioritize tracing the 3D LUT selection byte, the color encoding and independent table loading; keep the stock data of `0x30004`–`0x30007`, and first prove how a custom table can be enabled and restored independently.
- [ ] Prepare RAW/JPEG test photos with usage rights and target-effect references, and fix one set of test inputs.
- [x] Mac command-line prototype: matrix, tone curve, per-hue adjustment, 3D LUT, outputting the result, a before/after comparison and timing; see [FL local algorithm](docs/fl-look.md). Currently only already-decoded 8-bit sRGB images are supported.

## P0: complete look algorithm on the computer

- [ ] Define the look targets: skin tones, fabric colors, highlight roll-off, dark tones and grain rendering; record the acceptable color casts and detail changes.
- [ ] Choose and pin the RAW decoding/basic processing dependency, for example LibRaw; record the version and license.
- [x] Defined the sRGB/D65, linear or nonlinear encoding, range and output of each stage of the desktop algorithm; RAW/camera body buffers still need to be confirmed.
- [x] Implemented basic exposure, color matrix and tone curve; accepts already-decoded sRGB and does not repeat RAW white balance.
- [x] Generate, export and apply a custom 3D LUT, with sRGB input/output and trilinear interpolation defined; importing arbitrary external LUTs is not yet implemented.
- [ ] Implement luminance-dependent grain and highlight halation separately; these spatial or random effects cannot be done with an ordinary 3D LUT alone.
- [x] The algorithm is configured with the standalone `recipes/fl-inspired-v0.json`; the existing Retro Wardrobe menu and stock recipes do not take part in this algorithm.
- [ ] Build a fixed test set: skin tones, colored fabric, fine texture, highlights, dark tones, different ISOs and white balances. Grain tests use a fixed random seed.
- [ ] Check output consistency when the effect is off, gradient banding, color overflow, detail loss, and peak memory and processing time.

Acceptance: the same input and configuration reproducibly produce the same result, and the role of each module can be explained; comparable baseline images and numeric check results are kept. This stage only proves the algorithm's effect, not that it can run in the camera body.

## P1: research on in-camera image processing entry points

- [ ] Using the exact file hashes of this camera's 4.04 as the baseline, record the libraries, processes and call chains; label each finding "static inference / runtime observation / real-shot verification".
- [ ] Continue tracing from the already located stock Creative Style parameter request, looking for the color matrix, curve or lookup table and how it is loaded. Consider modification only after the data semantics are confirmed.
- [ ] Trace the path from still photo to JPEG encoding, looking for accessible RGB/YUV buffers; record the preview, playback and final photo paths separately.
- [ ] Confirm the candidate buffer's pixel format, bit depth, dimensions, stride, plane layout, color space, ownership, lifetime and synchronization requirements.
- [ ] First export one candidate frame read-only and check orientation, color, dimensions and the photographed content, ruling out mistaking a thumbnail or preview frame for it.
- [ ] Evaluate two integration routes: reusing a confirmed stock configurable processing module; or accessing the image and then running custom software processing.
- [ ] If only the already-encoded JPEG can be obtained, record it as the "post-capture reprocessing" route, evaluate the impact of recompression, and do not mark it as integration before JPEG encoding.

Acceptance: it can be stated clearly where the image comes from, when it is readable and writable, and which output it enters after modification. Being able to execute code, modify menus or write files does not mean the ISP has been reached.

## P2: ARM and real-camera minimal pixel experiment

Dependencies: P0 has a stable reference implementation, and P1 has a confirmed image access path.

- [ ] Compile the minimal algorithm as an ARM module suited to the target runtime environment, and check the ABI, runtime library and required instruction set.
- [ ] Compare ARM and Mac output in QEMU with fixed images and define the numeric error bounds; check boundary sizes, stride and buffer overruns.
- [ ] Measure the available memory and execution time on the real camera body, and use tiled processing as needed; do not extrapolate real-time performance from QEMU.
- [ ] First try a simple, easily recognizable color transform in running memory, keeping the original image and saving the result separately, to confirm that what changes is the final photo's pixels.
- [ ] Then wire in the curve, LUT, grain and halation one by one, each time keeping before/after samples and a reproducible configuration.
- [ ] Confirm that on failure the processing can be stopped and the original photo kept, then evaluate integration with the shooting flow.

Acceptance: the real-camera output shows the expected pixel changes and is comparable with the desktop reference result; turning the algorithm off returns the expected original output, and there are measured records of time and memory.

## P3: menu integration, persistence and release

- [x] Added "Creative Look" to the stock UI at the same level as "Creative Style", wired to FL and the five LUT adjustments; the custom ARM resident module and the standalone QEMU model are built separately.
- [ ] Fill in real processing for the three spatial adjustments on the second page, then accept all eight items.
- [x] Implemented an independent version, enable state, recipe and dual-slot saved configuration for the algorithm.
- [ ] Wire in the display logic for selection, exit, re-entry and after restart; keep the ability to switch stock styles.
- [ ] New versions generate incremental packages with the verified v3 state as the precondition baseline. The existing `creative-identity` is only for v2 → v3 and is not applied again.
- [ ] Generate an exact restore package, and complete precondition-content rejection, write, readback, failure rollback and file system check.
- [ ] Accept power-off restart, single/continuous shooting, RAW+JPEG, playback, file integrity, and the impact on the exposure and focus flows.
- [ ] Update the documentation, recording the verification status of algorithm effect, in-camera integration, performance and persistence separately; publish only source code, configuration and samples that can be made public.

## P4: live view (the three items are required) and movies (evaluated separately)

- [ ] Verify the live view and still photo processing paths in parallel; locate movies separately.
- [ ] Measure frame rate, latency, temperature rise and long-duration stability, and check the frame-to-frame behavior of random grain.
- [ ] Verify the three live effects against the actual hardware interface; while they cannot yet run live, keep them in the not-done state and do not substitute post-capture processing.

## Materials for continuing the work

- [Extended Gamma interface, evidence limits and one-command reproduction](docs/color-interface.md)
- [FL desktop algorithm, LUT build and quick tests](docs/fl-look.md)
- [Native Creative Look, real feature limits and current installation record](docs/native-creative-look.md)
- [Second-page spatial adjustment source code, on-camera sharpness experiment and unfinished integration](docs/native-spatial-controls.md)
- [RW icon fix and local build flow](docs/style-icons.md)
- [Current Creative Style implementation and validation record](docs/creative-style.md)
- [Local update and restore flow](docs/updater.md)
- [LibRaw data and processing interfaces](https://www.libraw.org/docs/API-datastruct.html)
- [Sony-PMCA-RE: code execution and service mode research](https://github.com/ma1co/Sony-PMCA-RE)
- [fwtool: firmware unpacking support](https://github.com/ma1co/fwtool.py)

Firmware, camera body settings, partition images, photos not authorized for publication and experiment logs are kept in the local ignored directory `.lab/`. Publicly researched interfaces of other models need to be re-verified before they can be used on the A7M3.
