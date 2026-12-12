# FL3 (Leica Film): grain, halation and five-point curve

2026-11-14. The curve operation the user chose is to add five points: **Black Point, Dark Tones, Midtones, Light Tones, White Point**; the independent parameters of FL and FL2 are kept. FL3 here is this project's own name and recipe, not an official FL3 from Leica or Sony, and no stock Leica LUT was obtained.

## Current scope completed

For the later implementation of positive/negative vignette, real JPEG verification and the boot-recovery fix, see [r16 post-capture vignette](vignette.md). Halation and vignette are two independent adjustment items.

| Part | Completed | Real-camera status |
|---|---|---|
| FL3 color and name | Fourth option "FL3 (Leica Film)", independent third set of the original eight parameters, live view and JPEG color table generation, migration of the old two-set configuration | **r12 flashed, full readback passed; cold-boot entry and residency confirmed, final image effect not accepted** |
| Grain | 0–9 level algorithm; connected to the real pre-encode source image, a temporary whole-frame fixed-strength version reaches the JPEG | **r15 on-camera acceptance passed**: the user confirmed the menu, shooting and playback, and retention across reboot; after cold boot the module and kernel are normal, 1 completed, 0 failed. The current 0 is the user deliberately turning it off after testing; full-frame 3:2 JPEG L at strength 9 adds about 9 seconds, live view and RAW get no grain |
| Halation | −9...+9 levels; negative values darken the surroundings of highlights, positive values add a warm bright halo, 0 is off; saved separately for each of the three looks | **r15 halation upgrade accepted**: three-level real shots and JPEG comparison passed, persistent write fully read back; the user confirmed the menu, shooting and playback, and −9 retained across reboot, resident module matches the saved parameters, 1 processed, 0 failed |
| Vignette | −9...+9 levels; negative values darken the four corners, positive values brighten them, the center is preserved, saved separately for each of the three looks | **r16 accepted**: three-level JPEG comparison, persistent write and cold boot passed; the user confirmed the effect and +9 retained across reboot, then deliberately saved −9; residency normal, 2 succeeded, 0 failed. See [vignette record](vignette.md) |
| Five-point curve | Five independent −9...+9 controls, monotonicity protection; both the RGB reference and the native color table algorithm passed Mac/ARM checks | r14 written and fully read back; the user confirmed the FL, FL2, FL3 curves are independent and all retained after reboot |

### Post-capture positive/negative halation

Page 3 of Creative Look adds "Halation (Capture)" after "Grain (Capture)", followed by "Save". Range −9...+9, default 0. Both directions are processed with the same highlight-surroundings mask: +1...+9 brightens with a warm tint; −1...−9 lowers the surrounding luminance, and the YUV path keeps the original chroma; 0 does no halation processing. Grain can be set independently. FL, FL2, FL3 are remembered separately; only confirming saves persistently, and cancelling restores the last confirmed value.

The existing schema 4 halation slot is used; the file length and the bit layout of grain and the five-point curve are unchanged. Both Mac and ARM QEMU read and wrote the two r15 readback configurations, and re-encoding is byte-for-byte identical. The old r15 does not accept a halation configuration saved as a negative number; a future rollback after the device is connected must use the r15 settings backup kept beforehand.

Pixel processing uses the [frame kernel](../payloads/a7-film-frame.c) and `a7_film_capture_texture_dispatch`. The adapter snapshots the settings before obtaining the frame and accepts only capture frames; it skips directly for preview, when off, or when both items are zero. It requires the caller to provide a decoded JPEG pre-encode source frame with exclusive access. The array computation scales with output width; the 6000×4000 UYVY desktop test uses radius 167 and a work area of about 1.04 MB, confirming the positive/negative luminance direction, unchanged chroma for negative values, byte identity at 0, and preserved row padding. Desktop timing cannot be used to estimate on-camera timing.

The [post-capture JPEG test](../research/halation_jpeg_test.py) uses 6000×4000 UYVY with a 12160-byte row stride, the same specification as r15; after the test frame handoff it is encoded by the desktop libjpeg, then decoded to check the three JPEGs. The Y value at the outer edge of the highlight is **90/105/120** at −9/0/+9 respectively, the far and corner samples are all 105, and the center of the light source is 250 in all three. Positive values have a warm tint; negative values have the same chroma as 0. 0 skips frame processing and the original image is byte-for-byte unchanged. Output and verification are placed in `.lab/halation-jpeg/`; this is a desktop-encoded JPEG, and the Sony encoder, hardware synchronization and capture timing are not verified.

Offline tests ran under Mac ASan/UBSan and ARM QEMU; both YUV and RGB passed comparison against an independent 2D reference; the 6,720 regression cases of the original grain passed. One entry each was appended to the Simplified Chinese and English resources, and the stock parser check passed. The menu integration test covers negative value display, saving positive and negative values, cancel, FL switching and restore at boot. The early menu-only candidate `.lab/native-module-halation-menu/proof.json` keeps `ready_for_staging=false`; for the later pre-encode integrated candidate and real photo evidence see the next section; the old report is not rewritten. At that stage the online v0.01 was still grain r15; for the latest release notes see [update workflow](release-workflow.md).

### Fixed-exposure real-shot verification and the r15 upgrade package (2026-11-15)

The third round used M mode, 1/10 s, F4, ISO 100; the three photos are `_DSC1783.JPG`, `_DSC1784.JPG`, `_DSC1785.JPG`. The user confirmed shooting and playback were normal. The temporary module `a7caphalo3` automatically finds the highlight neighborhood; all three pre-encode processing runs succeeded, 0 failed, and the callback was then disabled. Evidence is in `.lab/capture-kernel/1794719745157999000/`.

The source image samples were verified byte-for-byte with an independent integral-image algorithm. For each JPEG, its own before-processing and after-processing 32×16 source pixels are compared separately, so that composition or ambient light changes between photos do not affect the judgment:

| Halation | Source mean Y change | Mean absolute error, JPEG vs processed source | RMS, JPEG vs processed source |
|---|---:|---:|---:|
| −9 | −11.92 | 1.24 | 1.65 |
| 0 | 0 | 1.32 | 1.69 |
| +9 | +11.67 | 1.42 | 1.83 |

The negative level does not change chroma; the positive level adds a warm tint; at level 0 the source pixels are byte-for-byte unchanged. For the two active levels, the error between the JPEG and the processed source is far smaller than the error against the unprocessed source, proving the effect reaches the straight-out-of-camera JPEG. A successful whole-frame run does not mean the whole frame was checked pixel by pixel; the verification scope is the real sampled region above, and lossy JPEG encoding will not be byte-for-byte identical either. The script is `research/capture_halation_jpeg_test.py`, the report `jpeg-halation-proof.json`. Measured processing at −9/+9 took about 22.78/25.03 seconds, and the level-0 diagnostic sampling about 0.10 seconds; the resident version skips directly when grain and halation are both 0. The records of the first two rounds (single-buffer rejection and shutter change in A mode) are kept, and neither counts as evidence that the three levels passed.

The resident candidate `a7capfilm` and the three-shot diagnostic module are different binaries; they use the pixel filter and exclusive-reference logic with identical hashes. The resident candidate itself completed on-camera load, self-test, menu parameter bridging, disable and unload tests; full-frame processing, the two observed buffers, stock reference release, error exits and the grain/halation combination have separate ARM QEMU checks. The final install still needs cold-boot acceptance; the diagnostic module's shots are not described as real shots by the resident candidate.

The integrated build adds, after the original menu command:

```sh
--capture-halation-menu \
--capture-film-kernel .lab/capture-kernel/1794720273044574000 \
--capture-film-bridge-proof .lab/film-backend-live/1794720444484240000/proof.json \
--capture-film-basis .lab/capture-kernel/1794719745157999000
```

Output is `.lab/native-module-film-capture/`. `research/capture_film_bind.py` verifies the production kernel, the bridge test on the same kernel, source code hashes, the independent pixel reference and the real JPEG evidence; preparing a write is allowed only when all pass.

