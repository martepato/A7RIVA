# A7M3 4.04 stock 3D LUT

The stock selection, packing, generation, chroma coordinate conversion, and segmented write functions have been executed, with input provided by an existing on-camera BK4 backup. Early on, the [on-camera FL approximation trial table](native-fl.md) was loaded through the maintenance interface; there is now an independent in-camera menu and dual capture table module, cold-boot loading and source table readback passed, and the user confirmed a visible difference for the FL switch; see [current installation status](native-creative-look.md). The test registers are ordinary QEMU memory and do not simulate the Sony ISP.

## Reproduction

```sh
python3 research/lut3d_native.py \
  --avcam "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha3_unpacked/av-cam.bin"
```

Synthetic data is used by default. To use an existing private settings backup, add `--settings /absolute/path/to/settings.bin --pmca /absolute/path/to/Sony-PMCA-RE`. The script does not connect to the camera; it checks the firmware hash, index, BK4 checksum and length, and reads only the four located properties.

Once the existing UTM / USB channel is ready, `python3 a7m3.py lut-snapshot` can be run. This read-only command first checks the internal version, then compares the direct reads of the four properties with a full BK4 snapshot, and saves to `.lab/lut-snapshots/`. It does not write backup properties or firmware. The on-camera check on 2026-11-11 passed: the four direct reads agree with the full snapshot taken at the same time, and are also byte-for-byte identical to the historical backup used by the stock function tests above. The `Sense 0x9 0x81 0x83` seen when first reading the model disappeared after the user restarted and reconnected to UTM; that failure occurred before the LUT read.

Expect `QEMU_NATIVE_3DLUT_PASSED`; the proof file is at `.lab/lut3d-native/proof.json`, recording the source, firmware fragment, input, ELF, and log hashes. Firmware and camera body data do not go into Git.

- 103,680 node packing combinations: 405 positions × 256 input byte values, checking the range of every write.
- 180 table generation combinations: two input types, six levels, three destination positions, five kinds of input (including a null source pointer); depth and SD conversion are off.
- 512 selector combinations: 256 selector bytes × level 7/8, checking the source address, table content, enable, output address, and state changes. The full stock function is executed, but the mode, configuration, and state are supplied by a fixed fixture.
- Eight bank copies: checking the start, length, write flag, gaps, and boundaries; invalid banks 8–255 are not copied.
- 8,194 signed chroma coordinate compression/expansion checks: `0x522d2c` and `0x522d68` are executed in full, with input −2048...2048, compared against the stock lookup table and boundary clamping.

memcpy/memset are checking stand-ins, and logging is a failure trap. Full frame scheduling, cache synchronization, and hardware processing were not run.

2026-11-12: the cache problem was reproduced in the stock table selection function. With table 0 already generated and the state at 2, when only the AV-CAM source table bytes are modified, the stock refresh check still returns unchanged and the packed output keeps the old values; switching the stock strength field or re-entering the generation state in the fixture both rebuild it. The stock refresh check `0x522dec` compares the selector byte and several mode parameters, and does not compare the source table content.

A fix prototype that is **enabled only in QEMU** was added: at the call to the refresh check in the stock state-2 branch (`0x5239d4`), if the current fixture context is using table 0 and the 1215 actual source bytes have changed, the stock code is made to repack. Verified: both writing and restoring FL source values refresh, identical bytes and the unused tail do not refresh, and other tables are unaffected. The test uses an exclusive and stable source buffer and cannot be used directly as a camera patch. On the real camera it still has to be confirmed which selector byte and refresh branch photo mode uses, and how source table updates are synchronized with the capture thread; no write package was built.

