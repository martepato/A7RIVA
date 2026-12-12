# JPEG L/M/S post-capture effect adaptation

Grain, positive and negative halation, and positive and negative vignette now process JPEG L/M/S according to the real source-frame layout, keeping the independent settings of the six FL looks. On 2026-11-15 temporary real shots at the three sizes and the JPEG comparison passed, and the integrated module was written to the development camera and fully read back; acceptance from the cold-boot menu through to shooting is complete. The release entry point remains [v0.01](https://github.com/robinshie/Sony_A7M3/releases/tag/v0.01).

The verification scope is post-capture processing for full frame, 3:2, JPEG L/M/S. Acceptance has not been extended to live view, RAW, APS-C or 16:9. The program checks the format, image ownership, address mapping and bounds; when the conditions are not met it writes no pixels.

## Confirmed on-camera records

On 2026-11-15 the user shot L → M → S and played back normally. A read-only callback obtained three stable sets of DMM metadata before the stock StartTanzaku:

| JPEG selection | Two u16 at object +0x90 | Two u16 at +0x94 | +0x98 | +0x74 / +0x78 |
| --- | --- | --- | --- | --- |
| L | 6000, 4000 | 6080, 4000 | 80, 0 | 4000 / 4000 |
| M | 3936, 4000 | 6000, 4000 | 80, 0 | 2624 / 2624 |
| S | 3008, 4000 | 6000, 4000 | 80, 0 | 2000 / 2000 |

In all three the source range was physical address 0x1a000000 with capacity 0x03000000; the handle differs each time, and the handle of that shot must be used. The record file is `.lab/capture-geometry-read/1794740093186332000/geometry.json`, and `raw.bin` in the same directory is the raw readback. The recording module `.lab/capture-kernel/1794739677821934000` was disabled and pinned resident at the time, and has since been cleared by a cold boot.

These fields mix the source canvas and the output size; the two half-words at +0x90 cannot be taken directly as the final width and height for M/S. The stock `ExecTanzRcDistCalc` (AV-CAM offset 0x11a00c) also reads the tile parameters pointed to by the task's `+0x10 → +0x08`, using `+0x84/+0x88` and the object's crop fields; the encoder side separately takes the height from object +0x74/+0x78. The second round's in-call scaling plan `.lab/capture-layout-read/1794740964037119000` and a check of the stock consumer's instructions confirm: the source height is still 4000, and only later is it scaled vertically to 2624 / 2000. The source stride for L is 12160 bytes, and 12000 for M/S; the start offset is 160 bytes in all cases.

The post-capture static DRAM sampling `.lab/capture-size-sample/1794740357122326000` is for layout research only. It holds no image reference, cannot prove that the data at that moment still belonged to the corresponding final image, and cannot be used to pass pixel-write acceptance. The task structure is already freed after capture, so the old pointer cannot be followed for a later read. A `layout` route was therefore added that copies the task and the scaling plan within the call.

## Implemented and tested

- `payloads/a7-capture-geometry.h`: 64-bit bounds calculations on the dynamic width and height, canvas, ROI offset, stride and capacity; it does not itself judge the Sony format, nor does it grant permission to write the frame.
- `research/capture_dimensions_test.py`: runs grain, ±halation, ±vignette and combinations on synthetic UYVY frames with padding and a non-zero ROI; 30 groups, 43,185,858 checks, ASan/UBSan pass. The synthetic-size tests do not mean that M/S is wired up on the real camera.
- `geometry` / `layout` recorders: filter out other objects, prevent re-entry, and keep at most three immutable copies; a failed read does not reuse the previous shot's data. Read-only; they do not call DMM Open/Close and do not read or write pixels.
- Same bridge path in QEMU: 128 calls, 1,540 checks. The actual Sony encoder was not run in QEMU.
- The `layout` recording module `.lab/capture-kernel/1794740738177593000` has completed its read-only recording and been disabled. Dedicated command 0xa85, module name a7caplayout; it must not be mixed with the effect module.
- QEMU test of `auto` dynamic geometry with the stock Open/Close: 47,443,083 checks, padding outside the ROI unchanged, and format, mapping, ownership and lock anomalies rejected. The parameter interface covers 65,536 encodings and 10,830 valid combinations.
- The same `a7capauto` candidate passed the on-camera self-test, the parameter bridge and the L→M→S real shots, with 3 completed and 0 failed, and the user confirmed that shooting and playback were normal.
- The three shots automatically used grain 9, halation +9 and vignette −9 respectively; the before/after vignette pixels at the four corners and the center were checked byte-for-byte by an independent fixed-point reference; the processed source images passed comparison against their respective JPEGs. M/S use area resampling to approximate the stock vertical scaling, with a maximum RMS error of about 1.58/255 over 15 regions; this does not mean that the stock scaler is reproduced exactly pixel by pixel or that every parameter level has been shot for real.
- The three-effect combination this time took about 39.64 s for L, 26.16 s for M and 20.22 s for S (HZ=100), not including all of the stock encoding/card-write time.
- The ARM tests for the six-look menu, save confirmation, independent curve/parameter groups and cold-boot recovery pass; the upgrade core has 38,361 checks and 126 fault-injection points, and the 18 outer tests for preservation of the four settings copies and abnormal stops pass.

The real shots, raw samples and comparison results are stored in `.lab/capture-kernel/1794741362254373000`: `auto-samples.bin`, `auto-samples.json`, `photos/`, `jpeg-auto-proof.json`. Photos and personal configuration are not committed to Git.

Before the old capture callback was temporarily yielded, `research/geometry_handoff.py` verified the installed module SHA-256 and the kernel source identity and made full backups of the two settings slots and the two working slots; on readback all four were unchanged. Evidence: `.lab/geometry-handoff/1794739720986160000`. At that time a cold boot would restore the old module; after the subsequent formal write, a cold boot now switches to the new module.

## Write performed and subsequent acceptance

- New module SHA-256: `e5a530c3fe3790b829d3ee0cca7ff2628bf6a7a24f952c4f3cf46bcad8316feb`, 126,480 bytes; the original module is `5fb33e6955b81e02144463e6fb7e09aaa042b3e4df536fd9523854a91d2fa6d5`, 124,980 bytes.
- Kernel: `a7capauto` / `707362fc67da61b834757849fa056a2bb4c6d80a09f9469743e0a02e19f7bc0f`. Resident startup defaults to `diagnostic=0`, with parameters taken from the camera body's settings.
- Executed package `.lab/native-fl-releases/update-v001-auto-size-xd7cs4kh`, evidence `write-1794742237131275000/verified.json`. Transaction stage 100, errors 0; the full new module and the old backup read back identical.
- The two settings slots and the two working slots are unchanged byte-for-byte; the language resources, loader and WBI keep their original values, and `/usr` has been restored to read-only.

Executing this package again or re-flashing against the old pre-image is forbidden. The internal binding number 18 is only used to tell transactions apart; no separate r version is released.

Use the full six-look `native_module.py` arguments and add `--auto-size`; the three `--capture-vignette-*` inputs use, respectively, this auto kernel, the corresponding `auto-backend-live/.../proof.json`, and the same kernel directory containing the L/M/S JPEG evidence. Output: `.lab/native-module-six-auto-size`. `capture_auto_bind.py` requires the source, binary, self-test, parameter bridge, offline tests and same-candidate real-shot evidence to agree; when any is missing, the write gate cannot be passed.

`deploy_auto_size.py --build-dir ...` only prepares the package; it executes only with `--package ... --write-device --host-identity-check`. This machine's package has already been executed, and the write is not run again. After a cold boot use `research/auto_size_resident_read.py`, specifying this package's `18` binding, the `.lab/native-inspect-auto-size` inspector and the auto kernel directory above; it checks that the new module is resident, `diagnostic=0`, the processing counts, the last source layout and the six sets of saved values, without reloading the kernel or changing settings.

## Cold-boot acceptance passed

The user confirmed: "All six FLs are there, M/S shooting and playback are normal, reconnected to UTM." The subsequent read-only check `.lab/auto-size-resident-read/1794742632436575000`:

- The identities of the new module and both language resources match; resident-ready, fault=0, last_error=0.
- Kernel armed, diagnostic=0; cumulatively 5 processed successfully and 0 failed since this power-on. The count comes from the actual readback and is not interpreted as only two shots having been taken.
- The last source frame has the S layout: 3008×4000, stride 12000, start offset 160; the stock stage's subsequent output height is 2000.
- Currently saved: FL, schema 6 / generation 66, grain 3, halation +3, vignette −3; the menu, the save and the kernel selection agree, dirty=0.

`acceptance-final.json` separately records the hashes of the user's cold-boot feedback, the write readback, the same-candidate JPEG comparison and the read-only runtime evidence. The check did not reload the kernel or change settings. This module has been registered as the accepted baseline for subsequent updates.