`deploy_fl_halation.py --build-dir .lab/native-module-film-capture` generates an upgrade package targeting exactly the accepted r15. It writes only when the generated path is used with `--host-identity-check --write-device`; the order is Simplified Chinese resource, English resource, module. Before writing it checks all old files, the model, the firmware version and whether the transaction has already been executed, keeps independent old files and logs, and after installation does a full readback and confirms the two user parameter files were not modified. A mid-way failure must not be retried automatically. This package does not apply to a stock unmodified camera body, and the old r14→r15 package cannot be used to update again either. The write and cold-boot results are as recorded later in this section.

**The write is complete; the subsequent cold-boot acceptance result is below.** Local package `.lab/native-fl-releases/update-r15-halation-haw04xx1/`, write record `write-1794721551114287000/verified.json`. The three transactions (Simplified Chinese, English and module) are all phase 100, status 0; the new files and old backups passed full readback, `/usr` was restored to read-only, the original loader and WBI are unchanged, and the two configuration files are byte-for-byte identical before and after. This package has already been used and must not be executed again.

| File | New size | New SHA-256 |
|---|---:|---|
| a7fl.so | 115120 | `a44876fb9136b4fe31c9d82ad143bf87d9b10c3d05fc8b0ba77f0348a6c3324d` |
| string_simplifiedchinese.uxc | 350360 | `bf0e7522ca16885d18630a0fae44a7d57b07dc3f0c5fa12e44b91c495dec3ee1` |
| string_english.uxc | 393076 | `2ceb2896e97781a72a001a95fdccbf9b84eab96cdf9048af54b8083e1dc0577d` |

After the write, the user is asked to cold boot and confirm the page-3 halation menu, saving a negative value, JPEG shooting and playback, and retention after another reboot; after reconnecting, the resident kernel is checked. The write readback evidence and the subsequent cold-boot acceptance are recorded separately; the accepted record of the original grain r15 is kept, and the acceptance steps themselves do not modify the online release.

A read-only inspector `.lab/native-inspect-halation-r15/` has been built for this module; 2,155 stock accessor checks passed. `research/film_resident_read.py` checks, read-only, the module, the resident state, the identity of the same kernel, the three schema-4 settings sets and the atomic selection value; it does not load or re-enable the kernel. The preparation check passed; after the user reconnects, run:

```sh
python3 research/film_resident_read.py \
  --binding .lab/native-fl-releases/update-r15-halation-haw04xx1/151 \
  --probe .lab/native-inspect-halation-r15 \
  --kernel .lab/capture-kernel/1794720273044574000 --live
```

The private archive `.lab/native-fl-releases/Sony_A7M3-r15-halation-local-upgrade.zip` contains the install binding, readback files, old backups and write record, with SHA-256 and a status note attached. It depends on the existing experimental environment on this machine, cannot be treated as a standalone installer for stock camera bodies, and was not uploaded to GitHub.

### r15 halation upgrade acceptance complete (2026-11-15)

The user confirmed "halation is adjustable, shooting and playback are normal, −9 is retained after reboot, reconnected to UTM". The subsequent read-only check `.lab/film-resident-read/1794721916077782000/` confirmed that the on-disk module matches the written candidate, bootstrap ready=1, stage=3, runtime fault=0, last_error=0, dirty=0. The running and saved configurations are both generation 53, FL3, grain 0, halation −9; the kernel selection value 1536 matches the saved value, and the same production kernel recorded 1 completed, 0 failed, with the last processing strength −9 and grain 0.

Menu operation, physical reboot and playback come from the user's confirmation; module identity, resident state, configuration and processing counts come from independent readback. Combined with the earlier fixed-exposure −9/0/+9 real JPEG pixel evidence, this is registered as the new accepted baseline on this camera; the scope is still limited to post-capture halation for full-frame 3:2 JPEG L. The current settings stay at the user-saved FL3/−9; no reflash, no parameter change. Final record `acceptance-final.json`; the read-only tool did not load or re-enable the kernel.

In the first read-only report `1794721827732999000`, the host decoder was missing the `A7_FL_CAPTURE_HALATION` compile option, so it wrongly skipped the valid negative-value configuration and selected the old generation 52; the in-camera firmware and kernel were already correctly using −9 at that time. After the fix, the same raw configuration was used to verify selection of the new record, fallback when the latest CRC is corrupted, and rejection when both CRCs are corrupted; a second live readback gave generation 53 and was consistent. The old report is kept and not rewritten as a success; this fix involves only the host inspector.

Reproducing the offline verification (`SONY_USR` is the locally unpacked 4.04; `.lab` must already have the r15 resources and native test inputs):

```sh
python3 research/film_frame_test.py
python3 research/film_texture_test.py
# Requires libjpeg and pkg-config; processes only locally synthesized frames.
python3 research/halation_jpeg_test.py
python3 research/native_fl_halation_strings.py
# Re-verify the existing resources on the parsing fixture of the same version, then verify the appended halation resources.
python3 research/native_resource_fixture.py --usr "$SONY_USR" \
  --before .lab/native-fl-strings --after .lab/native-fl2-strings --fl2
python3 research/native_resource_fixture.py --usr "$SONY_USR" \
  --before .lab/native-fl2-strings --after .lab/native-fl3-strings --fl3
python3 research/native_resource_fixture.py --usr "$SONY_USR" \
  --before .lab/native-fl3-strings --after .lab/native-fl-curve-strings --fl3-curves
python3 research/native_resource_fixture.py --usr "$SONY_USR" \
  --before .lab/native-fl-curve-strings --after .lab/native-fl-grain-strings --capture-grain
python3 research/native_resource_fixture.py --usr "$SONY_USR" \
  --before .lab/native-fl-grain-strings --after .lab/native-fl-halation-strings --capture-halation
python3 research/native_module.py --usr "$SONY_USR" --bundle .lab/native-fl-01 \
  --with-bootstrap --spatial-settings-only \
  --capture-look-proof .lab/lut3d-fl2-reference-private/proof.json \
  --capture-controls --save-dialog --preview-cycle --dual-look --look-banks --leica-look --film-curves \
  --capture-halation-menu
```

### Preparation for the positive/negative halation on-camera test (2026-11-15, awaiting three real shots)

The persistent module on the camera body is still the accepted r15, SHA-256 `33d103c891660cf9521a7661a31c114252070bd2c49c92f930079bc10c15c49d`. First `film_frame_benchmark.py --signed-halation --live` was run, processing only the camera's own synthetic buffers. All 12 checksums for −9/0/+9/−3 at 320×180, 640×360, 960×540 match the desktop; at 960×540, −9/0/+9 took 166439/15/188214 microseconds respectively. The cumulative time-limit check occurred after group 12 completed; this data cannot substitute for the processing time of a real source image. Evidence `.lab/film-frame-benchmark/1794717153730463000/`.

The temporary module `a7caphalo` reuses the pre-encode entry, DMM exclusive reference and non-cached mapping already verified for grain, but uses an independent exception instruction identifier and is limited to three successful processing runs: −9, 0, +9. It disables itself on any failure; unsupported geometry is rejected directly. For each shot it saves the original 368×352 center neighborhood and the processed 32×16 center sample for offline independent verification; the whole original source image is not saved or uploaded. Each processing run still hands back the stock reference. Level 0 writes no pixels; after the three shots halation is no longer applied.

Verification results: the bridge executed 128 times, 1,540 checks; exclusive reference / actual processing fixture, 4,400,086 checks; the three-level order, off, re-entry and disable-on-failure checks passed. The repeated-shot control regression of the original grain also passed. `capture_halation_fetch.py --selftest` uses an independent integral-image reference, compared against the analytic pattern and the production filter; 1,554 checks passed.

