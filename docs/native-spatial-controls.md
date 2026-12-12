# Three spatial adjustments on the second page

Updated: 2026-11-12. **The settings function of the three items has passed on-camera acceptance: all can be adjusted, and the values are retained after saving and rebooting.** The current r5 keeps this capability; spatial image processing has not been hooked in yet, so for now the three items do not change live view or final images. For the latest release commands and baseline see the [native menu module](native-creative-look.md). The following distinguishes the experiments already executed from the hookup work still missing.

The historical settings verification build uses a separate build directory. The native menu fixture verified the second page's Sharpness −3...+3, Sharpness Range 1...5, Clarity 0...9, explicit save, cancel, and display of the values after a cold boot; adjusting the three items alone does not write the LUT. Only the offline build command is kept below; this historical version is no longer used to overwrite the current r5.

```sh
python3 research/native_module.py --usr "$A7M3_USR" --bundle .lab/native-fl-01 \
  --with-bootstrap --spatial-settings-only
```

A single-module replacement was once executed on this camera: the settings verification module SHA-256 is `bd01f7b1a0b6594c118613ca2b6c87debdcb17032bccd6ef43be14ffa8aaf274`, size 43,356 bytes, and the full readback matched; the r3 module backup is kept in the camera, and the loader and WBI readback are unchanged. The evidence is in the private `.lab/native-fl-releases/from-r3-jp4lycu1/binding/replace-1794408256706487000/`. That package was only for the update from r3 at the time and is not to be executed again; the next release uses the accepted r5 as its baseline.

| Adjustment | Done | Not done |
|---|---|---|
| Sharpness | Found the stock single-parameter request; on the real camera set −3 and +3, read back independently, then restored −1; the original style slot is unchanged | Menu binding, asynchronous completion confirmation, restore on turning off, re-application at boot, and final image comparison |
| Sharpness Range | Self-made spatial filter verified against a C reference; a two-state stock low-pass diagnostic has been confirmed in the JPEG processing record and restored | Actual filter response, five-level mapping, the live-view path, and menu hookup |
| Clarity | Self-made large-radius local contrast C implementation, verified with a Mac/ARM comparison | Same as above; not yet executed on camera body photos |

## Stock sharpness request

The exact target is ILCE-7M3 4.04, internal version `37114_13.2026020901`. The original SHA-256 of `viewUnified2.so` is `f561a1e5fa0d10d55727dd4a10ced97c9613b698a40b489ff9317634485e5129`, and of `libbackup.so` is `b6420f8f7cacade524e1ba7c5b0d8b06691c22ed793dca084fdf1c1d9ae092f3`.

The original Creative Style setter is at view library offset `0x420d18` and modifies the whole recipe and the save slot. The new adapter `payloads/a7-fl-sharpness-native.c` constructs only one parameter:

- Stock `Param<int>`: ID 392, value −3...+3.
- Stock request target `@M00B`, action 38.
- Allocation and object ownership transfer follow the original setter; the Backup write interface is not called.
- Returning 1 **only means the call has been issued**. The return register of the stock request is not a proven success flag, and "Complete" must not be displayed on that basis.

`research/sharpness_probe.py` builds offline by default; it accesses USB only with `--live`. The on-camera experiment first validates the model, version, the complete installed loader, and the r3 module, saves a full settings snapshot, and then binds the code bytes and current properties on each run. After the request, another read path checks the actual active value, and finally the original value is restored.

In this round the camera's original state was Neutral, third style slot, Contrast +1, Saturation −1, Sharpness −1. Nine byte properties were checked in total: the active style and three active parameters, the selected slot, the three in-slot parameters, and the in-slot style.

| Experiment | Active sharpness `0x0107018a` | In-slot sharpness `0x01070a1d` | Other 7 items |
|---|---|---|---|
| Original full setter: −3 / +3 | 253 / 3 | 253 / 3 | Kept original values |
| Single-parameter request: −3 / +3 | 253 / 3 | 255 / 255 | Kept original values |
| Restore at the end of each round | 255, i.e. −1 | 255, i.e. −1 | All identical to the original state |

