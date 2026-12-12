# Grain-first research (2026-11-14)

The camera's persistent firmware is still the accepted r14. The synthetic-buffer grain benchmark, kernel module loading and the callback self-test are complete; ordinary shooting has really hit the chunked encode wrapper, the complete input record confirms that the current mode does not expose a CPU source pixel address, and its upstream VFX handoff is being traced. No grain firmware has been flashed and no real photo pixels have been modified. Halation is to be researched later.

## Latest scope: process captured photos only

The user then explicitly chose "render after capture, not real-time". The grain route changes to post-capture processing and is no longer required to take effect in ordinary live view. The preferred goal is to process the YUV of the completed capture before JPEG encoding, preserving chroma and avoiding the extra loss of decoding and re-encoding; until the interface is confirmed, no promise is made that it can already take effect in in-camera output.

Added a7_film_capture_grain_dispatch: preview requests are skipped outright, without even acquiring the frame; only the capture path reads grain from the current FL/FL2/FL3 settings snapshot, and halation is forced off. Processing is skipped when grain is 0 or Creative Look is off. It uses the exclusive frame interface's order of CPU sync, processing, device sync and release; the workspace radius is fixed at 1, and at a width of 6000 pixels a 42,000-byte workspace is required, not including the image buffer.

The original image is still supplied by the caller. This entry point does not accept compressed JPEG, is not responsible for reading or writing RAW/JPEG files, and has not been installed into the Sony capture scheduler. A valid source buffer does not mean the JPEG can be published: if sync fails after modification the frame must be quarantined, and partially processed content must not continue on to encoding.

The extended tests on Mac ASan/UBSan and ARM QEMU both pass 7,311 cases and 89,639,624 checks, including capture grain for each of the three looks, zero access on consecutive preview requests, the parameter snapshot at submission, halation exclusion, and skipping when off/at zero strength. Evidence .lab/film-frame/proof.json. The earlier two real-time preview targets are superseded by this section; grain is no longer conditional on meeting the live view frame budget.

## This round's implementation and verification

Added a grain-only path to a7-film-frame.c that writes only luma Y, preserving Cb/Cr and end-of-row padding. When the width is greater than the reference width 576, two reference noise scanlines are cached and reused by adjacent output rows; the original algorithm's integer rounding, scale, seed, strength 0–9 and two luma ranges are kept.

The cache uses 2,308 bytes of the existing workspace, with no new heap allocation; the public interface still requires the original workspace size, and no claim is made that the interface's memory requirement has been reduced. With grain off the result is byte-for-byte identical.

Host ASan/UBSan against the original algorithm passes 1,680 groups: four YUV layouts, two ranges, strengths 0–9, three seeds, and widths 2/24/576/578/960/6000/16384. Complete pixels, chroma, end-of-row padding and workspace bounds are checked. The original frame kernel and dispatch pass 7,307 cases and 89,638,820 checks on both the host and ARM QEMU.

Evidence: .lab/grain-fast/proof.json, .lab/film-frame/proof.json.

## Camera CPU measurements

The original and optimized versions were run in the same connection, with a self-built UYVY synthetic buffer as input. Each cell is a single call and does not represent a sustained frame rate or the total time of display/encoding.

| Size/strength | Original | Optimized | Ratio |
|---|---:|---:|---:|
| 320×180/3 | 17.788 ms | 11.431 ms | 1.56× |
| 320×180/6 | 17.364 ms | 10.660 ms | 1.63× |
| 320×180/9 | 20.362 ms | 10.426 ms | 1.95× |
| 640×360/3 | 164.748 ms | 53.707 ms | 3.07× |
| 640×360/6 | 166.237 ms | 54.326 ms | 3.06× |
| 640×360/9 | 165.317 ms | 54.228 ms | 3.05× |
| 960×540/3 | 298.185 ms | 94.648 ms | 3.15× |
| 960×540/6 | not run | 95.766 ms | — |
| 960×540/9 | not run | 96.927 ms | — |

The original version stopped after the 10th combination on reaching the preset time limit; it was not retried and the limit was not relaxed. The optimized version completed all 12 combinations, including the off state for each size. For the combinations both completed, the input/output FNV checksums agree, and each matches the host; this is a checksum comparison, not a byte-for-byte readback of all pixels from the camera. Both temporary modules and reports have been cleaned up.

Evidence .lab/grain-comparison/1794665958296087000/proof.json contains the raw reports and source identity; camera_run=true, full_comparison=false, temporary_files_removed=true, firmware_written=false. It cannot be claimed that both versions completed all combinations.

24 MP was only compared on the host; no full-size synthetic buffer was allocated on the camera. About 95 ms at 960×540 already exceeds the whole-frame budget of about 33 ms at 30 fps, so inserting it as a direct block into the display path is unsuitable; the user's latest choice is post-capture processing, so this frame-rate limit is no longer a delivery precondition. The actual time for a single full-size frame is still to be measured.

## Interface research conclusions

The existing real UYVY samples come from the decode/display metadata path; there is not yet proof of exclusive write access for ordinary continuous live view. There is static and QEMU control-flow evidence for the JPEG encode stage, but deriving a source handle does not mean the CPU obtains a writable frame. The stock coarse-grain black-and-white belongs to the picture effect branch, and it has not been proven that it can be overlaid independently on the color FL. See [FL3 frame interface investigation](fl3-film-controls.md).

The next step is only to locate the frame handoff between capture completion and JPEG encoding, confirming the format, effective size and stride, write ownership, cache sync and release timing. After that, evaluate single-frame processing time, burst queuing and cancellation; there is no need to keep tracing the ordinary live view entry. The grain menu has not yet been wired into the resident module; although the three looks in schema 4 already reserve a grain field, the existence of the field does not mean it takes effect in the picture.

## Pre-JPEG handoff tracing (new this round)

This round, USB was only used to check the connection; UTM confirmed the camera is present. No new capture probe was loaded, and no real-camera pixels were modified or firmware written.

`research/capture_grain_route.py` verified 19 call sites, 26 instructions and 8 stock log identities against the fixed 4.04 AV-CAM. All of the following are **AV-CAM file offsets** and cannot be used as function addresses in the Linux `a7fl.so`:

| Location | Confirmed role |
|---|---|
| `0x34f5ec` | Stock SoftFocus capture stage; reads the source, destination and workspace handles |
| `context+0x62f6 / +0x62f8 / +0x6316` | The source, destination and workspace handles passed in, respectively |
| `0x54ccd4` | Packs the SA processing parameters; source, destination and workspace addresses must be 128-byte aligned, width and row offset 16-aligned, height 8-aligned |
| `0x54a928 → 0x3a5520` | Queries the resource, checks for a single range, and obtains the address used for later parameters; does not constitute an exclusive write grant on Linux |
| `0x646ddc → 0x1dc34` | One address-translation branch ultimately calls platform table `+0x304`; that platform callback and cache sync have not yet been bound |
| `0x7d4d6a → 0x54a7a4` | SA function number `0x18`, send first and then wait for completion; the send path uses endpoint `0x101`, command `0x41` |
| `0x326ef4`, parameter 8 | Swaps the source/destination handles and the corresponding resource types |
| `0x34018c` | The JPEG stage generates a StdYc description from the swapped source slot, then submits for encoding |