`halation_r15_handoff.py --live`, after checking the r15 hash, the original kernel identity and that grain is off, temporarily disables the original grain callback. It read selection value 16 (FL, grain 0); the two saved configurations were backed up first and read back afterwards, byte-for-byte unchanged. No firmware was written and no parameters were saved. Evidence `.lab/halation-r15-handoff/1794717720073313000/`. A cold boot restores the original r15.

Candidate `.lab/capture-kernel/1794717423437206000/`, module SHA-256 `a730886df79f133e7b101e3a8dad329a681f58bdfc61a806e0e3ff82bf8e54ee`. On-camera self-test load, private image test and normal unload from the same package all succeeded; arm then succeeded. Currently callback hits are **0** and real frames processed **0**; the user has been asked to keep the camera on, take three shots at full-frame, 3:2, JPEG L and play them back, then reconnect to UTM without rebooting.

After they are sent back, first `capture_kernel_probe.py collect --bundle <candidate above>` disables the callback and reads the counters, then `capture_halation_fetch.py --bundle <candidate above>` computes independently on the original samples. Matching samples only prove the pre-encode sampled region; the actual JPEGs still need to be read to check the three-level effect, normal playback and timing. **At this point JPEG halation cannot be claimed as verified, and there is no releasable r15 halation upgrade package yet.**

### First-round real-shot readback and the dual-buffer fix (2026-11-15)

The user reported that shooting and playback of the three shots were normal. The first-round readback actually showed 3 hits, 1 success, 1 rejection, 1 skip after off; it cannot be recorded as the three levels passing. The encode source of the second shot switched to physical address `0x24000000`; the check for the original fixed `0x1a000000` returned −22, before any reference was taken or pixels written. The center sample of the first shot at −9 matches the independent integral-image reference, but the changed bytes are 0: the sampling center was on the cotton-swab box label and did not cover the outer edge of a highlight.

The three actual JPEGs `_DSC1777.JPG`, `_DSC1778.JPG`, `_DSC1779.JPG` were all copied read-only and hash-checked; size 6000×4000, exposure 1/15 s, F4, ISO 100 for all. The second and third shots cannot be labeled as valid 0/+9 comparisons. The first-round record, original samples and photos are in `.lab/capture-kernel/1794717423437206000/three-shot-result.json` and `photos/`; the old temporary callback has been disabled.

The fixed version `a7caphalo2` extends only to these two observed buffers; it still requires the source description, the DMM extent, and the address and length returned by the stock exclusive Open to agree, and the stock non-cached mapping must agree as well. The original r15 grain build does not enable this extension. QEMU checks of two addresses × three strength levels, invalid address/mapping/cache type, reference release and readback errors passed, 8,800,164 checks in total; the original reference management and grain control regressions passed. The new sample format also records the physical/virtual address, cache type and timing of each shot.

Candidate `.lab/capture-kernel/1794718400082808000/`, module SHA-256 `4b5c53fad198118dc62e689ebb4498f400c8c57fec8c6d23ec6faf6cd304a9ad`. The on-camera self-test from the same package loaded and unloaded successfully and read the two mappings as `0x1a000000 → 0x7a000000` and `0x24000000 → 0x84000000`, both with cache type `0x12`. The temporary arm then succeeded, and the user has been asked to place the bright reflective edge of the box in the center of the frame and take three more shots. **The fixed version still awaits real-shot readback and has not been flashed persistently.** Both experimental kernels are in memory only; a cold boot restores the accepted r15.

### Independent five-point curves for the three looks (r14)

Written and fully read back on 2026-11-14. Evidence `update-r14-all-curves-23yqhh8_/write-1794665027450684000/verified.json`; module SHA-256 `28a7c2178d701324363d8824a9bc1648f5df44c2d75f260565e51e2c96ccdd38`. The original r13 module backup and the user configuration were checked and passed; /usr was restored to read-only. The user has completed cold-boot acceptance and reported "the curves of the three looks are independent, and all are retained after reboot". This confirms that the five-point curves of FL, FL2, FL3 are each adjustable and saved independently, and retained after switching and reboot; this feedback is not equivalent to an independent acceptance of the live view/JPEG visual effect. Do not flash this package again.

r14 extends the same menu and the live view/capture color table generation flow to FL and FL2. schema 4 already has three fixed curve sets, so the record format and language resources are reused; the existing FL3 curve is not reset, and the FL and FL2 curves, which had never been edited, are zero. The QEMU integration test verifies different values for the three looks, restore on switching, confirm-to-save, a simulated cold boot and byte-for-byte comparison of the two CAP tables. The on-camera visual effect still needs separate verification.

Use `deploy_fl_all_curves.py --build-dir .lab/native-module-fl3-curves` to generate a module-only update package; writing uses `--package <package path> --host-identity-check --write-device` and requires exactly the accepted r13 baseline. Do not write again with the r13 three-file package.

### Five-point curve r13 write result

2026-11-14: `update-r13-curves-sbz58fzf/write-1794664646457339000/` records that the three transactions (Simplified Chinese, English, module) all completed (phase 100, status 0), the new files and old backups match on full readback, and /usr was restored to read-only. The two configuration files are byte-for-byte identical before and after the write. Module 89,692 bytes, SHA-256 `79772dfce51d90663de65fda7d54ed48bfcbe8c9fd46df7797ca9dcf5be53bbd`. **This camera has completed this package; it must not be executed again; the user has confirmed that all five items are adjustable and retained after save and reboot.**

### Five-point curve menu

From **MENU → Camera Settings 1 → page 14 → Creative Look** select FL3 (Leica Film). The end of page 2 has Black Point, Dark Tones, Midtones; page 3 has Light Tones, White Point and Save. All five items range −9...+9, default 0. In r13 only FL3 can edit these five items; r14 opened them for FL and FL2, and each of the three looks has its own independent five-point curve. On switching, the values of the selected look are shown and applied. When Off, editing the curve is disabled. Saving still goes through the original confirmation dialog; unconfirmed adjustments are previewed, but a reboot after power loss restores the last saved values. The old parameters of FL, FL2 and FL3 use their original independent settings.

The executable offline candidate is in `.lab/native-module-fl3-curves/`; the Simplified Chinese and English menu resources are in `.lab/native-fl-curve-strings/`. ARM QEMU verified the native menu entry, the original save action, readback of the three LUTs and a simulated cold boot; a simulated file system is not the same as the camera's real power-loss durability. The changes to the curve and the old configuration do not include grain or halation, and do not modify the real-time frame interface of those two effects. The deployment tool has been completed for the r12 → r13 update of the module and the two language resources. The write result must be taken from verified.json under the update package; the QEMU report keeps flash_ready=false from generation time, and the historical proof is not back-filled or rewritten. Later on-camera acceptance is recorded separately from the user's feedback: the user confirmed "all five items are adjustable and retained after save and reboot". This feedback confirms the menu, saving and restore after reboot; the actual effect of the five-point curve on live view and JPEG has not been separately confirmed.

Reproducing locally (`SONY_USR` points to the unpacked 4.04 stock partition; `.lab/` must already have the r12 language baseline, the Creative Look baseline and the private CAP table verification results):

```sh
python3 research/native_fl_curve_strings.py
python3 research/native_resource_fixture.py --usr "$SONY_USR" \
  --before .lab/native-fl3-strings --after .lab/native-fl-curve-strings --fl3-curves
python3 research/native_module.py --usr "$SONY_USR" --bundle .lab/native-fl-01 \
  --with-bootstrap --spatial-settings-only \
  --capture-look-proof .lab/lut3d-fl2-reference-private/proof.json \
  --capture-controls --save-dialog --preview-cycle --dual-look --look-banks --leica-look --film-curves
```