The full setter is recorded in the private `.lab/sharpness-probe/1794392492648318000/`; the single parameter is recorded in `.lab/sharpness-probe/1794392832978275000/`. These prove only the parameter path and the restore, not the effect on final images. After the experiment the adapter was changed to ignore the unclear return value; this change has gone through the offline ARM tests again but the on-camera round trip was not redone, so the old payload's log must not be taken as hardware certification of the new binary.

Further static tracing found that libObj packs the sharpness message as AV-CAM control `0x403c`, and the receiver copies it into an internal sharpness field. Another control, `0x40f4`, adjusts SharpnessGain. The latter is not a confirmed Sharpness Range or Clarity interface. AV-CAM file offsets and runtime addresses belong to another address space and must not be written directly as Linux process pointers.

## Independent spatial algorithm

`payloads/a7-fl-spatial.c` processes an 8-bit luma plane. The independent-output interface is kept, and `a7_fl_spatial_inplace` is added: once the caller has confirmed exclusive, writable access, the same plane can be reused. It does not access camera body buffers and does not call the Sony ISP. The algorithm is this project's self-made approximation and must not be called the A7 IV stock FL algorithm.

- Sharpness −3...+3: the difference between the original pixel and a small-radius mean, added back with a signed strength; 0 means no sharpening.
- Sharpness Range 1...5: corresponds to radius 5...1 respectively, the larger the value the finer the processing; when Sharpness is 0 this item has no effect.
- Clarity 0...9: local contrast with radius 16, using a midtone weight, with the per-pixel change limited to ±24.
- When both are zero, luma is preserved pixel for pixel; constant regions stay unchanged, and boundaries use replicate extension.
- Uses rolling row accumulators, so complexity grows linearly with the pixel count; no heap allocation or floating point. Independent output needs a work area of `70 × width` bytes and a second luma plane. In-place processing needs only a work area of `96 × width` bytes, which is 576,000 bytes at a width of 6000 pixels; the original statistics of already processed rows are kept in a ring work area.
- Rejects out-of-range parameters, invalid size/stride, insufficient length, an unaligned work area, and disallowed buffer overlap.

The independent test uses a slow 2D convolution as the reference, covering 5 sizes, 7 patterns, and all 350 parameter combinations. Mac (ASan/UBSan) and ARM QEMU each pass 12,250 cases and 86,201,426 checks, including output consistency between the two interfaces, row padding, and work area boundaries. This test says nothing about camera body processing speed, color space correctness, or capture stability.

In addition, the reference algorithm was run on the decoded luma plane of the same A7 III 6000×4000 JPEG, and the same region was then cropped for comparison. The private `.lab/spatial-reference/fl-spatial-comparison.png` shows, from left to right, the original, `+3 / 1 / 9`, and `+3 / 5 / 9`; the three columns use the same display brightening. In this sample, range 1 enhances wider edges more visibly than range 5, and also raises shadow noise. The comparison image is offline verification, not an in-camera effect.

## Reproduction

Requires Mac Clang, the ARM GNU toolchain, and `qemu-system-arm`:

```sh
python3 research/native_spatial_test.py
python3 research/sharpness_request_test.py
# Uses the stock files on the user's machine; this command does not touch USB
python3 research/sharpness_probe.py \
  --usr "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha15_unpacked" \
  --model-only
```

The first two use only this project's source code. The sharpness adapter's QEMU test covers the valid range, invalid values, two allocation failures, and the single-parameter request structure; the stock setter fixture additionally covers 38,416 combinations. Outputs, input hashes, and real experiment records are in `.lab/`; Sony binaries and camera backups are not committed.

## Temporary image metadata probe

Further work found `C_DataflowInfra_StdData_YC::GetEntry_ImageSizeInfo` in `dataflowInfraFramework.so` (offset `0x22300`, Thumb), and the `libObj.so` import slot `0x126ce20`. The stock `GetData_All` copies 60 bytes starting at object offset 20, and the scalar accessors include the effective image size, DMM handle, compression, arrangement, bit-depth enum, and stripe width. **The existence of these fields does not mean pixels have been obtained, nor that the image buffer is owned during processing.**