Extended `research/jpeg_stage_fixture.py`: in QEMU, run the **stock SoftFocus stage, the stock handle-swap function, then the stock JPEG stage**. The processing service, allocation and encode transport are still replaced by the fixture, and no real image is processed. 11 cases were added, for a total of **48 cases and 1,878 checks** passing:

- After the completion status is 1, the destination handle and type become the input of the JPEG description.
- When the resource is missing, configuration fails, processing fails, or the completion status is abnormal, source/destination are not swapped.
- After the stock cleanup function reports an error, it still swaps and continues. This is observed stock behavior; **it must not be used as grounds to also treat a pixel sync failure of the custom grain as success**.

The evidence is `.lab/capture-grain-route/proof.json` and `.lab/jpeg-capture-handoff/proof.json` respectively. In them, pixel format, write ownership, cache sync, real encoding and flash status are still explicitly unverified/not executed.

What is missing is not a one-line menu switch: the custom grain needs to be hooked into the actual SA/AV-CAM processing stage, or a Linux channel must be proven that can pause that stage, finish the pixel write, and then hand back to encoding. The currently verified `a7fl.so` single-module install flow does not have this binding. The existing metadata probe is on the decode path and cannot be passed off as this capture entry; so this round did not build or flash an update package claiming grain is usable.

## Reproduction

Run research/grain_fast_test.py to check the new and old algorithms, research/film_frame_test.py to check the kernel and dispatch; research/grain_camera_benchmark.py by default only builds the host reference.

With the configured experimental camera connected to UTM, adding --live to research/grain_camera_benchmark.py is what runs the on-camera synthetic memory benchmark. It does not install a display callback or update firmware. Python, libusb and UTM use the local experimental environment; see the [operations manual](updater.md).

The pre-JPEG handoff evidence can be reproduced offline (`A7M3_AVCAM` points to the locally extracted 4.04 `av-cam.bin`):

```sh
PYTHONPATH=.lab/research-deps:research python3 research/capture_grain_route.py --avcam "$A7M3_AVCAM"
python3 research/jpeg_stage_fixture.py --avcam "$A7M3_AVCAM" --out .lab/jpeg-capture-handoff
```

## Real-camera cache function table and DMM exclusive mechanism (follow-up investigation)

This round further confirmed the real load environment. AV-CAM uses LIRO's kernel-side interface; these are not functions that can be called directly from the `a7fl.so` user process. The camera is still r14; the operations below only ran a temporary read module and cleaned up, without modifying capture frames, loading a new kernel module or updating firmware.

`research/cache_symbols_probe.py` read `/proc/kallsyms` on the real camera twice. The second time it also made 9 bounded reads through read-only `/dev/mem`:

- The code fragment of the kernel's `phys_mem_access_prot` matches the local fixed-hash `vmlinux.bin`.
- The code fragment of the AV-CAM address-translation wrapper function matches the local `av-cam.bin`.
- The AV-CAM root address is `0x635c6000`, and the actual import table is at `0x635c60b4`.
- Import table `+0x2fc` and `+0x300` match LIRO's `cache_flush_range` and `cache_inv_range` in the current kernel symbols, respectively; `+0x304`, `+0x308` and `+0x30c` match `arch_phys_to_noncache`, `arch_phys_to_cache` and `arch_va_to_phys`, respectively.

The code and relocation table of the stock `liro.ko` show that the two cache functions take a **physical address and length**: they first convert to a cache address, then call the CPU cache interface; then, where the corresponding outer-cache callback exists, they perform a clean or invalidate on the physical start and end addresses. The `flush` in the function name must not be understood as an `msync` on an arbitrary user address. This round only confirmed the real-camera function table correspondence; **no cache function was called, and it was not proven that any photo has been synced successfully**.

Read-only evidence: `.lab/cache-symbols/1794667780803609000/`, `route_status=0`, both code fragments match, and temporary file cleanup is complete. The previous symbols-only read is in `.lab/cache-symbols/1794667399847343000/`. The actual LIRO load address may change; the symbol addresses from this run cannot be hard-coded directly into a release.

The stock `dmm.ko` was also examined: `SetUnitAccInfo` is access log recording, not a lock. Only mode 4 of `dmm_unit_ctrl_Open` has an exclusive state transition. Added `research/dmm_exclusive_fixture.py`, which executes the stock Open, Close and handle-resolution code in QEMU, replacing only the module load relocations and the memory holding the resource records. **24 checks pass**, evidence `.lab/dmm-exclusive/proof.json`:

- With no existing open references and no rendezvous references, mode 4 enters state 3.
- During exclusivity, modes 0, 1 and 4 are all rejected; after close, the openable state is restored.
- Exclusivity is refused while ordinary shared references have not all been closed; after the last reference is closed, exclusivity can be obtained.
- A wrong handle generation, an invalidated resource, an unknown mode and a count overflow do not obtain exclusivity.

What this proves is the DMM resource state machine; it does not prove that all consumers of the capture DMA honor this lock. The existing production `a7_dmm_open` still uses the original shared read mode and has not been changed to mode 4 on its own initiative.

The next actual integration task is now clear: establish a kernel-side callback at AV-CAM's pre-JPEG stage, obtain that capture's resource, format and stride, call grain and the cache interfaces above within the corresponding resource lifetime, and then hand back to the stock encode flow. The existing `a7fl.so` can only provide the menu and settings; merely adding these kernel addresses to it cannot complete the call. The kernel callback has not yet been implemented or verified on the real camera, so this round there is still no flashable post-capture grain candidate.