The dedicated five-point deployment entry is `deploy_fl_curves.py`. First generate the package:
```sh
python3 deploy_fl_curves.py --build-dir .lab/native-module-fl3-curves
```
When the device is connected to the experiment virtual machine, use the package path that was output:
```sh
python3 deploy_fl_curves.py --package /absolute/path/update-r13-curves-PACKAGE \
  --host-identity-check --write-device
```
The install order is Simplified Chinese resource, English resource, module; each uses an independent backup and log. It checks exactly the r12 module, the language files, viewUnified2.so and the model version, rejects an already existing transaction of this round, and after installation fully reads back the new and old files and confirms /usr is restored to read-only. Existing user configuration is not rewritten during the install stage; the schema-4 migration happens when the resident module starts, and the new format is written only on the first confirmed save. A mid-way failure requires examining the evidence; the whole package must not be written again automatically. This deployment package applies only to this project's accepted r12 baseline.

### In-camera algorithm preview on a real photo

The user wanted to see the effect first, so a JPEG previously shot with this A7M3 was converted to sRGB, scaled to 576×384, and the FL3 color applied on the Mac as the comparison base image. Then, through the temporary module of [film_photo_probe.py](../research/film_photo_probe.py), the camera body's CPU ran grain 9, halation 9 in an independent buffer, and the RGB was fetched back; the 663,552 bytes match the Mac reference byte-for-byte. The comparison image and proof are in `.lab/film-photo-probe/1794659348709803000/`. The temporary module and results have been cleaned from the camera; the camera is still the r12 color version. This test did not use the camera's live view, capture or playback interfaces, and did not write firmware.

The user confirmed the right side of the comparison image as the target. That image uses grain 9, halation 9, radius 16, seed 1987, all five points zero. The radius and grain texture are rendered at the pixel scale of the 576×384 reference frame; a full-size JPEG needs to match the relative scale and cannot simply copy 16 pixels. The seed is for reproducing that image, not a parameter that should be fixed for every new photo.

### 2026-11-14 latest progress: in-camera algorithm ran successfully, feature version not flashed

The user asked for grain and halation to be implemented and flashed by us. This round did not reflash the color package, and did not treat the simulated pixel test as taking effect in real live view/photos. A new [film_frame_benchmark.py](../research/film_frame_benchmark.py) and corresponding C tester run the existing in-place YUV kernel on this A7M3 through a temporary module; it processes only simulated UYVY images that it allocates itself and does not touch Sony image buffers, parameters or persistent firmware. Before running it checks the model and internal version, and after returning confirms the temporary module and report files were cleaned up.

Evidence `.lab/film-frame-benchmark/1794658783903127000/live.json`, `live.bin`. All 12 combinations returned 0, and the output checksums match the Mac ASan/UBSan reference item by item; with the effects off the output is unchanged. The verification here is a comparison of per-frame FNV-1a checksums; no byte-for-byte comparison of a full-frame readback is claimed.

| Simulated image size | Grain 5 | Halation 6 | Grain 5 + Halation 6 |
|---|---:|---:|---:|
| 320×180 | 13.964 ms | 27.099 ms | 34.591 ms |
| 640×360 | 56.343 ms | 106.311 ms | 136.612 ms |
| 960×540 | 127.639 ms | 239.756 ms | 311.438 ms |

The timing includes only validation and the algorithm, excluding test image generation and output checksumming; each item was measured only once and cannot be regarded as sustained throughput or real capture latency. Halation radius is 3, fixed seed 1987. The last item triggered the inter-frame time budget flag `stopped=1`, but all 12 items completed; it is not a watchdog that can interrupt a single frame. The 24 MP time was not scaled proportionally and presented as a measured result.

This proves the algorithm can execute on the camera body's CPU; it **does not prove that the live view or JPEG interface is connected**. Currently one pass of both effects at 960×540 takes 311 ms, and inserting it synchronously into live view would cause obvious lag. The real producer/completion notification and write ownership must be found first, and then a decision made between the image processor and a measured optimized implementation; the existing CPU kernel cannot simply be wrapped as a usable real-time version and flashed. The persistent version in the camera is still the r12 color version described below.

`proof.json` keeps the source identity and offline reference generated before that run, so `camera_run=false` in it is the pre-run state; the on-camera execution result is as in `live.bin/live.json` in the same directory. The tester has since been changed to additionally record the on-camera result hash and cleanup state after a successful run; the source hash in the old report was not modified to pass it off as a new build.

The user then explicitly asked to get an on-camera flash result first; this round rebuilt, verified and completed the r11→r12 write as the **FL3 color version**. The actual module is 79,840 bytes, SHA-256 `b83d38c9867d50b3345b72813879b73b6659e375c36625a6f68e90d64bb493f7`. The three transactions (Chinese, English, module) are all phase 100 with error 0, the complete new files and old backups passed readback, the loader and WBI keep their original values, and `/usr` was restored to read-only. After a cold boot the user reported "FL3 is there, but the curve, grain etc. were not flashed", which matches the scope of this package containing only the color; it cannot be marked as full FL3 feature acceptance complete.

The two 128-byte settings files are byte-for-byte identical before and after the write; no parameters were saved or reset on the user's behalf. In the earlier read-only check, FL2 Fade 9 had not been saved and the file still had 6; a cold boot should restore the saved value. FL has saved `[8,3,-4,0,4,3,1,3]`, FL2 has saved `[5,3,-3,6,-3,1,3,1]`. The new module migrates to the three-set format at boot, with FL3 defaulting to `[0,0,0,0,0,0,3,0]`.

`.lab/native-fl-releases/update-r12-fl3-r0obrlwd/` contains only the FL3 color, name and three sets of the original parameters; it **does not contain the seven new adjustment items on this page**. This package cannot be delivered as the grain/halation/five-point version. It uses the accepted r11 as its exact pre-image, with three independent transactions for Chinese, English and module; its `--write-device` was not run this round.

After the old package's source verification expired, its hash was not modified and it was not used directly. The new package is `.lab/native-fl-releases/update-r12-fl3-jww9bxu6/`, with write evidence in its `write-1794655693474793000/`. Before the update, the module, capture color table, save/cancel, three-set switching and simulated cold-boot tests were re-run, and the host flow check of the three bound packages was completed. **This time only the color and the third set of the original parameters are delivered; the seven new adjustment items (grain, halation, five-point curve) are not included.** They continue development according to the status below.

The in-camera backups `/usr/lib/.a7fl-70e12df5.orig`, `/usr/share/app/.a7fl3-zh.orig`, `/usr/share/app/.a7fl3-en.orig` have been checked; the transaction logs are `/setting/A7FLUP12.LOG`, `/setting/A7FL3ZH.LOG`, `/setting/A7FL3EN.LOG` respectively. This camera has already completed this package; **the same write command must not be executed again, nor the flash resumed automatically**.

The cold-boot readback `.lab/native-inspect-fl3-r12/read-1794655927008558000/` confirmed `resident-ready`, `fault=0`, `last_error=0`, current mode 3. The live view table and the two CAP tables match the running FL3 zero-value recipe byte-for-byte, and the fourth table stays stock. Generation 44 has been migrated to schema 3, the FL/FL2 saved values are fully retained, and FL3 is the default third set; the saved record still selects FL2, and having currently switched to FL3 gives `dirty=1`; Save was not pressed on the user's behalf. The user confirming that the entry exists does not mean grain/halation/curve are integrated, and the JPEG real-shot effect or all menu operations were not marked as accepted on that basis. For this diagnostic tool, 2,155 ARM stock accessor checks and 2,844 host parsing checks passed.

## Native five-point curve and storage progress

New [a7-fl-fivepoint.c](../payloads/a7-fl-fivepoint.c): directly processes the 1280-byte 5×9×9 grid used by the camera, supporting the signed-byte nodes of live view and the two encodings of the capture tables. The five point positions are `0,64,128,192,256` in the native luminance domain, moving 4 units per level. It preserves the trailing 810 bytes of chroma and the 65-byte calibration tail; per-node valid upper and lower bounds for the capture side can be passed in. The projection keeps both per-column monotonicity and the encoding bounds, including the cases where the stock negative encoding of the black point and the out-of-range encoding of the white point are clamped by physical luminance. This function is linked into the five-point curve candidate on this page.