`research/yc_trace.py` builds a temporary RAM probe: only when the exact library identity and the original import slot match does it point that slot at a recording wrapper function kept in anonymous memory. The wrapper calls the original function once, preserves the return value, and copies only the metadata of successful returns; it does no image writes, file I/O, allocation, or waiting. v1 records at most 128 entries and collects only candidates with an effective size of at least 2800×1800; that filter has now been replaced by the independent largest-sample slot of v2 described below.

The ARM wrapper passes 2,080 test cases, covering original function failure, disabled, lock already held, capacity reached/exceeded, small-size skip, result and metadata consistency, and array boundaries. The installer modifies only one checked import slot in the process and does not change system files. On stop it restores the original slot and keeps the anonymous allocation until the process exits, to avoid a call already inside the wrapper accessing freed memory.

`research/yc_metadata_fixture.py` separately extracts the 25 stock scalar accessors and the 60-byte whole-block accessor, and in QEMU uses 256 known byte patterns to complete 431,616 checks, verifying the Python parser's field offsets, lengths, and output boundaries. The actual meaning of the enums and real frame contents are still unverified.

The v1 probe was once loaded successfully, recorded in the private `.lab/yc-trace/1794394519470077000/`. After the user kept the camera powered on, shot, and played back large-size JPEGs, the probe was read and removed: `status=2, armed=0, count=0, dropped=0`, see `.lab/yc-trace/1794396814049091000/`. This only shows that there were no records meeting the v1 size filter condition; it cannot distinguish between the interface not being called, the call failing, or the size condition not matching. The original import slot has been restored; no new feature firmware was written. The v1 source is at commit `63f3951`.

v2 added call/failure counters, removed the small-image filter, keeps the first 127 successful records, and uses an independent slot to store the sample with the largest effective size, to avoid missing the photo after early previews fill up the records. The recorder does not wait for a contended lock, so the counts do not include concurrent calls that failed to get the lock. A JPEG encode entry recorder was also added: it observes the `libObj.so` import slot `0x126b17c`, whose target is `MprIf::EncodeStill` at `libmpr.so` offset `0x85ecbc`; it copies only the 64-byte RegionInfo of the original call and does not dereference the physical pixel addresses in it.

The two v2 modes pass 4,128 ARM checks, including an inaccessible parameter pointer when the original function fails, the original return value, two object layouts, capacity boundaries, and the largest-sample slot. Before installing, both original import slots are checked first, then attached one by one; stop first disables recording and restores the slot only after acquiring the record lock, to avoid losing the probe location when busy. The new version does not take over an old probe of an unknown version.

Both attempts to load v2 stopped before the USB maintenance mode switch, and no in-camera payload was executed. Staged diagnosis confirmed that USB configuration read, interface claim, transfer recovery, and SCSI INQUIRY were all normal, and that it was stuck in `SonyExtCmdCamera.getCameraInfo()`, with an 18-second process timeout; the original switch script has a 25-second timeout. The connection recovered after the user power-cycled the camera.

Subsequently the v2 two-slot preflight found that the JPEG slot had not yet been resolved: the actual value was `libObj base + 0xffc24`, i.e. the stock PLT0 in the file; so the operation was rejected before any probe was attached. The read-only evidence is in `.lab/yc-trace/1794398657007315000/jpeg/live.json`. This does not prove that ordinary shooting necessarily calls this interface.

v3 keeps the v2 record layout and adds support for this explicit lazy-binding state: it checks the full instruction bytes of the original slot, PLT0, and the `dlsym` PLT, calls the checked `dlsym(0, symbol)`, and the result must equal the checked target function. Only after checking again that the slot has not changed to an unknown address is attaching allowed. The probe always calls the resolved target directly; on stop it restores the original slot value from before attaching, including a previously unresolved PLT0. Unknown addresses, replaced symbols, old probe versions, or altered code all remain rejected. If the original slot is overwritten by concurrent dynamic resolution, records may be lost; the anonymous memory is still kept, to avoid freeing a wrapper that is executing.

The added `research/yc_trace_probe_test.c` executes the production checker and the original `dlsym` PLT in QEMU, simulating mappings, system calls, and symbol lookup. Each mode passes 19 cases and 111 checks, covering unresolved/resolved slots, lookup failure, replaced target, slot race, allocation and protection failures, stop while busy, exact restore, and the rejection paths for old versions and altered code. The recording wrapper's 4,128 cases continue to pass.