On-camera feedback: after changing "Creative Look" the live view did not update, and the change only appeared after switching "Creative Style". This is consistent with the cache reproduction above. The QEMU fixture now generates color tables with the actual FL contrast algorithm and, with the selector byte, strength, and mode held unchanged, verifies in sequence "Off → On (−9) → +9 → same value → Off". Each step checks all 405 packed nodes: a source value change refreshes, the same value and the unused tail do not refresh, and other tables are unaffected after leaving table 0. The cache records the current source values only after the packed output is confirmed. The pass marker is `NATIVE_3DLUT_FL_PREVIEW_PASSED`. What this verifies is the consumer-side refresh condition; real frame scheduling, ISP display, and on-camera installation have not been verified.

2026-11-12 follow-up: the on-camera r8 same-value resend did not pass live-view acceptance; r9 switched to the Linux stock model queue and a same-process timer, briefly switching the style and then restoring the original value. After a cold boot the user confirmed that no manual style switch is needed, live view updates with adjustments, and the original style is preserved; see the [r9 acceptance record](native-creative-look.md#r9-live-view-updates-automatically-after-adjusting-creative-look-accepted). The AV-CAM consumer-side patch above is still used only in QEMU and was not written with r9.

### JPEG capture table selection

Using the BK4 `0x30001` control table of the same camera body, the stock descriptor generation `0x526a90` and table selection `0x523894` are executed. The ordinary live-view fixture selects table 0; the still-capture fixture selects table 2 (sRGB) and table 1 (Adobe RGB) according to the color space. The stock still Develop builder sets the input flag `params[1]=1`; that branch does not depend on the preview cache and repacks the currently selected source table. The earlier table 0 cache reproduction still applies to the original fixture, but must not be interpreted as meaning that the still Develop branch needs to be modified.

The interoperability identifier of the two earlier comparison JPEGs is `R03` (Adobe RGB) for both. So the earlier settings-verification version, which only wrote table 0, could not cover that capture, and changing only the sRGB table would not be enough either. The r4 dual capture table version updates tables 0, 1, and 2, where tables 1/2 are fixed recipes. The current r5 builds on this by strengthening the default recipe and connecting the five color sliders; after a cold boot the parameters and the capture color tables read back consistent, and the user confirmed that the photo difference between Contrast −9/+9 is obvious; the other individual items and the two color spaces still need to be tested separately. Implementation and limits are in [in-camera menu module](native-creative-look.md#r5-stronger-default-effect-and-capture-side-adjustments).

On top of the original test command, using the stock BK4 from before the experiments and appending `--capture-look`, `offline-capture-table1.bin` and `offline-capture-table2.bin` can be generated offline. The two tables are each generated from their own stock table, keeping the property tail and the stock control table. For strength levels 1–8 of each table, QEMU checks all 405 nodes for stock → FL → restore, and limits the luma and chroma changes after packing, to avoid jumps when crossing the signed encoding boundary. The marker is `NATIVE_3DLUT_CAPTURE_LOOK_PASSED`; the low-strength tests verify numeric boundaries and do not calibrate actual color.

The candidate files have been integrated into the [dual capture table resident module](native-creative-look.md); on 2026-11-12 the module was written to the real camera and fully read back; the read-only check of the resident state and the two FL source tables after a cold boot passed, and the user confirmed a visible difference for the switch. The new-version on/off comparison JPEGs have not yet been read, the two color spaces have not been accepted separately, and the restore result has not been quantified. QEMU did not run the Sony ISP and did not verify on-camera cache synchronization. Do not treat the offline table files as an update package.

## Traced locations

Input SHA-256: `e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7`. The table below gives file offsets; add `0x635c6000` for the runtime address; these are not addresses a Linux process can access directly.

| Offset | Role |
| --- | --- |
| `0x367a98` | CamShadowReadBackupAll calls Backup_nread_multi; static trace |
| `0x1141964`, `0x1141c18` | Two backup ID tables, indices 4–7 are `0x30004`–`0x30007` in both |
| `0x1141ec8` | The corresponding destination address array |
| `0x523894` | Stock table selection and generation dispatch; the full function is executed in a fixed fixture |
| `0x5231fc` | Create3DLUT / Copy3DLUT; the entry includes ldr r2,[r0], so it cannot be started from the later push |
| `0x522da8` | Single-node seven-bit packing and position permutation |
| `0x8a9658` | Permutation table of 405 u16 values, matching the independent parity bank model entry by entry |
| `0x62d368` | Descriptor +0x18 enable, +0x14 pointer; calls the write function or copies 1620 bytes; static trace |
| `0x70ea4c` | Write flag on, eight-segment copy, write flag off |
| `0x706e08` | Takes the register base address from object +4 |
| `0x70e8d4` | The write flag is at base +0x15d40 |
| `0x70e8fc` | Selects the bank destination address and copy length |

### Stock backup source tables

| Property | Runtime buffer offset | Consumer |
| --- | --- | --- |
| `0x00030004` | `0x10c0235` | Three-plane table 0, first 1215 bytes |
| `0x00030005` | `0x10c0769` | Three-plane table 1, first 1215 bytes |
| `0x00030006` | `0x10c0e09` | Three-plane table 2, first 1215 bytes |
| `0x00030007` | `0x10c1571` | Three sets of two-plane tables, 162 bytes per set |

In this camera's stock backup all four items are 1280 bytes with property bits 8; the first three are non-empty and the fourth is all zeros. The tail after the 1215 bytes of the first three items is all zeros; this is not taken as grounds for treating the tail as usable storage. The third item has values in 64–127 and the first two have values in 128–255, so signed scaling and seven-bit truncation must not be conflated. Later diagnostics and the FL trial change only table 0, with a separate stock backup and restore tool; see the trial document mentioned above.

The selector uses `group=(selector>>5)&3`, `number=selector&15`. group 0, number 0–2 select three-plane; group 1, number 0–2 select two-plane; the rest are empty tables. Bit 4 also takes part in the SD condition. This test fixes SD off and did not reproduce real mode switching. Discovering these properties does not mean they may be overwritten; a design with an independent FL table and restoration of the stock state is still needed.

## Storage format

The three-plane logical shape is 5×9×9, `i=a*81+b*9+c`, with the three components at i, i+405, and i+810. The two-plane shape is 9×9, with the first component set to zero and the other two components coming from b*9+c and b*9+c+81, repeated five times along a.

Each node is a little-endian u32: `((component0&127)<<16)|((component1&127)<<8)|(component2&127)`. At level 1–7, Create first treats the source byte as a signed eight-bit number, multiplies by level, and arithmetic-shifts right by 3; with other conversions off, level 0/8/255 does not scale. Level 0 must not be read directly as turning the effect off.

[lut3d_format.py](../research/lut3d_format.py) provides storage packing and unpacking, using the [-64,63] code range that other stock branches clamp to, and rejects out-of-range values; it is not a converter from RGB to the camera's color encoding.

The bank is `(a&1)*4+(b&1)*2+(c&1)`, with coordinates increasing within a bank:

| bank | Nodes | Input byte offset | Destination offset within registers |
| --- | ---: | ---: | ---: |
| 0 | 75 | 0x000 | 0x17000 |
| 1 | 60 | 0x12c | 0x17200 |
| 2 | 60 | 0x21c | 0x17300 |
| 3 | 48 | 0x30c | 0x17400 |
| 4 | 50 | 0x3cc | 0x17500 |
| 5 | 40 | 0x494 | 0x17600 |
| 6 | 40 | 0x534 | 0x17700 |
| 7 | 32 | 0x5d4 | 0x17800 |

## Remaining integration work

The SD conversion references the coordinates [0,64,128,192,256] and [-128,-96,-64,-32,0,32,64,96,128] and nonlinear expansion/compression tables. This supports the research direction of luma/chroma correction, but the channels, units, transfer function, and hardware interpolation cannot yet be determined. An sRGB .cube must not simply be reduced to 405 points and flashed.

Still to be closed: native menu parameters, mode selection, independent storage and restore of a custom table, color encoding, and JPEG real shots. Sharpening/clarity additionally need an in-camera spatial processing path. The existing eight QEMU adjustments and the real camera firmware are still different implementations.