New configuration schema 4, enabled only under the `A7_FL_FILM_CONTROLS` experimental compile switch: each of the three looks saves the original eight items and the seven new ones, 45 signed 5-bit values in total, 225 bits packed into the existing 128-byte record. It reuses the stock table identity, build number, generation, candidate CRC and record CRC; mode switching does not change the serialization position of the three sets of data. All new fields default to 0. The old schemas 1/2/3 remain compatible; the old eight items and the FL/FL2 recipes are not replaced by migration. The offline build entry is `--film-curves`; the ordinary build continues to use the original settings format.

- `research/film_controls_test.py`: native curve, three-set data encoding/switching, migration, reserved-bit rejection and boundary tests. Mac ASan/UBSan and ARM QEMU outputs match.
- Run again using the two real settings backups already read from this camera: **5,212 cases, 3,116,500 checks** passed; the two original records are first round-tripped byte-for-byte, then migrated and checked look by look; the FL/FL2 original values are retained and the new fields are zero. Only the local backups were processed; nothing was saved to the camera.
- The actual dual-slot store passed 127 torn-write positions and read/write fault checks under both the old build and the schema 4 build. In schema 4, non-zero grain and curve values also take part in the save/restore tests; this proves parameter storage, not that the corresponding image effects are connected.
- `research/native_capture_controls_test.py --film-curves`: using the local stock tables and the three recipes FL/FL2/FL3, checks the two CAP encodings, **5,376 combinations** in total. On Mac 54,007,381 checks passed; ARM runs the stock `Create` packer, covering strengths 1...8; after the curve the nodes still satisfy the capture-side range, and the calibration and chroma data are unchanged. Cold-boot recovery of an unknown five-point table was not tested, and nothing was actually written to the camera.

```sh
python3 research/film_controls_test.py
# Optional: offline migration test using the two settings files already read back
python3 research/film_controls_test.py \
  --legacy-records /absolute/path/preference-0.bin /absolute/path/preference-1.bin
python3 research/native_capture_controls_test.py \
  --route .lab/lut3d-fl2-reference-private --dual-look --leica-look --film-curves
```

The latest evidence is in `.lab/film-controls-private/proof.json` and `.lab/native-fivepoint-capture-test/proof.json`. Both reports explicitly state `flash_ready=false`. The source verification already includes the new kernel, the configuration code and each test; the earlier r12 pass records are not carried over as verification of the new version.

The five-point curve is now connected to the reusable live view table generation function `a7_fl_fivepoint_preview`, as well as the CAP table generation function `a7_capture_generate_curve` and the two-table transaction `a7_capture_apply_curve`. Verified on Mac and ARM QEMU with the local private stock tables: the five knobs each change the live view luminance nodes of FL3, and zero values keep the original table; a failure of the second CAP write restores the first write, on success both tables match on full readback, and Off restores the stock tables. 54,007,458 checks in total on Mac. The transaction test uses simulated properties; the menu, save and restore are connected to an independent candidate, and a real cold boot has not yet been verified.

### Write-ahead record for unsaved curves

The five-point menu now has three pages (6/6/3 rows), and "Save" keeps its original action ID. The stock menu component verified in QEMU the five knobs, the negative value options and cursor restore to the saved values; the regression test of the original two-page menu passed at the same time. Simplified Chinese and English labels were added, and it was verified that all 7,594 original entries are retained. Output `.lab/native-adjust-film/report.json` and `.lab/native-fl-curve-strings/proof.json`; the language packs are not yet installed.

A new transaction coordinator for the three tables uses separate user configuration and work records: before preview it first preserves the old and new states, and only an explicit save updates the user configuration; on reboot it checks whether the three tables are byte-for-byte equal to a known state, then re-applies the confirmed values. Cancel can restore in reverse, and on encountering an unknown table it stops before writing. Both Mac and ARM QEMU passed 156 cases, including reboot without saving, reboot after saving, three write interruption points and 127 record torn-write positions. The independent `A7FW0/1.CFG` file I/O was also tested with actual temporary files for creation, file and directory sync, directory sync failure and namespace isolation. The tests above did not run the camera file system. The resident candidate verifies the boot and menu save events through a separate integration fixture.

New [a7-fl-worklog.c](../payloads/a7-fl-worklog.c) and [film_worklog_test.py](../research/film_worklog_test.py). This is the coordinator needed for five-point curve recovery: it uses an independent `A7FLW001` identifier and work sequence number, and keeps two complete sets of schema-4 parameters (before and after); it first persists and fully reads back the target record, and only then allows the caller to change the color tables. It does not write the user-confirmed A7FL configuration, does not automatically save the user's selection, and did not access the camera.

Boot recovery can use these two sets of parameters to regenerate the three exact color tables and identify byte-for-byte the old/new combination when power was lost between the writes of tables 0/1/2; it also verifies the preview candidate CRC and rejects any unknown table. After a lost write acknowledgment, a short write or a readback failure, automatic retry is forbidden; a half-written inactive record is not overwritten. Before the next record is prepared, the caller must confirm that all three target tables are applied, or all restored to stock; otherwise the old endpoint cannot be retired. Actual file integration must also guarantee persistence of the file and the newly created directory entry; in-memory simulation results alone cannot be used to claim power-loss durability is verified.

`python3 research/film_worklog_test.py`: Mac ASan/UBSan and ARM QEMU both passed **150 cases, 6,300 checks**, including the 8 old/new combinations of the three tables, rejection of a differing value at each of the 1,280 bytes of each table, 127 short-write positions, written but acknowledgment lost, two-stage read failure, sequence number conflict/exhaustion and independent record domains. Evidence `.lab/film-worklog/proof.json`. This is a standalone test, and the report is marked `resident_integrated=false,flash_ready=false`; for the integration evidence of the resident candidate see `.lab/native-module-fl3-curves/proof.json`.

## Algorithm and default preview

The implementation is [a7-film-texture.c](../payloads/a7-film-texture.c); input and output are independent 8-bit sRGB RGB planes. The FL3 color is applied first, then the curve, halation and grain are processed. The desktop preview defaults to grain 5, halation 6, curve `+2, −3, 0, +2, −2`; these are not the camera's current settings.

- The five-point input luminance positions are `0,64,128,192,255`. Each level moves the output luminance by 4 code values; the endpoints are limited to 0...255 and kept non-decreasing. Adjacent points are linearly interpolated, and the luminance difference is added back to RGB; with all zeros the pixels are preserved exactly. The limits cause plateaus at extreme adjacent settings; dark tones are not allowed to be brighter than light tones. Pure black cannot be lowered further and pure white cannot be raised further.
- Grain combines deterministic triangular-distribution noise with a 2×2 spatially correlated component; the three channels share the same grain. It is more visible in the midtones and weakened in the darkest and brightest regions. The seed is only for reproducible tests; future live view integration also needs an explicit frame seed strategy, and a fixed noise pattern cannot be treated as a finished dynamic film simulation.
- Halation produces a mask from regions whose post-curve luminance exceeds 200, averages over the surroundings, and subtracts the center highlight amount. Positive levels add it back as red, green, blue `1,3/8,1/8`; negative levels subtract the same luminance from all three channels. The radius 1...16 is in **pixels at the current input resolution**. It is a simplified highlight diffusion reference and does not replicate the physical scattering of film emulsion.
- The blur uses a ring row buffer, with no heap allocation, file access or floating-point arithmetic. The work area at maximum radius is about `70 × width` bytes, 420,000 bytes at width 6000, and **input and output RGB full frames are needed in addition**. Each RGB plane at 24 MP is about 72 MB; desktop success cannot guarantee in-camera memory or real-time speed.
- It rejects out-of-range parameters, size/stride/length errors, arithmetic overflow, disallowed aliasing and an unaligned work area. The current interface does not support in-place overwrite, and did not access Sony buffers.

Reproducing on Mac (Clang, the ARM GNU toolchain and QEMU already present; the preview additionally needs Pillow):