The Sony-provided kernel source package `sony-linux-kernel.tar.gz` is already on this machine; it can be used later to check the module ABI. The official source is the [ILCE-7RM3/ILCE-7M3 source release page](https://oss.sony.net/Products/Linux/DI/ILCE-7RM3.html). It does not contain the complete proprietary AV-CAM implementation, nor can it replace an ABI check against the currently running version.

Reproduce the DMM state machine:

```sh
python3 research/dmm_exclusive_fixture.py --module "$A7M3_USR/kmod/dmm.ko"
```

The cache table tool only builds by default. Only `--live` connects to the camera; passing both `--avcam` and `--kernel` enables the read-only check of the fixed code fragments and import table described above, and when they are not provided only the symbol names are read.

## Kernel module and pre-JPEG callback (2026-11-14)

A module build environment has been prepared from the local Sony GPL source. The current modern-GCC build adds GNU89 compatibility flags and a compiler-attribute compatibility header; these only solve build problems. Whether it can be loaded is confirmed separately with the stock module and real-camera checks:

- The `vermagic` of both the stock `liro.ko` and the custom module is `3.0.27_nl-rt106+ SMP preempt mod_unload ARMv7 `.
- `struct module` is 316 bytes in both, and the init/exit entry relocations are at `0xbc`/`0x134`.
- The read-only module of `research/kernel_probe.py` returned 0 for load, read and normal unload on the real camera. Evidence: `.lab/kernel-probe-runs/1794668802876910000/`.

`research/kernel_probe/capture_probe.c` and `capture_bridge.S` were then implemented. The insertion point is the marker call `0x6390619c` in the stock JPEG stage (AV-CAM file offset `0x34019c`); at this point the stock code has already obtained the context and has not yet constructed and submitted the JPEG encode request.

The first 8 bytes of that stage's entry cannot be overwritten directly: the stock entry is a 4-byte push, a 2-byte stack adjustment, followed by a 4-byte call, and an 8-byte overwrite would truncate the call. The current temporary probe only replaces the aligned, complete 4-byte marker call, using a dedicated `UDF.W` to jump to Thumb bridge code via Linux's existing exception callback. The bridge preserves the call arguments, stack and status flags, records, then executes the stock marker function and returns to the next stock instruction.

Linux uses ARM mode and Thumb kernel module relocations are not enabled. ARM/Thumb interworking in the bridge uses register-indirect calls and absolute-address relocations, and the builder rejects Thumb branch relocations that this kernel does not support.

`research/jpeg_stage_fixture.py --kernel-callback` runs the stock stage code in QEMU, triggers an actual CPU undefined-instruction exception and goes through the same bridge: 29 JPEG callbacks, 48 scenarios and 2,056 checks pass. The fixture replaces the exception dispatcher and the underlying image service; it is not a complete Sony kernel, sensor or JPEG encoder. The regression of the original stage without the callback inserted still passes 48 scenarios and 1,878 checks.

On the real camera, the private-instruction self-test of the same candidate module was run first, confirming that the stock exception dispatcher correctly enters the callback and returns, and then it was unloaded normally; only after that was the capture entry probe armed. The evidence bundle `.lab/capture-kernel/1794669527502351000/` stores the loader hashes, source identity and raw results of all three operations. When `arm` succeeds it reports waiting for a capture, which **does not mean the capture callback has been hit**.

The temporary probe only copies 160 bytes of metadata from the context; it does not acquire the DMM write lock, does not touch image pixels, does not call image cache sync, and does not modify persistent firmware. After the first hit it only counts and does not sample again. `collect` first restores the stock call and syncs the instruction cache, then reads the record. Once armed, the module and exception callback stay pinned until the camera restarts, to avoid a delayed return jumping into freed code; so it is not force-unloaded, nor will it be released as firmware.

Order of operations:

```sh
python3 research/jpeg_stage_fixture.py --avcam "$A7M3_AVCAM" \
  --out .lab/jpeg-kernel-callback --kernel-callback
python3 research/capture_kernel_probe.py build --avcam "$A7M3_AVCAM" \
  --kernel "$A7M3_KERNEL" --liro "$A7M3_USR/kmod/liro.ko" \
  --kernel-source .lab/kernel-source/linux
# The directory for the following commands must be the same BUNDLE output by build.
python3 research/capture_kernel_probe.py selftest --bundle "$A7M3_PROBE_BUNDLE"
python3 research/capture_kernel_probe.py arm --bundle "$A7M3_PROBE_BUNDLE"
# Keep the camera on, unplug USB and shoot a JPEG, then reconnect and assign it to UTM.
python3 research/capture_kernel_probe.py collect --bundle "$A7M3_PROBE_BUNDLE"
```

If the Mac can see the camera but the UTM check fails, first list the guest's actual USB nodes. This time the same device was enumerated twice, at `1-1` and `1-2`; this is not "not connected", and the unique-device check must not be bypassed. After the duplicate redirection from the UTM CLI was removed, the unique-device check recovered. Do not restart the camera first because of this situation; a restart loses the temporary record.

### First actual capture result: this stage was not hit

After the user completed one JPEG (L) capture and playback, the final readback `.lab/capture-kernel/1794669527502351000/collect-1794670566085464000.bin`: entry hits are **0**, and the restore-stock-call flag is **1**. So that ordinary capture did not pass through this insertion point, and static control flow or the private callback self-test cannot be treated as a real encode hookup. No pixels were processed and no firmware was flashed in that round.

Two tool problems were fixed during readback:

- After the UTM maintenance mode switch, the old USB node was once retained; only the most recently re-enumerated device is kept, and the old guest node is removed after checking against the observed path, VID/PID and device number. Disconnecting only the new node from the UTM CLI instead leaves the old connection and returns a pipe error; a "unique device" in itself cannot be taken to mean communication is working.
- ARM `O_DIRECTORY` is octal `040000` (`0x4000`). The initial reader mistakenly used `0x10000`, which is ARM `O_DIRECT`, and opening an existing sysfs directory returned `-EINVAL`. This does not mean the module is absent. A read-only status check saw an uptime of `5016.64` seconds and the entry still being the dedicated `UDF.W`, ruling out the earlier misjudgment of "module lost". After that only the user-space reader was fixed, the original kernel module and record were kept, and reading and disarming succeeded. The loader hashes before and after the fix are both recorded in `collector_repair`.

### Four-route encode candidate probe

A different module name `a7capmulti` and a different dedicated instruction value are used, to avoid conflict with the previous probe that has been disarmed but is still resident. All four insertion points are verified complete, aligned stock Thumb `BL` instructions:

| AV-CAM file offset | Stock target offset | Static basis |
|---|---|---|
| `0x33588c` | `0x354894` | The encode branch already selected by `CaptureEncode_Selector` |
| `0x11adf0` | `0x1180b8` | `ExecJpegEncode` submission wrapper |
| `0x4e70e0` | `0x7c248c` | `ScalarInfraSequenceJpegStage` encode parameter construction |
| `0x45ce58` | `0x7bde2e` | `ddl_saJpegCalcStart` request send |

Each route only saves the registers of the first call and at most 160 bytes of bounded data, and afterwards only counts. The actual capture hit results are in the table below; a hit in itself does not prove exclusive pixel write permission.

`research/capture_multi_test.py` verifies the instruction boundaries of the four stock calls, and in QEMU triggers a real CPU exception, executing the new bridge and a simulated stock target. 128 calls and 1,540 checks pass; the test covers arguments, stack alignment, return and call counts, and does not execute the stock encoder. Evidence `.lab/capture-multi-test/`.

Four-route module evidence bundle: `.lab/capture-kernel/1794671218021936000/`. The real-camera private callback self-test and normal unload both returned 0, and the subsequent actual capture readback confirmed hits. The build command adds `--route multi` after the `build` above; after that the same bundle is still used to run `selftest → arm → capture → collect`.

### Ordinary JPEG capture: real hits on all four routes

After the user shot a JPEG (L) with the camera kept on and played it back, readback of
`.lab/capture-kernel/1794671218021936000/collect-1794671473435842000.bin` shows 771 callbacks in total, with all four stock calls restored.

| Entry | Count | First record |
|---|---:|---|
| CaptureEncode selector | 1 | Branch `0x12`; the context contains 6000 × 4000 geometry fields |
| ExecJpegEncode wrapper | 125 | Arguments contain a `0x30000000` format field and geometry fields 64 and 4000; the first source buffer description provides no direct address |
| ScalarJpeg stage | 256 | The first record contains 640 × 424 and cannot be taken as the full-size photo |
| SAJPEG request submission | 389 | A 24-byte low-level request containing a completion callback; not a complete pixel description |

The counts cover the period of unplugging, shooting, playback and reconnecting; not all hits can be identified as full-size photo encoding. The first sample on each route may come from a preview or an auxiliary image.

After that, a bounded 1,728-byte metadata read was made only of the recorded stable object addresses, evidence
`.lab/capture-metadata/1794671739562836000/`. The stack arguments of the previous call, which were already invalid, were not read, nor were image pixels.
The actual target of entry `0x12` of the stock dispatch table is `0x63d345a7`, which goes on to select a sub-flow based on context `+0x23`.
The geometry stored in the encode object is 6000 × 4000, and the stock `ExecJpegEncode` code constructs the submission parameters from the strip description; the complete parameters must be obtained within the call, and the source image cannot be guessed from the object state after the capture ends.

### Complete input metadata recorder

`--route detail` uses a separate module `a7capdetail` and a separate dedicated instruction `0xa76`, keeping the bridging method of the four stock calls.
Only at the ExecJpeg wrapper entry does it save the first and the most recent input: 240 bytes of encode parameters, the input object, the associated node, and the geometry description. Bounded metadata is read via `probe_kernel_read`, with the status of each segment recorded separately; the image physical addresses in it are not dereferenced.

- `research/capture_detail_test.py`: host ASan/UBSan, 384 normal/failure scenarios, 4,160 checks, covering output bounds and invalid pointer chains.
- `research/capture_multi_test.py --detail --avcam ...`: 128 real CPU exception/bridge calls, 1,540 checks; the stock encoder is still a simulated target.
- `collect` restores the stock instructions; once armed, the temporary module is kept until restart and is not force-unloaded.

These checks only verify the recording mechanism. Grain integration still needs proof of the actual source pixel format, ownership and cache sync; the persistent firmware is still the accepted r14.

The complete-metadata candidate bundle `.lab/capture-kernel/1794672124336963000/` completed the real-camera private exception self-test (load and normal unload both 0), and was then armed successfully. The user then completed a capture; the readback result is in the next section; no pixels or persistent firmware were modified.


### Complete input measurement: the current encode wrapper has no source pixel address (2026-11-15)

Readback of `.lab/capture-kernel/1794672124336963000/collect-1794672285668343000.bin` succeeded.
462 callbacks in total; 125 for the JPEG wrapper, first sequence number 1 and last sequence number 125, all five metadata segment reads succeeded, and the snapshot is complete. The four stock calls have been restored.

`research/capture_detail_decode.py` checks the stock calls and key instructions at the same time, and generates `decoded.json` inside the bundle:

| Field | First block | Last block |
|---|---:|---:|
| Number of input ranges | 0 | 0 |
| Input mode | 3 | 3 |
| Geometry fields | 64 × 4000 | 32 × 4000 |
| Output photo size fields | 6000 × 4000 | 6000 × 4000 |
| Output range | `0x1d000000` / 12 MiB | same as left |

The stock source range checker `0x45e504` returns immediately on mode 3 without checking ordinary memory ranges. This is consistent with the zero source ranges seen in the field, and shows that the existing wrapper does not provide a pixel span the CPU can process in place. The output range belongs to the encode destination and cannot be treated as uncompressed YUV to add grain to. No pixels were read or written on the strength of that address.

The stock log identifies the caller as `ModuleOnePassCcnrEncode.cpp`. Upstream, `ExecVfxStart` first constructs the VFX configuration, then goes through the converter `0x134bb0`, and finally calls the driver `0x484bb8`. The next read-only recording selects these real handoff locations, keeping the configuration before and after conversion separately, while also recording the encode object source description of the same capture.

The new `--route vfx` uses a separate `a7capvfx` module and dedicated instruction `0xa77`:

| Insertion point (file offset) | Stock call target | Purpose |
|---|---|---|
| `0x11b098` | `0x11a680` | Associates this Capture object, the VFX wrapper and the configuration address |
| `0x134ccc` | `0x134bb0` | The 444-byte configuration before conversion |
| `0x134c3c` | `0x484bb8` | The 432-byte configuration before driver submission |
| `0x11b344` | `0x11ac9c` | The 400-byte source description of the same capture's encode object |

VFX samples are matched by the observed capture object and the wrapper/configuration pointers that object provides, to avoid mixing in VFX requests from ordinary preview. Only metadata is read; image addresses in the configuration are not dereferenced, and no image cache operations are called. QEMU verifies the four stock instructions and the exception bridge; 128 calls and 1,540 checks pass (the stock targets are simulated by the fixture).

Build bundle: `.lab/capture-kernel/1794672689931804000/`. It is still not a flashable grain firmware.

The VFX candidate has completed the same-bundle self-test on the real camera (load and normal unload both 0), and `arm` then succeeded:
`selftest-1794672742219831000.bin`, `arm-1794672787623281000.bin`.
Currently only the temporary metadata recording is armed, waiting for readback after the user shoots; the private exception self-test has not been treated as a VFX capture hit. The earlier offline tests of the three bridges (four-route, complete parameters and VFX) have all passed.


### VFX real shot and source object lifetime (2026-11-15)

Readback of the VFX bundle `collect-1794672994668788000.bin` succeeded: the four sites were hit 503 times cumulatively, 126, 126, 125 and 126 respectively. The three snapshots (pre-conversion configuration, driver configuration and encode object) all completed, the read statuses are all 0, and the four stock calls have been restored.

The first VFX configuration enables slots 0 and 3, the type field is `0x10000`, the format values are 4 and 5 respectively, and the address fields in both descriptions are 0; the geometry fields are 40 × 4000. The converted driver description still has no ordinary memory address. A channel number or a width in a description cannot be treated as a pixel pointer.

The `+0xbc` description of the same capture's encode object `0x641b6f10` records one range: physical address `0x1a000000`, capacity `0x03000000`; the geometry fields contain 6000 × 4000 and 6080 × 4000. It is a new source image candidate, but the pixel format, the processing stage it belongs to and write permission have not yet been verified.

A post-capture read-only sampling was then attempted; the guard refused before reading any source image bytes:

- `.lab/capture-source/1794673169909556000/`: the initial version also compared the 24 bits above the range count byte as identity. The stock converter only reads a single-byte range count, so this inappropriate check was corrected.
- `.lab/capture-source/1794673229810481000/`: the corrected version still failed; the current source description is `0, 0, 0x14300000`, and the geometry fields are also zero. The actual observed values were kept this time, without widening the range or relaxing the address/capacity/geometry requirements.
- `.lab/kernel-probe-runs/1794673451126936000/`: reading the same object through a temporary read-only kernel module gave the same already-changed description, ruling out a misjudgment based only on the user-space view of physical memory. Module load, report read and normal unload all succeeded; sampling status `-2`, 0 rows, and no source pixels were read.

So this source description cannot be relied on after the user reconnects USB. The next version places a one-time bounded sample inside the encode call, while this capture's source description is still valid, copying into the module's own buffer; what is read after the user reconnects is the copy.

### In-call read-only pixel sampler

New candidate `.lab/capture-kernel/1794673632496933000/`, route `--route frame`, module name `a7capframe`, dedicated instruction `0xa78`. Only the one complete stock call at `0x11b344` is armed; the other bridges are used only for offline regression. The object to be processed must be the encode object observed for this capture, and must strictly match the range count, address, capacity and geometry fields.

The first hit reads 64 diagnostic byte rows, reading 12,160 bytes per row and keeping the first 4 bytes of every 32 bytes, saving a 97,280-byte copy. The row numbers are `0, 1, 128, 129, …, 3968, 3969`. This sampling layout is a **hypothesis** used to distinguish pixel layouts, not an already confirmed YUV stride; it was not passed to the grain algorithm.

- The stock `arch_phys_to_va` is used to convert the fixed observed DRAM range, which is read with `probe_kernel_read`; no new cache alias is created, and no image cache invalidation or write-back is performed.
- The read work is limited to a fixed 64 reads, about 760 KiB of source reads and a one-second deadline; the source description is checked before and after reading.
- Only its own copy is written; no write lease is acquired, the source image is not changed, and no persistent firmware is installed.
- The copy is read back through a read-only binary sysfs attribute. `collect` first restores the stock call, then `research/capture_source_fetch.py --bundle ...` reads the successful and complete copy; a module that has been armed is kept until restart and is not force-unloaded.
- The QEMU exception/bridge regression passes 128 calls and 1,540 checks; real encoding and actual sampling still need verification by a user capture.

The same-bundle self-test on the real camera returned 0 for load and normal unload (`selftest-1794673688877457000.bin`), and arming then succeeded (`arm-1794673740580051000.bin`). Currently waiting for the user to shoot. The camera's persistent firmware is still r14; grain is still not hooked up and not flashed.

### In-call pixel readback and an earlier handoff point (2026-11-15)

The wait above has ended. Readback of `collect-1794673883920159000.bin` succeeded, with 125 hits; the one-time sampling status is 0, the 64 rows are complete, and the stock call has been restored. The 97,280-byte copy was retrieved from the read-only sysfs attribute through a temporary user-space file copier; the copier and the intermediate file have been cleaned up. `Factory.contents` cannot read this binary sysfs attribute directly; the failure of the first direct read did not lose the copy. The module has been disarmed and is kept until the camera restarts.

`research/capture_source_preview.py` generates eight layout hypotheses for the same copy. The UYVY decode shows a blue-lidded box, an ornament on the right and a desktop in natural colors; the other byte layouts and the 16-bit Bayer hypothesis do not fit. This supports the source being 8-bit UYVY, but the color matrix, quantization range and write permission have not yet been proven. The preview is an interpolated image from sparse samples, with no grain applied.

The stock YC metadata is at object `+0x7c`, with the unit handle at `+0x84`; it records size 6000 × 4000, canvas 6080 × 4000, and an effective area origin of x=80. `ExecTanzRcDistCalc` uses the object `+0xbc` range together with the above canvas, effective area and destination offset, supporting the judgment of 12,160 bytes per row. The 80 pixels on the left are outside the effective area and should not receive grain. The handle changes with each capture; the previous shot's handle cannot be hard-coded.

The current `0x11b344` sampling point is already inside the chunked pipeline, so the whole frame cannot be rewritten in place on that basis: earlier strips may already have been consumed. It was further confirmed that the parent flow `0x11c458`, after resetting the stage state, calls `0x6b6032` (set strip count) at `0x11c4e8`, and only afterwards calls `StartTanzaku` (`0x11b4ac`) at `0x11c524`.

The new `--route early` only records the object, stage state and DMM unit record at `0x11c4e8`; it does not read pixels, request a lock or operate the cache. After the bytes of the stock DMM Open function match the fixed module, the record root address is obtained from the verified relocation constant. Using this capture's handle index and generation for checking, it records shared references, rendezvous, state, range, and stability before and after the read. Even if the record is stable or the references are zero, that alone cannot be used to claim exclusive DMA write permission has been obtained.

The camera's persistent module is still the accepted r14. Grain's real frame write, cache sync, complete output photo and performance have not yet been verified, and no grain firmware is released.

The early-entry candidate `.lab/capture-kernel/1794674659591171000/` has passed QEMU's 128 bridge calls/1,540 checks, as well as 12 sampler boundary cases under ASan/UBSan. The same-bundle self-test on the real camera, `selftest-1794674711979710000.bin`, succeeded for both load and normal unload; the fixed DMM code matches, and the record root address is `0x5f169e18`. `arm-1794674792808828000.bin` then armed successfully; the camera has not yet triggered this entry, and the user has been asked to shoot another JPEG (L). Here 0 hits and empty fields mean waiting for a real shot, and cannot be interpreted as an idle resource or as write permission having been obtained.

### Pre-encode state readback and lease test candidate (2026-11-15)

The early record has been retrieved: `collect-1794708270654360000.bin`. The entry was hit once, the snapshot status is complete, the status code is 0, and the stock call was restored successfully. This capture's unit handle is `0x7620`, the unit record `0x5f197328`, generation 29; shared references 0, rendezvous 0, unit state 1 (available), range count 1, and the physical range is still `0x1a000000` / `0x03000000`. The record stayed consistent before and after, and the six groups of chunked-stage fields are zero. This supports this point being earlier than consumption by the current chunked pipeline, but it is not in itself a write lease.

Before the readback, UTM was found to have stopped. After restarting it, ILCE-7M3 was connected through the existing CLI, the in-memory Python/USB dependencies were restored with the existing offline APK, and the readback then succeeded; the user was not asked to reshoot and the camera was not restarted.

The new `--route lease` is a one-time temporary exclusive lease test; it still does not read or write pixels, and does not clean or write back the image cache. After pinning the Open, Close and handle-resolver bytes and verifying Close's stock relocations, it tries to take the stock DMM spinlock (without waiting); within the same short critical section it executes `Open(handle,4)` and, on success, the corresponding Close, and compares that the record before and after release is exactly identical. A busy lock, atomic/interrupt context, an active stage, or a description mismatch are all skipped. Without a successful Open call, Close must not be called; references already held by others are not closed. The critical section contains only metadata and stock bookkeeping operations; it does not allocate, sleep or process pixels.

The stock `s_lock` is 8 bytes (including `CONFIG_GENERIC_LOCKBREAK`) and cannot be assumed to be 4 bytes. During the trylock, this CPU's interrupts are saved/disabled and restored on exit; a busy lock is not forcibly taken. In addition the stock read-only `arch_phys_to_cachetype2` is called to determine whether this source image region is cached; pixel cache sync is not yet performed.

The final lease test bundle is `.lab/capture-kernel/1794708647031104000/`, temporary module `a7caplease`, dedicated instruction `0xa7a`. The offline bridge passes 128 calls/1,540 checks; the new `research/capture_lease_test.py` executes the stock Open/Close on a private record in QEMU and passes 32 checks; the lock and cache type are simulated in the fixture, which does not represent a successful lease on the real camera. Copies and hashes of the test evidence are bound to this candidate, and the source matches item by item.

The real-camera self-test `selftest-1794708688649982000.bin` returned 0 for both load and normal unload; `arm-1794708715725939000.bin` armed successfully, waiting for the next real shot. The stock lock address, Open/Close and handle-resolver checks passed, but at this point `attempted=false`, and an image lease has not yet actually been obtained. No image pixels were modified, and the persistent firmware is still r14.

### Exclusive lease passed; central small-region grain candidate (2026-11-15)

The user reported that capture and playback were normal. Readback of `collect-1794709055945598000.bin` completed and the stock call was restored: the entry was hit once, handle `0x3468`, Open and Close both returned 0, one correct range was returned, while held the references were 1/exclusive state 3, and after release the first 32 bytes of the record were exactly identical to before acquisition. `lease_test.passed=true`. The cache type is `0x12` (stock `PA2NC_UC`, non-cached), so another alias must not be forcibly created as if it were cached memory.

The next candidate `.lab/capture-kernel/1794709776005717000/` is `--route grain`, temporary module `a7capgrain`, dedicated instruction `0xa7b`. It will change the luma of the central 256 × 128 region of the source image of the **next** photo, with a fixed grain strength of 9; it is not a full-frame feature, nor is it wired to the menu parameter. It uses the existing `a7-film-frame.c` algorithm; live view, RAW and persistent firmware are all unmodified.

- Only the previously confirmed source geometry, idle chunk state, single range and exclusive lease are accepted; high-bank handles are rejected for now.
- The stock global lock is only used to acquire/release the reference; during copying, computation and pixel writing, interrupts are restored and the global lock is released, with the DMM exclusive reference retained.
- The physical range and the stock virtual mapping are both verified to be non-cached, and the original mapping `0x7a000000` is used. Byte accesses are accompanied by memory barriers; no cache alias is created and no cache invalidation/write-back is performed.
- A copy of the central region plus an 8-pixel border (272 × 144) is taken and computed in its own buffer, and written back only after verifying that only interior luma bytes change. The whole small block, including border and chroma, is read back and must match the target byte-for-byte. If a mismatch is found, the original luma is restored, and the restore result is then read back and recorded; this experiment does not prove the general behavior of all consumers of the whole-frame DMA.
- Three copies of the small block (original, target and real-camera readback) are saved; `research/capture_grain_fetch.py` retrieves them after collect disarms, verifying the byte range allowed to change and the recorded counts. Even if the source write has been verified, the JPEG effect is not automatically marked as passed.

The QEMU bridge passes 128 calls/1,540 checks; the region write, bounds and simulated-mismatch restore tests on a private full-frame buffer + stock Open/Close pass 27,764 checks. The lock, cache classification and barriers are simulated in this fixture, so real-camera verification must continue.

The same-bundle self-test on the real camera, `selftest-1794709832245124000.bin`, succeeded for load, private-buffer grain processing and unload; `private_selftest=1`. `arm-1794710577476855000.bin` armed successfully, and the user has been asked to shoot a JPEG (L), with the center on a gray wall or solid-color object as far as possible, zoom in during playback and then reconnect to UTM, without restarting. At this point `written_luma_bytes=0`, and neither a real-camera pixel write nor JPEG grain has yet been claimed to pass. The persistent firmware is still r14.

### Small-region real pixels and JPEG passed (2026-11-15)

The user reported that capture and playback were normal. `collect-1794710717657518000.bin` has been retrieved and the stock call restored: one hit, Open/Close succeeded and the state was restored, non-cached type 18; grain processing status 0, 29,544 luma bytes changed by a non-zero amount, 32,768 luma bytes were written back, no restore branch, and the timing was 6 ticks (this kernel has HZ=100, about 60 ms, including copying, computation and verification; it cannot be extrapolated directly to the whole image).

The three copies in `grain-sample.bin`, 235,040 bytes in total, passed readback; the target and the real-camera readback have the same SHA-256 (`acd5b71d...b04fbb`), and there are no forbidden changes in chroma/border. `grain-sample.json` has `source_pixel_write_verified=true`.

The actual photo `_DSC1766.JPG` was then copied read-only: 6000 × 4000, 3,276,800 bytes, SHA-256 `0dc05ad59a80ff3f327f2c0fe65125ca611da7981fcf81df727cf8d96eee1eec`. After output of the whole stream over serial timed out and stopped responding, what was restarted was the diskless experimental VM, not the camera; the transfer was completed with 64 KiB chunks and per-chunk and whole-file hash verification, and the private photo intermediate file on the guest was deleted. No reshoot.

The corresponding central position in the actual JPEG clearly shows a grain rectangle, which matches the modified region; `grain-jpeg-comparison.png` (source before/source after/actual JPEG) has been inspected visually. The local texture metric is about 2.97 times that of the outside; the highest correlation in a small-range translation search between the known noise and the JPEG is about 0.292, which is **not** a pixel-for-pixel identity proof from the source image to the JPEG. Combining the source write to the bounded region, the known boundary and the actual JPEG, it can be confirmed that this grain made it into the straight-out-of-camera output. The complete evidence is written to `jpeg-verification.json` in the bundle; whole-image grain has not yet been verified.

### Whole-image temporary test candidate

Candidate `.lab/capture-kernel/1794711580530284000/`, route `--route full`, module `a7capfull`, dedicated instruction `0xa7c`. The next JPEG (L) has its effective area 6000 × 4000 processed while the stock exclusive reference is held, skipping the 80 pixels on the left of each row; fixed strength 9, seed `0x5a7f1203`; it is not yet wired to the menu strength, nor is it a permanently installed version.

It uses the same optimized grain algorithm, and whole-image processing does not hold the global spinlock or disable interrupts. The central 272 × 144 source sample is still saved, an independent slow reference is computed in full-image coordinates, and it is checked byte-for-byte after processing; this sample can only prove the sampled position, and a byte-for-byte readback of the whole frame cannot be claimed. Report `[349]` on this route means 24,000,000 **processed luma pixels**, not a count of non-zero changes or of actual write instructions. A 48 MB original copy of the whole image is not kept; if verification fails the failure is recorded, and it cannot be claimed that the whole image was rolled back.

Offline, the full-frame private buffer, stock Open/Close and simulated readback errors pass 19,452,765 checks in total, confirming that only effective-area luma changes, chroma and the left row padding are preserved, and that a verification failure does not falsely report a successful restore. The bridge passes 128 calls/1,540 checks. The same-bundle self-test on the real camera, `selftest-1794711638078500000.bin`, succeeded for load, the private-buffer algorithm self-test and unload; there is not yet a timing result for a whole-image real shot, and the persistent module is still r14.

`arm-1794711734730571000.bin` has armed the whole-image one-shot candidate, waiting for the user to shoot. The user has been told about the fixed strength 9, that the save wait time may increase, not to restart, and to reconnect to UTM after playback. No real whole-image processing has been hit yet.


### Whole-image real shot passed; performance optimization candidate (2026-11-15)

The whole-image readback `collect-1794711883154245000.bin` completed, and the stock call has been restored. One hit, Open/Close both succeeded and the lease state was restored; processing of 24,000,000 effective luma pixels completed, taking 996 ticks (HZ=100, i.e. **9.96 seconds**). No failure/rollback branch occurred.

In the central 272 × 144 sample, 32,680 luma bytes changed, the real-camera readback is exactly identical to the independent reference, and there are no forbidden changes in chroma. Sample SHA-256 `fa254b9b0b70189c42b553d4a74b4d30d97d1247b16ad2ab7b1833c9664b84b5`. This is not a byte-for-byte readback of the whole image.

The actual JPEG `_DSC1767.JPG` is 6000 × 4000, 4,718,592 bytes, SHA-256 `d125a0aaa2e882b5aa5f59240c50bfa088f121deb05ddce55622e6cd78d22d1f`. The whole-image thumbnail preview and three original-size crops at top left/center/bottom right have been inspected visually; grain covers the whole frame, and capture and playback were confirmed normal by the user. The evidence is in `jpeg-verification.json` in the bundle. This is a temporary single-shot processing at fixed strength 9, not an adjustable or persistently installed version; the persistent firmware is still r14.

Next, access to the non-cached source image is optimized: aligned UYVY/YUYV uses 32-bit paired read/write-back, with the chroma bits kept at their original values; unaligned layouts keep the byte-by-byte path, and the grain algorithm and coordinates are unchanged. Under ASan/UBSan, 6,720 combinations of different formats, alignments, strides, bounds and parameters are byte-for-byte identical to the slow reference; the complete private source image and stock lease function fixture passes 19,452,765 checks. The new timing has not yet been measured.

The next temporary route `fast` uses a separate module `a7capfast` and UDF `0xa7d`, to avoid overwriting the old module that has been disarmed but is still pinned in the kernel. It must pass the same-bundle real-camera self-test before the next photo is armed; offline tests have not been treated as real-camera performance verification.


### Speed-up measurement, menu verification and consecutive-shot defect

The self-test, arming and readback of the `fast` bundle `.lab/capture-kernel/1794712444608594000/` all succeeded; `collect-1794712604661099000.bin` records 24,000,000 pixels and 876 ticks, i.e. 8.76 seconds, about 12% shorter than the previous shot. The user confirmed capture and playback were normal; in the sample 32,942 Y bytes changed, the actual and reference SHA are the same, and chroma is unchanged. It is still a single-shot temporary version.

Read-only runtime environment evidence `.lab/grain-boot-context/1794712722018997000/`: the current `im.elf` (PID 158) has loaded `viewUnified2.so` and `a7fl.so`, UID=0, and CapEff includes CAP_SYS_MODULE. This proves that the currently running process has load permission, not that loading at cold boot has passed.

Added the offline "Grain (Capture)" resource ID `0x0204fdaf`, menu scalar ID `0x700f`, range 0–9; it is placed on the third page after White Point and before Save, and the pages have 6/6/4 rows. The original curve and save IDs are unchanged. It reuses `film[bank][0]` of schema 4, saved separately for each of the three looks. Stock resource parsing, native menu construction, three independent saves, cancel, and simulated cold boot have passed. At this point there is only a menu candidate, not yet linked to the capture kernel, and the candidate cannot be used for release.

The `repeat` bundle `.lab/capture-kernel/1794713007063983000/` has passed the same-bundle self-test and two shots were actually taken. The user confirmed that capture and playback of both were normal, but `collect-1794713197378826000.bin` shows **1 completed and 1 failed**, so it cannot be written up as grain passing on both shots. The second shot's handle `0xd959` carries the high index extension bit; the old check wrongly counted bit15 into the generation and accessed the wrong slot, returning ESTALE; it stopped before any pixel write and turned the grain selection off, and the stock call has been restored.

The stock resolver `0x85a4` explicitly forms an 11-bit index from the low 10 bits and bit15, and `0x85d8` takes only bit10...14 as the generation; Open at `0x88c8` limits the index to < 0x580. After correcting the sampling and lease checks, QEMU runs the stock resolver over all 65,536 handles, and executes the stock exclusive Open/Close on all 1,408 valid slots of the two index groups, passing 133,913 checks in total; the 14 boundary sampling cases pass. The existing geometry, generation, range, lease, context and cache checks are retained.

The corrected version uses a separate `banks` route, the `a7capbanks` module and UDF `0xa7f`, candidate `.lab/capture-kernel/1794713346566010000/`. Release can only continue after the same-bundle real-camera self-test and another two-shot verification; no new firmware has been persistently flashed, and r14 remains as it was.


### Two-bank handle real shots passed and the complete candidate

For the `banks` candidate, the self-test `selftest-1794713412693503000.bin`, arming `arm-1794713510020385000.bin` and readback `collect-1794713830705013000.bin` all succeeded. Two real shots were taken, with counts of 2 completed and 0 failed; the last shot processed 24,000,000 effective luma pixels in 874 ticks (8.74 seconds), Open/Close succeeded and the resource state was restored. The user confirmed that both shots captured and played back normally.

In the last shot's 272 × 144 source sample, 32,500 luma bytes changed, chroma is unchanged, and the actual is byte-for-byte identical to the independent reference, SHA-256 `cd2fae3d8f1b435ffd38057d1158fed4e59895cf379cbe06962f4a785b398264`; this is a local readback, not whole-frame byte verification. The stock call has been restored, and the temporary module is kept until restart.

Real user-space control bridge evidence `.lab/grain-backend-live/1794713754379608000/`: the same `im.elf` process, using the bridge code of the future resident module, ran strength 9 → off → 9 against the loaded kernel module, with every sysfs write and readback returning 0. This test did not load the kernel module from a cold boot; cold boot is still to be verified by the user after the complete install.

The complete build entry is `research/native_module.py`, adding after the r14 options:

```sh
--capture-grain-menu --capture-grain-kernel .lab/capture-kernel/1794713346566010000 --capture-grain-bridge-proof .lab/grain-backend-live/1794713754379608000/proof.json
```

Output `.lab/native-module-grain-capture/`. `a7fl.so` embeds the kernel module that has passed real shots; at power-on it is first loaded in the off state, the same source identity and armed state are verified, and then the grain value of the saved look is synced. Editing, switching looks, confirming a save and cancelling sync the corresponding value; when processing starts, one copy of the parameters and this shot's seed is fixed, and settings changed midway do not alter the frame being processed. When the source image check or processing fails, the kernel module disables grain and waits for an explicit set/save to retry; it will not continue writing pixels to an unknown source.

The menu is still the three Creative Look pages, with the third page being Light Tones, White Point, Grain (Capture), Save. The original curve IDs, save IDs and schema 4 are unchanged. The verified 6000 × 4000 JPEG (L) source is supported; no claim is made that other JPEG sizes, video, live view or RAW are hooked up. 0 is off; for the other levels the algorithm/menu tests cover 0–9, and real whole-image shots have so far been verified at strength 9.

The candidate install entry is `deploy_fl_grain.py`; the exact pre-image is the accepted r14 module and the r13/r14 curve language files. The order is Simplified Chinese resource 1501, English resource 1502, module 15, each with its own backup and log; the original bytes of `/setting/A7FL0.CFG` and `A7FL1.CFG` are preserved, and acceptance by cold boot follows only after a complete readback. This passage records the candidate and the procedure; whether the actual install has completed must be determined from `verified.json` under the package, and cannot be inferred from the build passing.


### r15 persistent write complete, awaiting cold boot acceptance

On 2026-11-15 the complete candidate was written with the user's authorization, install package `.lab/native-fl-releases/update-r15-grain-tyoj7ine/`, evidence `write-1794714164598707000/verified.json`. The three transactions 1501, 1502 and 15 all reached stage 100 with status=0, the new files and old backups passed complete readback, `/usr` was restored to read-only, and WBI and viewUnified2.so are unchanged; the two user configuration files are byte-for-byte identical before and after the install.

- Module, 115,380 bytes: `33d103c891660cf9521a7661a31c114252070bd2c49c92f930079bc10c15c49d`.
- Simplified Chinese resource: `afe011239985632d26538559006d0a470dcea2b9e181a11979c6c6b7aef82d77`.
- English resource: `b96c0a7a441743ab6f202a0ed1364ae14cc844e12898918c783efea899529a59`.

The user has been asked to cold boot, set grain to 9 on the third page of FL3, confirm the save, shoot in full frame/3:2/JPEG L and play back, then restart again to check the value is retained and reconnect to UTM. **A completed write does not mean cold boot and the complete menu-to-JPEG chain have been accepted**; at this moment the last accepted baseline is still r14, r15 is still awaiting user feedback and a post-restart readback, and the install package is not to be run again.

The read-only inspector `.lab/native-inspect-grain-r15/` has been generated for the new module and passes 2,155 stock accessor checks; `research/grain_resident_read.py` reads the resident state, kernel selection value, uptime and configuration together, reading the three sets of grain/curves with the same schema-4 decoder as the firmware, without loading or re-arming the kernel module and without saving settings. The configuration decoding of the old generic `camera.native_status` only supports schema 1–3, so here only its resident report read is used, and its old configuration diagnosis must not be misreported as schema-4 corruption.


### r15 cold boot feedback and read-only check (2026-11-15)

The user reported "the grain menu is there, capture and playback are normal, it is still 9 after restart, reconnected to UTM". The subsequent read-only check `.lab/grain-resident-read/1794714565483365000/` confirmed that the installed module hash is the same as r15, resident bootstrap ready=1, stage=3, runtime fault=0, last_error=0; the kernel module is armed, and in this run 1 shot completed processing and 0 failed. The inspector did not load the kernel module, save parameters or write persistent files.

The two schema-4 configuration files were each decoded by the decoder from the same source as the firmware: slot 1 is generation 50, FL3 grain 9; slot 0 is the newer generation 51, FL3 grain 0. The current runtime has generation=51, dirty=0, and kernel selection=48 (FL3, grain 0), consistent with the latest saved value. This proves that grain is currently off, and the user's report of "still 9 after restart" cannot be written up as independently confirmed by this readback. The user has been asked whether they set it back to 0 and saved after testing, and the acceptance record will be completed once this is clarified; it was not changed back to 9 on our own initiative, and nothing is flashed again. The original proof is kept unchanged, and this is recorded separately in `acceptance-review.json`.


### r15 acceptance complete, as the baseline for subsequent development (2026-11-15)

The user further confirmed "yes, I set it back to 0 after trying it". Grain 9 at generation 50 → grain 0 at generation 51 is the result of a save the user made deliberately, consistent with the current capture-side selection=48, and is not parameter loss. Combining the user's feedback on cold boot, the menu, capture and playback, and retention across restart with the resident and kernel read-only checks above, r15 passes acceptance within the verified scope and replaces r14 as the pre-image baseline for subsequent updates on this camera. Grain currently stays at 0, and the user's settings were not modified nor was anything written again.

The final record is `.lab/grain-resident-read/1794714565483365000/acceptance-final.json`; the earlier pending-check record and the original readback are kept, and the historical proof is not backfilled. The verified scope is post-capture grain for full frame, 3:2, JPEG large size L (6000 × 4000), where processing at strength 9 adds about 9 seconds. Grain does not act on live view or RAW, and halation is not yet hooked up; the real-shot effect at other sizes, in burst shooting and at other strengths is not inferred from this acceptance. The menu and the independent parameters of the three looks pass offline tests, and this round's real-camera grain acceptance used FL3.