After the two v3 probes were loaded, the user kept the camera powered on, shot, and played back; they were successfully read and removed, see `.lab/yc-trace/1794399178947159000/`. The metadata recorded 7 successful calls, with a largest effective size of 1616×1080 and also 640×480; the JPEG encode entry call count was 0. Both were `status=2, armed=0`. The original large-size filter would have excluded these records, and the sizes found cannot be treated as the full photo luma plane.

v4 turned to the photo assembly/write interfaces: `libObj` slot `0x126cec0` → `MprIf::MakeWriteStillImage` (`libmpr:0x85ee14`), and slot `0x126cce0` → `MprIf::WriteStill` (`libmpr:0x85ed3a`). Both copy only the 64-byte argument passed in by the caller and preserve the original function and the four register arguments; a null pointer is not dereferenced. The address constant at the end of the assembly function carries `R_ARM_RELATIVE`; the validator computes the expected value from the ELF relocation and the current load base, and still checks the whole function. A wrong relocation value is rejected.

The v4 recorder passes 6,196 ARM cases and 15,926,810 checks; the install/restore fixtures pass 19/20 cases and 111/114 checks respectively. The first load stopped at the relocation validation of the assembly function, and no probe was attached; after the fix the load succeeded. The user shot and played back again, and `.lab/yc-trace/1794399813305066000/` shows one successful call at each of the two sites, from `libObj:0x9c7031` and `0xc74b1d` respectively. Both have been removed and the original slots restored. The arguments contain date, media, and metadata references; the pointers in the records were not dereferenced, and actual photo pixels have not yet been obtained.

The USB extended model query once again returned `Sense 0x9 0x81 0x83`. To avoid getting stuck on this query repeatedly, the tracing tool added an optional `--host-identity-check`: the guest still requires a unique Sony `054c:0c02` and Sony SCSI identity, and the maintenance channel then checks `ILCE-7M3`, the internal build number, and the complete target library, and only after that is the payload allowed to run. Other tools still do the original extended query by default. This path completed this round's load and removal; the 13 offline cases of `research/guest_identity_test.py` confirm that unknown devices and wrong model/version/library are rejected, and that the camera payload is not run before the maintenance identity check fails.

v5 adds `--kind buffers`, which at the same two interfaces copies the `MPR::StillInfo` pointed to by r2, without dereferencing its internal buffer addresses. The stock `write_still_info_dumper::extract_write_still_info` (`libmpr:0x8835d8`) explicitly copies `0xd48` (3400) bytes; the recorder keeps at most two descriptions, each using a 4096-byte stride, still fitting in the existing 16 KiB anonymous allocation. The existing recording behavior of modes 0–2 is kept. Null pointer, failed return, disabled, lock contention, and capacity exhaustion are all tested; the four register arguments and the original return value are unchanged.

Both v5 interface builds pass 8,264 ARM cases and 21,250,858 checks, and the install/restore fixtures are 19/20 cases respectively. Python decoding also verified two complete 3400-byte records, the 4096-byte stride, and rejection of an excess count. The load record is `.lab/yc-trace/1794400227408679000/`; after the user shot a photo it was read and removed in `.lab/yc-trace/1794400526245051000/`, one record at each of the two sites, both `status=2, armed=0`. Inside there are 12 16-byte main image region descriptions; the addresses still cannot be treated as a usable luma plane.

### Bounded samples during the call

`research/still_buffer_snapshot.py` verified the limitation of reading addresses late: it first checks the model, libraries, and `/proc/self/maps`, and reads at most 256 bytes per region. In `.lab/still-buffer-snapshot/1794400717231904000/`, apart from one region that had already been reused by the heap, none of the other addresses were mapped any longer. Even if an address is still readable, that does not prove it still belongs to the photo. This tool should not be used as buffer ownership evidence for later algorithms.