```sh
python3 research/film_texture_test.py
python3 research/film_texture_preview.py \
  --input /absolute/path/photo.jpg --out .lab/fl3-film-preview \
  --grain 5 --halation 6 --curve 2 -3 0 2 -2 --radius 8 --seed 1987 \
  --assume-srgb
```

When the photo has an ICC profile it is first converted to sRGB; without ICC, use `--assume-srgb` only after establishing that the source is sRGB. Output is `comparison.png` (original/FL3 color/all effects), `detail.png` (original-size crop at the same position), `curve.png`, the full PNG and a `proof.json` containing the source hash. User photos and outputs all stay in the commit-ignored `.lab/`.

Mac ASan/UBSan and ARM QEMU use the same C kernel and each passed **1,055 cases, 2,100,009 checks**, with matching full output checksums. Coverage includes the independent 2D halation reference, different sizes and edges, the full single-point range of each curve point, monotonicity, zero-value identity, grain reproducibility and seed differences, padding and work area boundaries, and abnormal input. Evidence `.lab/film-texture/proof.json`. These are not camera capture tests.

## Self-built real-time frame interface and in-place YUV kernel

[a7-film-frame.h](../payloads/a7-film-frame.h) and [a7-film-frame.c](../payloads/a7-film-frame.c) add this project's own frame interface. It is not the Sony SDK, and is not registered with an actual producer. It supports explicitly declared linear, progressive, 8-bit BT.709 NV12, NV16, YUYV, UYVY, handling full range and video range separately. Grain and warm halation are processed in place; the five-point curve is expected to be done in the upstream color table and is not applied a second time.

- No full frame copy; the work area is `width × (radius + 6)` bytes. It switches to per-column accumulation, a ring buffer of the original highlight mask and row-by-row horizontal sliding sums; NV12 chroma merges the results of two rows. At the confirmed sample-image scale, the radius is 16 at 576 pixels wide, 27 at 960 wide, and 167 at 6000 wide with a work area of 1,038,000 bytes. Above 576 pixels wide, the grain is interpolated in the original sample-image coordinates, so that the grain is not averaged away when viewed reduced.
- The native adapter must provide acquire, CPU sync, device sync and release. A non-blocking lock prevents re-entry, and parameters are snapshotted before acquire; every path that has obtained a lease releases exactly once. A sync failure passes on the quarantine/discard flag, and the frame cannot be handed back as displayable.
- Format, stride, size, length, address overflow, plane/work area overlap and control object aliasing are all checked; undeclared compressed or tiled images are not accepted. Zero strength is byte-for-byte identity, including the head and tail margins outside the video range.
- The three parameter sets of schema 4 can be converted into grain/halation parameters, and Off mode is zero effect. Live view and final image each use an independent work area and lock; settings are snapshotted before acquiring the frame, and after the frame is obtained the radius and seed are determined from the actual width and frame sequence number. This dispatch is not yet bound to Sony's stock frame producer.

`python3 research/film_frame_test.py`: Mac ASan/UBSan and ARM QEMU both passed **7,307 cases**, with matching results. The two-path fixture confirms that the FL3 9/9 settings produce the expected pixel changes, that a settings change during frame acquisition does not contaminate a frame whose processing has already started, that a final-image sync failure quarantines only that final-image frame, and that when Off the live view pixels are completely unchanged. Evidence `.lab/film-frame/proof.json`. The fixture's buffers and sync callbacks are provided by this project; the in-camera LCD/EVF or JPEG final image effect was not verified, and flashing cannot be based on this.

`python3 research/film_frame_benchmark.py --full-size` separately verified its own UYVY buffers at 576×384, 960×540 and 6000×4000. At each size the grain, halation and combined results all change pixels, and Off keeps the checksum unchanged; the full-size double effect took about 715 ms in one test on this machine with ASan/UBSan. Evidence `.lab/film-frame-benchmark/1794661466336355000/proof.json`. This mode forbids USB, to avoid bringing the 48 MB synthetic frame allocation into the camera; this time cannot be extrapolated to in-camera performance. Only after the pixel format and frame handoff have on-camera evidence can this kernel be connected and the actual timing re-evaluated.

## Investigation of the actual buffers and the DMM query interface

Both rounds of the RAM recorder have been unloaded and the original import slot restored; no pixels, parameters, color tables or firmware were changed:

1. `.lab/yc-trace/1794640272339881000/`: 79 mappings, 132–3072 bytes, all small descriptive information.
2. `.lab/yc-trace/1794640878101357000/`: 74 mappings, 1 DMM Open, 2 YC size returns. Image handle `0x44b2`, valid area 1616×1080, canvas 1920×1080; yet what was actually Opened is another handle `0x44b4`, which maps only 3072 bytes. So this address cannot be read or rewritten as a 1616×1080 pixel area. Both call sites belong to capture/playback-related calls; a continuous live view frame callback has not yet been observed.

New [a7-dmm-channel.c](../payloads/a7-dmm-channel.c): uses the exactly pinned 4.04 stock DmmCh constructor/destructor and message transport, and builds its own independent reply queue. The Info/Open/Close requests are compared byte-for-byte against the stock functions; the message header, the queue and (on success) the handle are matched, and remote failure is distinguished from transport timeout. A timeout does not resend and does not release the queue awaiting a reply. Even if Open succeeds, it only shows that the DMM reference holds; it **does not mean the CPU has obtained exclusive write permission**. For Open reply `+8` it is currently only known that the value 1 was once observed; it is not passed off as a proven segment count.

`research/dmm_channel_test.py --library "$A7M3_USR/lib/libBizFw.so"` runs the stock constructor/destructor and request producers in QEMU, substituting only the queue transport. The early **54 cases, 2,016 checks** passed, later extended to **60 cases, 2,163 checks**, including checked cleanup of old error replies, a query within a one-shot call, a 200ms explicit wait limit, delayed replies and no duplicate sends. Evidence `.lab/dmm-channel/proof.json`; it still does not prove real frame ownership.

Directly querying the old handle after capture ended returned the raw reply `1380fbff0000b86000000000000000000000000000000000`, remote status −5; no memory was opened, and it cannot prove the handle still belongs to the original image. Error replies do not echo the success handle, and the matching and cleanup rules were corrected accordingly. The temporary queue and anonymous state were finally cleaned up; evidence `.lab/dmm-query/1794642142404650000/`, `constructed=0,pending=0,held=0,retained=false`.

The next tool is `research/yc_trace.py --kind unit_query`: during one valid size return it queries the corresponding handle and keeps the 60 bytes of metadata from that moment as a pair; it explicitly waits at most 200ms, after which it keeps the unfinished queue for the stop operation to read, and does not repeat the request. It only queries Info; it does not open memory, map physical addresses or change the picture. The ARM import hook covers all original parameters and return values, and unloading completes under the lock; when busy or awaiting a reply it keeps the disabled hook for later cleanup, and does not free the allocation while the code may still be in use. Runtime state and results are as in the corresponding `live.json` under `.lab/yc-trace/`.

The previously installed recorder is in `.lab/yc-trace/1794642639324131000/unit_query/`. After the user took a shot, a successful Info was obtained: `138000000000b860010001000100000000c03f0000000000`. A successful Info likewise does not echo the handle, and the earlier over-strict handle check was corrected. Then the bytes of the originally installed hook were verified exactly, and a cleaner that allows only stop was used to restore the original import slot and release the queue. Final evidence `.lab/yc-trace/1794653107611400000/unit_query/`: `status=2,armed=0,constructed=0,pending=0,held=0,poisoned=0,disposal=0`. The old source report is kept as historical evidence; its hash was not modified to pass it off as a new verification.

The handle of this successful Info is `19393`, still corresponding to the 1616×1080 valid area and 1920×1080 canvas. Reply `+16` is `0x3fc000=4,177,920`, exactly equal to `1920×1088×2`; this is a capacity/layout clue, the pixel arrangement is not yet confirmed, and it is not proven to be continuous live view or full-size JPEG pre-encode data.

`.lab/memory-read-probe/1794653238393105000/` obtained the kernel memory map through native read-only proc access: System RAM is `0x00000000–0x3fffffff` and `0x80000000–0x8fffffff`. Reading proc directly through the Sony file interface returns empty content; the empty string cannot be treated as the actual memory map. Later read-only dumps must still obtain the stock DMM reference first and go by the range it returns; the memory map itself is not a license for arbitrary reads and writes.

`--kind unit_frame --memory-map <local read-only report live.json>` adds a one-shot Info→Open→read-only dump→Close. It reads only when the original call is still active, the Info/Open lengths agree, the size is 1–8 MiB, and the address lies within `0x10000000–0x40000000`, a further narrowed range inside the low DRAM above. It uses bounded pread on read-only `/dev/mem`, 4096 bytes each time; the dump has a one-second check deadline. It exclusively creates `/tmp/jiritsu/a7yc-frame.bin` and does not overwrite an existing file; on failure it deletes the partial file it created. USB stop only handles unfinished replies and closing, and never reads pixels belatedly after the original call has ended. After the full download to the private `.lab/` and a length/hash check, the in-camera temporary copy is deleted. This is a diagnostic read; holding a reference is not claimed to give exclusive pixel modification rights.

Current offline evidence `.lab/yc-trace/1794653839634963000/unit_frame/`: DMM 58 cases/2,138 checks; dump errors, read-only parameters, short reads, partial writes, timeouts and cleanup are 21 cases/5,253,995 checks each on Mac ASan/UBSan and ARM; import hook 13,460 cases/34,613,440 checks; lifecycle 23 cases/172 checks. Until a dump succeeds with a real shot, it cannot be claimed that actual pixels were obtained or that the film kernel was directly connected.

The real result after the user shot again is in `.lab/yc-trace/1794654023984580000/unit_frame/`: handle `21759`, a successful Open returned physical address `0x3c000000`, length 4,177,920; Close also succeeded. The read-only dump stopped after completing 392 reads, 1,605,632 bytes, within the one-second deadline (`dump.status=-6`), and deleted the incomplete temporary file by design. The original import slot, reference and queue were all cleaned up: `status=2,phase=4,constructed=0,pending=0,held=0,armed=0`. There is no usable complete frame file. A subsequent read-only query of this handle already returned −5, and the query queue was released; evidence `.lab/dmm-query/1794654146378549000/`; the stale handle is not used to keep accessing the old physical address.

Hence the new `--kind unit_sparse`: it matches only the observed 1920-byte row hypothesis and the 4,177,920-byte unit, keeps one row out of every 16, dumping 261,120 bytes in total, and still keeps the one-second deadline. The sampling is a byte-position rule; it does not claim the arrangement is confirmed as NV16. `dmm_frame_preview.py` generates previews explicitly labeled as hypotheses for NV16, NV61, YUYV, UYVY, I422, YV16, leaving the source data unchanged; the valid crop and vertical sampling corresponding to each interpretation are handled separately. Until a real-shot dump exists, no fake image is generated to pass off as the actual picture.

Sparse-sampling offline evidence `.lab/yc-trace/1794654371940299000/unit_sparse/`: DMM 60 cases/2,163 checks; sparse dump 21 cases/1,311,163 checks on both Mac ASan/UBSan and ARM; hook 13,476 cases/34,654,530 checks; lifecycle 23 cases/172 checks.

The sample was successfully retrieved and cleaned up; final evidence `.lab/yc-trace/1794654621946205000/unit_sparse/`. The install record `.lab/yc-trace/1794654483838428000/unit_sparse/` is historical only; **there is currently no active recorder**. Final `status=2,armed=0,constructed=0,pending=0,held=0,poisoned=0,phase=4,disposal=0`; the import slot was restored, the reference closed, the reply queue released, and the in-camera temporary frame file deleted after the full download and hash check.

Real unit handle `23766`; Open returned physical address `0x3c400000`, length `4,177,920`. 136 sampling reads succeeded, dumping **261,120 bytes**, SHA-256 `08eeb5224d2158ae8452f70c449e35a249e02d440db0597931f4b727004ba4be`. The old handle and address only record this one call and must not be reused directly later.

The eight arrangement candidates generated by `dmm_frame_preview.py` have been actually viewed: the **UYVY** candidate reconstructs the transparent cotton-swab box with a blue lid, the white label and the beige background, with natural text and colors; the other arrangements show obvious stripes or color casts. Under this interpretation the source stride is 3840 bytes, the allocated height 1088, and the valid picture 1616×1080; the existing sample covers only the left 960 pixels and one out of every eight scan lines (the last one is padding). This provides actual visual evidence for 8-bit packed UYVY; **BT.601/709, full/video range and exclusive write permission are not verified**. The candidate images are not FL3 effect images, and the vertically subsampled 960×135 PNG cannot be treated as a complete photo.

The call site of this capture is `libObj+0x33c5dd`. The stock function starts at `0x33c594`, then reads `YcStateInfo` and `ImageOutTimInfo`, and the log is explicitly labeled `[InfDecoder]<IMAGE_SIZE_INFO>`; another size reader is `ObjRenderer::ExecCommandGetYcDataParam`, return point `+0x2af899`. The evidence so far points to the decode/display handoff path; it cannot be labeled as a continuous live view or full-size JPEG pre-encode callback. The next step should be to trace the specific producer and consumer, and no longer substitute repeated whole-frame reads for locating the path. This time no pixels, parameters, color tables or firmware were modified; the real camera is still the accepted r11.

Further checking of the direct call `0x33ce82 → 0x33c594` and the adjacent `SeqDecResize` / `OUTPUT_YC_STD_DATA` logs confirmed that this sample passed through the metadata print function of the decode-resize output. [yc_route_audit.py](../research/yc_route_audit.py) pins the stock library hash, the call instructions, the log addresses and the actual capture return address, verifies the download and reference cleanup state, and outputs `.lab/yc-route-audit/proof.json`. It only does local reads and attached no new recorder. The static direct-call check does not cover indirect calls or scheduling; nor does it equate Info/Open with frame write permission.

```sh
PYTHONPATH=.lab/research-deps:research python3 research/yc_route_audit.py \
  --object-library "$A7M3_USR/lib/libObj.so" \
  --avcam "$A7M3_AVCAM" \
  --trace .lab/yc-trace/1794654621946205000/unit_sparse
python3 research/dmm_frame_preview.py .lab/yc-trace/1794654621946205000/unit_sparse
```

`decode-candidates/*-display.png` are sampled previews with the display aspect restored according to the candidate geometry; missing scan lines are only interpolated, UYVY shows only the left crop, and no FL3 effect is added. The color matrix and range are still not determined, so these previews cannot be used for color matching acceptance. There is currently no need to repeat the same sampling test shot; the AV-CAM real-time processing chain and the complete pre-encode frame handoff should be located first, and then an experiment designed that can distinguish the two paths.

The same audit tool can also check later AV-CAM candidates: the log reference at `0x17185c` belongs to `VdfInputCmdUpdateYuv::UpdateYuvThrough`, and `0x1757ce` belongs to `VdfInputCmdUpdateYuvPin::UpdateYuvThrough`. `SoftFocus_Base` has a log reference at `0x34f6d4`, and in the same region there are the calls `0x34f668 → 0x54cb2c` and `0x34f6ca → 0x54ccd4`. Only identity, names and instructions are pinned here; the parameter semantics of the two callees, producer ownership, cache synchronization or FL3 compatibility are not yet proven. They are **AV-CAM file offsets, not Linux writable addresses**; these locations were not called or modified on the real camera.