`research/memory_read_probe.py` tests fault-controlled reads using only its own 16-byte array and an invalid address. On the camera's Linux 3.0.27, `process_vm_readv` returns `ENOSYS`; `pread64` on `/proc/self/mem` correctly returns its own array, the invalid address returns `EIO`, and the file descriptor was closed. Recorded in `.lab/memory-read-probe/1794400917578970000/`. The memory snapshot at that time was about 110 MiB total, about 1.2 MiB free, and about 41 MiB cached; no promise about available memory or speed for whole-frame software filtering can be made from this. ARM system call numbers can be checked against the [Linux ARM UAPI definitions](https://github.com/torvalds/linux/blob/v3.10/arch/arm/include/uapi/asm/unistd.h).

v6's `--kind write_samples`, when one original write call returns, copies the complete StillInfo and then, through `/proc/self/mem`, samples at most 256 bytes from each of the 12 main image regions; the descriptor is closed immediately. The copy does not modify the image and does no heap allocation, and subsequent calls do not sample again. Modes 0–3 still have no file I/O; mode 4 has the limited read described above. The original return value is preserved, and address overflow, empty region, short read, open failure, and stop race are all checked.

- ARM wrapper: 10,332 cases, 26,580,732 checks.
- Install/restore: write interface 19 cases, 111 checks.
- Sampling helper: 30 cases, 93,300 checks.
- Loaded in `.lab/yc-trace/1794401362408043000/`; after a photo was shot it was read and removed in `.lab/yc-trace/1794401471339656000/`, `status=2, armed=0, count=1, observed_calls=1, failures=0`.

In the actual sample, the StillInfo `+0x98` region is 1,772,544 bytes long and begins with a JPEG DQT marker, followed by DHT; `+0xa8` and `+0xb8` begin with JPEG SOI, and the latter also has EXIF. `+0x88` is an unknown format beginning with `MWDI`; the other regions include model, version, lens, PrintIM, and tag tables. The existing 256-byte samples are not enough to confirm the JPEG image size. This proves that what this write end gets is compressed data and metadata, on which the luma filter cannot be used directly.

**2026-11-11: the user chose to continue researching a real-time interface, requiring it to take effect in live view too.** Post-capture JPEG re-encoding is not adopted as the delivery route for the three effects. The next step is to trace live-view picture delivery and the stock hardware detail control separately; both the real-time preview and the final image path need to be proven. At the end of that diagnostic round all temporary recorders had been removed, and the r3 of the time was not replaced.

The offline build does not touch the camera by default. The `--live` commands below are for the configured USB handoff environment; keep the camera powered on between install and stop, and do not treat it as a persistent firmware update:

```sh
python3 research/yc_trace.py --usr "$A7M3_USR" --kind both
python3 research/yc_metadata_fixture.py --usr "$A7M3_USR"
python3 research/yc_trace.py --usr "$A7M3_USR" --kind both --live --action install
# Keep the camera powered on, unplug USB, shoot normally, then reconnect.
python3 research/yc_trace.py --usr "$A7M3_USR" --kind both --live --action stop
# Photo assembly/write interfaces (keep powered on between install and removal each round)
python3 research/yc_trace.py --usr "$A7M3_USR" --kind capture --live --action install --host-identity-check
python3 research/yc_trace.py --usr "$A7M3_USR" --kind capture --live --action stop --host-identity-check
# Full StillInfo description (same import slot, cannot be installed together with capture)
python3 research/yc_trace.py --usr "$A7M3_USR" --kind buffers --live --action install --host-identity-check
python3 research/yc_trace.py --usr "$A7M3_USR" --kind buffers --live --action stop --host-identity-check
```

Another candidate is `MprIf::EncodeStill` in `libmpr.so`; there are two call sites in `libObj.so`, one of them adjacent to `ObjConverter`. Whether a normal shutter press goes through this encode entry has not yet been observed, and a photo processing algorithm must not be injected based on the function name alone.

## Real-time direction: the YAP hardware detail module