The later `.lab/yc-route-audit-film/proof.json` further pins the source, target and work area address check logs of the soft focus call, as well as the call chain `0x54ce4e → 0x7d4d6a → 0x54a7a4`; these unknown interfaces have still not been executed on the real camera. Another candidate was confirmed through RTTI and vtable to be `ModuleImageFilterArtfilterOriginal`: the object created by its execution helper `0x6b4f6a` is actually a `ModuleResize` (constructor `0x12a1c0`, vtable `0x10e41d8`), which then calls `0x6b95e8`. This helper cannot be taken as the grain algorithm merely because the class name contains Artfilter. These local static assertions all passed; no real-time frame producer or pre-encode modification interface was confirmed.

The handoff point of the main JPEG has been located in `Stage_EncodeJpeg.cpp`, AV-CAM file offset `0x34018c`. [jpeg_stage_fixture.py](../research/jpeg_stage_fixture.py) runs in QEMU this stage, the stock descriptor allocation wrapper, the request packing and the send/wait logic, and separately runs the shared handle wrapper; the underlying allocation, channel, transport and final image publishing use fixtures. **31 cases, 1,447 checks** passed:

- The stage takes the source unit handle from context `+0x62f6`; request `+0x1c` uses the return value of the derived description function. That function, `AllocSetStdYc`, allocates a unit of type `0xe0b00` and internally keeps the original source handle in the 60-byte image description; getting the derived handle in the request does not mean getting independent writable pixels.
- The success path first waits for the ACK, then for the completion reply, and publishes the final image using the value in the completion reply. The tests cover resource unavailable, send failure, ACK or completion failure and so on, and check the cleanup order when the final image is not published.
- Both located calls in `SyncYCOut.cpp` set the flag that copies the 40-byte handle description; another branch calls `MemoryHandle::AllocShare`, requesting a shared reference by the original unit type and handle. The fixture verifies the invalid handle, underlying failure and valid length limits of the shared branch; it did not run the LCD/EVF frame scheduling. Which of the candidates actually feeds frames continuously to the screen still needs to be checked against on-camera frame sequence numbers and receiver records.
- The stock soft focus path also reads context `+0x62f6`, but its address translation and work area cannot be directly regarded as a CPU-writable buffer. The actual pixel format, stride, access permission and cache synchronization of the main JPEG, and the separate entry for continuous live view, are still to be verified. The fixture did not run the sensor or the encoder, and did not connect to the camera. The two reports are `.lab/jpeg-stage-fixture/proof.json` and `.lab/yc-route-audit-jpeg/proof.json`; this frame interface investigation has no deployable grain/halation version yet; the later r13 delivers only the five-point curve and does not reuse the r12 install package.

```sh
python3 research/jpeg_stage_fixture.py --avcam "$A7M3_AVCAM"
```

Another display candidate is in the Scalar SA completion callback of AV-CAM. The stock `SA_EXEC_PROGRAM_COMP` path calls `replaceYcSdsYcData` (file offset `0x4e88a0`); depending on a flag, this function puts the existing SA YUV input or output handle into image description `+0x08` and clears the two source slots. The adjacent SA notification path also has its own log and send call. `TransPathLiveView`, `TransPathSaThrough`, `TransPathSaProc` were also checked: the three reuse some helper functions but each has a separate entry, and the SA completion event cannot be used in place of evidence for ordinary live view. The static evidence is in `.lab/yc-route-audit-display/proof.json`.

The same QEMU fixture was used to run this stock selection function, covering both the input and output branches and the four kinds of missing handle. The stock code hands the selected handle to the preparation function, releases the unselected side and the RC, and updates the description; if any required handle is missing it returns 8 and does not publish the description or rewrite the source slots. **The extended fixture passed 37 cases, 1,539 checks in total**; evidence `.lab/jpeg-display-fixture/proof.json`. The test substitutes the underlying mapping, geometry calculation and resource release, and verifies only the handles and descriptors; it has not been proven that every LCD/EVF frame in ordinary photo mode passes through this SA branch, nor that the CPU can write the pixels. There is no new flashable version yet.

The Scalar `LiveView` path related to ordinary live view also contains an independent `StageAutoexec_jpeg` branch. This branch builds two address fields from the same resource, sets `640×360`, and submits a `ddl_jpeg` request; there is also `jpeg_comp` completion handling. For the static check see `.lab/yc-route-audit-live-jpeg/proof.json`. This chain is not the located main JPEG `Stage_EncodeJpeg`, and there is no evidence that it is the frame-by-frame display output of the LCD/EVF. Its addresses or input parameters cannot be treated as writable pixels of ordinary live view.

## Investigation of the stock grain/soft focus interface

After pinning the stock file identities of this ILCE-7M3 4.04, the following clues were found; the offsets belong to their respective files and cannot be directly treated as writable addresses of a Linux process.

| Location | Meaning verified this round |
|---|---|
| `libObj.so:0x46beb0` | Stock grain enum conversion; inputs 0...3 map to `0x293...0x296`, other inputs are rejected |
| `libObj.so:0x46bf08` | Stock soft focus enum conversion; inputs 0...2 map to `0x297...0x299`, other inputs are rejected |
| `av-cam.bin:0x6224b0` | Effect state checker, dispatching on the current mode in `state+0xec` |
| `av-cam.bin:0x622542` | Mode 7 checks coarse-grain black-and-white, comparing request `+0x0d` with the current `state+0xf0` |
| `av-cam.bin:0x622556` | Mode 8 checks soft focus, comparing request `+0x0e` with the same current strength field |

[film_effect_interface.py](../research/film_effect_interface.py) runs these three complete stock functions in QEMU RAM, simulating only the log and state providers. 265 cases, 74,276 checks passed; it confirms that the currently selected effect checks only its own strength, and the strength of the other effect does not take part in the check. It does not run real image processing, does not send hardware requests, and does not prove that modes 7/8 are available on this camera.

```sh
python3 research/film_effect_interface.py \
  --avcam "$A7M3_AVCAM" --object-library "$A7M3_USR/lib/libObj.so"
```

So what has been found so far is two branches of Picture Effect, **not a grain/halation interface that can already be independently overlaid on the color FL3**. Sony's [A7 III Picture Effect description](https://helpguide.sony.net/ilc/1720/v1/en/contents/TP0001653151.html) does not expose the two menu items here either; the [Creative Style description](https://helpguide.sony.net/ilc/1720/v1/en/contents/TP0001653152.html) points out that enabling Picture Effect fixes the style to Standard. It cannot be forcibly enabled and claimed to meet the requirement merely because the firmware contains the strings.

Later static tracing linked the checker to AV-CAM command `0x409a` (registry file offset `0x1174500`), receiving function `0x61e77c`. It takes the current mode from request `+8`; modes 7/8 copy the strength at `+0x0d/+0x0e` respectively into the same `state+0xf0`, and then call `0x329cfc` to reschedule. The downstream `0x32b214` moves the mode state and schedules an event; it is not a known RGB/YUV writable frame callback. This is static call evidence; the command was not sent on the real camera, and it is not proven that this path supports color grain, simultaneous halation or real-time preview. For the later progress of the read-only recorder and the DMM query see the previous section.

## Later grain research

For the separate optimization of grain and the camera CPU measurements see [grain research](grain-research.md): the pure grain output stays identical, and 640×360 and 960×540 are about 3 times faster; it is still not bound to real frames and not flashed into firmware.

## Remaining work before on-camera integration

1. The five-point curve menu, schema 4, three independently saved sets and restore after reboot were completed by r14 and accepted by the user; they are no longer listed as blockers for the grain feature.
2. The curve write-ahead record and resident boot are connected; the offline torn-write tests and the user's normal-reboot acceptance are recorded separately, and are not expanded into all power-loss failures having been verified on the real camera.
3. The user has changed grain to post-capture processing only. Now it is only necessary to confirm the actual writable frame interface between capture completion and JPEG encoding, and to verify ownership, stride, cache synchronization, lifecycle, per-shot timing and burst queuing; ordinary live view stays unchanged.
4. After the real interface and performance are verified, add the grain menu and three independent settings sets, and complete preflight, backup, write, readback and cold-boot acceptance under a new revision number. Halation is deferred for now.