After the user required that it also take effect in live view, tracing continued in the AV-CAM YAP code. The log names and call relationships separate `job_YC_CalcParam (SYNC)` from `job_YC_SetParam (CAP)`, and include gain, low-pass, mask, coring, and luminance-dependent parameters. **These are static call relationships; so far the complete real-frame scheduling has not been executed, nor has it been proven that these items correspond to the A7 IV's Clarity.** Sony's [A7 IV help](https://helpguide.sony.net/ilc/2110/v1/en/contents/TP1000640837.html) defines Sharpness Range as an adjustment acting on the thickness of outlines, and recommends checking the three effects by magnified playback after shooting; it cannot be concluded from the menu names alone that the stock internal algorithms are the same.

The following are still pinned AV-CAM file offsets and cannot be used as Linux addresses:

| Location | Evidence |
|---|---|
| `0x3f872c` | Complete `CalcLpf`: API indices 3/4/6 take the small table `+0x27,+0x26,+0xb3,+0xb2`; 1/2/5 take the large table and the selection byte; other indices do not write a result |
| `0x401190`–`0x4011ca` | The synchronous calculation calls, in order, the low-pass, mask, coring, luminance-dependent parameter, gain, and ACM calculations; static tracing |
| `0x3fb2e0`–`0x3fb350` | The still photo flow takes the small table `+0x26/+0x27`, assembles two u16 values, and writes the low-pass parameters through `0x70fc20`; the logs identify them as `vaplpf/haplpf` respectively |
| `0x70fc20`, `0x70fa24` | The stock write function packs the two u16 values into register base `+0x15c1c` and sets the object dirty flag |
| Indices 133/134 of `0x1141ec8` | Small table destination offset `0x10557e6`, large table `0x1058606` |
| `0x1141964`, `0x1141c18` | Both groups of the small table are property `0x30032`; the large table is `0x30033` or `0x30139` depending on the registration group, and they cannot yet be mixed |
| `0x367f58`, `0x77a8c4` | The registration table hands the corresponding backup property and destination buffer to a callback; the generic callback copies the passed-in length to the registered destination area; static tracing |

`research/yap_lpf_native.py` executes the complete stock low-pass selector and write function, with all tables, device objects, and registers being bounds-checked QEMU RAM. Synthetic inputs iterate over API, index, and data patterns, and additionally over 65,536 u16 packings; when a private backup is used, two real table inputs are also executed. **These iterations are not an enumeration of hardware-valid values, and the on-camera parameter range must not be widened on this basis.**

This candidate fixture passes 330,752 cases and 49,098,511 checks, see the private `.lab/yap-lpf-probe-01/qemu/`. The 14 offline cases of `research/yap_lpf_probe_test.py` cover rejection of an unknown pre-image, partial write, readback failure, restore success/failure, the restore log, and the pre-write backup.

In `.lab/yap-readonly/1794403755291547000/`, the on-camera readback of all three tables matched the earlier backup: the small table is 2560 bytes, and the two large tables are 5120 bytes each. Reading `/proc` directly through the maintenance file interface returns empty content; this result must not be treated as evidence of the memory layout.

Next, one **two-byte diagnostic, since restored,** was executed: `+0x26,+0x27` of the small table `0x30032` were changed from the original `1,1` to `0,0`, with the other 2558 bytes and the two large tables kept at their original values. Only these two selection states are compared; no claim is made that a five-level Sharpness Range already exists. The complete BK4 was saved before the write, and a direct readback checked against the whole BK4 passed, recorded as `.lab/yap-lpf-probe-01/apply-1794404037621587000/`. The r3 firmware was not replaced, and no save command was sent; other stock save behavior may still persist the backup RAM, so a reboot is not equivalent to a restore.

After the user confirmed that live view, shooting, and playback were normal, an explicit restore was executed: in `.lab/yap-lpf-probe-01/restore-1794404611386037000/`, the direct readback matches the complete BK4, the low-pass values are restored to `1,1`, and the other two YAP tables keep their original values. The full record is in the private `user-validation.json`. This is feedback on operational stability; it does not yet prove a filter effect, and the remaining three menu items have not been opened up.

### Checking capture parameters with final images

The stock `0x7821ea` obtains the data pointer from Tag `0x2010`, then adds `0x1364` to locate the RawDev area. The stock `0x3cbd28` stores the low bytes of the two u16 values at `+0x319,+0x31a` of that area, i.e. `+0x167d,+0x167e` of the decoded Tag2010; `0x3cc000` performs the reverse read. After the call site `0x3fb328` writes the hardware parameters, `0x3fb330` calls the recording function. This is closer to the actual capture process than a settings table readback, but it is still not a hardware register measurement or a filter response measurement.

`yap_lpf_native.py` now includes these three complete stock functions; only the tag provider uses a synthetic fixture. It verifies the tag ID, handle, record position, u16 truncation, error paths, and the whole buffer boundary. Together with the existing selection/packing tests the total is **331,778 cases and 55,638,229 checks**, with private output in `.lab/yap-maker-native/`.

The added `research/yap_photo_metadata.py` parses local JPEGs offline, requiring a match on ILCE-7M3, 4.04, the Sony MakerNote header, a 6352-byte Tag2010, and a known record version. It validates JPEG/TIFF boundaries and rejects duplicate tags, duplicate EXIF, unknown layouts, and out-of-bounds data. The tests cover all 256 byte values and 19 abnormal/identity-mismatch inputs. The byte substitution is based on the [official ExifTool Sony decoder](https://github.com/exiftool/exiftool/blob/1da714924f67763b6a8a7013dd2aa1983a16f87b/lib/Image/ExifTool/Sony.pm), and the full decoded result of actual photos was also checked byte-for-byte by hash against that version.

| Local photo | Size | V/H low-pass values in the capture record |
|---|---|---|
| The two earlier LUT experiment photos | 3936×2624 | `1,1` |
| This round's low-pass experiment photo | 6000×4000 | `0,0` |

This round's photo was extracted read-only from the second card slot and its SHA-256 checked. Across the three photos, in the 64 bytes of RawDev `+0x310...+0x34f`, only these two low-pass bytes differ. **The earlier photos are not a low-pass control group of the same scene and size and cannot be used to judge image quality changes.** The photos and full metadata are kept only in `.lab/` and are not committed to the repository.

```sh
python3 research/yap_photo_metadata_test.py
python3 research/yap_photo_metadata.py --avcam "$A7M3_AVCAM" \
  --out .lab/yap-photo-metadata.json /absolute/path/to/test.JPG
```

### The current configuration points to the legacy real-time calculation branch

Additional tracing found that `0x3d84f0...0x3d851a` selects between two routes by bit 0 of configuration byte `+0x38`: when set it calls `0x400d4c`, otherwise it calls `0x3fd7e4`. The configuration GOT slot `+0x626c` points to file offset `0xd7ecf8`; index 101 of the backup destination registration table binds it to property `0x30017`. In the complete backup after this round's restore, that property is 256 bytes long and `+0x38` is **0**.

Therefore, under the current backup configuration, the SYNC branch of the new `CalcLpf` cannot be treated as a live-view path that is already in effect. The legacy real-time call and the running state still need to be checked. Another static candidate, `0x3f9a84`, reads LPF `+0x37,+0x3b` from the large table; `0x403520...0x40354a` uses `+0x34,+0x38`. The lifetime of these candidates has not been verified, and the large table was not modified nor the configuration switch forced on.

```sh
# Offline stock parameter fixture
python3 research/yap_lpf_native.py --avcam "$A7M3_AVCAM"
python3 research/yap_lpf_probe_test.py
# Status and restore once the private restore package has been prepared; already restored this round
python3 research/yap_lpf_probe.py status --bundle .lab/yap-lpf-probe-01 --live
python3 research/yap_lpf_probe.py restore --bundle .lab/yap-lpf-probe-01 --live
```

## Remaining work before hookup

1. The sharpness request must be called from a verified lifecycle, and the active value confirmed independently; until that is done, a successful save must not be reported. Do not block the UI thread waiting for a model message that may need to be dispatched by the same thread. Turning FL off, switching to an original style, and restore on reboot each need their own state handling, keeping the original style slot data.
2. For range and clarity, confirm the format, bit depth, stride, ownership, cache synchronization, and validity period of the image before JPEG encoding. First confirm read-only the live-view frame and the final still photo path, proving the source of each separately; a guessed address or the preview picture cannot stand in for the final photo.
3. After hookup, verify pixel changes, restore after turning off, actual time/memory cost, RAW+JPEG, single/continuous shooting, and recovery after power loss, and then build a new module and updater with the latest accepted version as the baseline.
