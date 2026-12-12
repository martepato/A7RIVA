# FL direction: A7M3 4.04 in-camera color interface research

Added: [Stock 3D LUT path and reproduction](native-3dlut.md). The 5×9×9 table packing independent of Gamma, the stock backup source table, the selector, and the segmented write function have been found, and stock code component tests have been run. Since then there is an [on-camera approximate FL trial table switched from the Mac](native-fl.md); loading and readback passed, while final images and persistence across reboot are still pending acceptance.

2026-11-11. The stock extended Gamma message packing function, the AV-CAM receive function, parameter-passing fragments, and one stock one-dimensional curve sampler have been executed offline. **The sampler's 1025-node format is confirmed, but the connection from the extended pointer to this sampler, the address space, and the final photo output are not yet confirmed.** The new in-camera trial goes through the backup LUT path above and does not use this not-yet-closed Gamma pointer interface.

The Sony A7 IV [Creative Look Help Guide](https://helpguide.sony.net/ilc/2110/v1/en/contents/TP1000640837.html) lists eight adjustable items and describes the color and contrast characteristics of FL. That guide does not give an FL LUT, algorithm, or internal implementation that could be ported to the A7M3. Any later self-made effect should be labeled as an approximate experimental effect; nor is it assumed here that Sony's FL necessarily uses a 3D LUT internally.

## Conclusions this round and evidence levels

| Conclusion | Evidence | Boundary |
| --- | --- | --- |
| 4.04 has an extended Gamma switch, a Picture Effect Gamma mode, and a table pointer parameter | Stock error strings, parameter requests, and machine code | The names do not state the table's dimensionality, color space, or memory layout |
| Two input message IDs are accepted, and the parameters are packed into a 14-byte control message | The stock ARM function and the common converter pass 154 checks in QEMU | The ObjMsg, Param, and logging boundaries are provided by test doubles |
| The corresponding sequence sends the 14 bytes to an OSAL message queue | Static call chain, including the explicit `SeqSetExGammaTableControl` error text | Message send/receive, the ISP application result, and real shots have not yet been verified end to end |
| The AV-CAM registration table points `0x40f0` at a parameter receive function | Exact-value check of the registration table; the stock receive function passes 2560 QEMU checks | The two ends have not yet been run together; a successful receive does not mean the curve is applied |
| AV-CAM has a 1025×uint16 → 96×uint32 curve sampler | The stock sampler, interpolation, and division pass 1,049,088 output comparisons in total | The format of this function is confirmed; it cannot be concluded from this that the extended pointer accepts the same format |
| The extended address is copied through the parameter structure to the `+0x730` field, then packed by the branch numbered `0x2072` | Stock fragments connected by a test fixture; 15,600 path checks and 46,800 packing checks pass | The full call chain was not run; none of these fragments read the color table, so application to photos cannot be proven |
| The table address is copied only as a 32-bit number | QEMU tests with 0, 1, ordinary values, and high-bit values pass | The packing function does not validate or read the table contents; a successful return does not mean the address is usable |
| There is also a Monitor LUT related path | `SequenceAppSetMonitorLutCmd` and `MSG_ID_VDF_DISP_SET_MONITOR_LUT` strings | Must not be conflated with the color processing of the final JPEG |

This round only did local static analysis and offline QEMU execution of the Gamma interface; no extended Gamma command was sent to the camera, no new table address was passed in, and image processing was not modified. The RW icon fix written in the same period is an independent UI change.

## Pinned versions and reproducible tests

The input is the user's locally unpacked `/usr/lib/libObj.so`, SHA-256:

```text
1117453a969c9dedeb9bf6b006514fd9c2644a79085590a797189df109d64d23
```

After installing the ARM GNU toolchain and QEMU, just run:

```sh
python3 research/gamma_interface.py --usr \
  "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha15_unpacked"
```

The script extracts the 300 bytes from `0x00ab69c4` to `0x00ab6aef` from the local stock library, as well as the common converter `0x00aced80–0x00ad0033` and the original GOT table, preserving the original virtual addresses, branches, and literals. The test runs in ARM QEMU with no network and no USB; only `ObjMsg::GetMessageId`, `GetParam`, `Param<int>::GetValue`, and the error logging function are replaced. The original bytes, ELF, logs, and hash proof are saved in the ignored directory `.lab/gamma-interface/`; Sony binaries are not published.

Expected marker: `QEMU_GAMMA_INTERFACE_PASSED 154 cases`. 77 checks are each executed through the direct entry and through the stock `0x40f0` dispatch, covering the two accepted messages, all valid combinations of the two switches, five classes of pointer values, seven missing-parameter masks, invalid enums, seven unrelated messages, and the guard bytes before and after the output. The proof file explicitly keeps `table_format_known=false`, `output_path_known=false`, `flash_ready=false`.

## Confirmed calling convention

The register arguments of the original Thumb entry `0x00ab69c5` are: `r0=message object`, `r1=output buffer`, `r2=32-bit sequence field`. The addresses here are firmware ELF virtual addresses, not absolute process addresses that can be used directly on a real camera.

Accepted message IDs: `0x75e6`, `0x76ac`. An invalid message returns 4; valid input returns 0. These two numbers have not yet all been associated with message enum names, and they must not be mixed up with downstream control numbers.

| Parameter ID | Name confirmed by stock error text | Verified encoding |
| --- | --- | --- |
| `0x9a18` | `PARAMID_EX_GAMMA_TABLE_SW` | `0x4da → 0`, `0x4db → 1` |
| `0x9a19` | `PARAMID_PICTURE_EFFECT_GAMMA_MODE` | `0x4dc → 0`, `0x4dd → 1` |
| `0x9a1a` | `PARAMID_EX_GAMMA_TABLE_POINTER` | Copied as-is as 32-bit little-endian |

| Message offset | Length | Behavior |
| --- | --- | --- |
| 0 | 1 | Writes `05` |
| 1 | 1 | Not written by this function; statically observed that the caller zeroes the whole message first |
| 2–3 | 2 | Writes `f0 40`, downstream control number `0x40f0` |
| 4–7 | 4 | The third argument copied little-endian; the actual semantics still need downstream confirmation |
| 8 | 1 | Extended Gamma switch encoding |
| 9 | 1 | Picture Effect Gamma mode encoding |
| 10–13 | 4 | Table pointer value, copied as-is |

Missing parameters and invalid enums return 4, but may already have overwritten some output fields. The caller must discard a failed result. The packing function does not validate the table address's alignment, accessibility, size, or address space.

## Static call chain and points for further tracing

The locations below all belong to the hash-matched `libObj.so`; so far the common converter and the packing function have been execution-tested, while the sequence and queue send remain static observations.

- `0x00b12090` sequence entry: the error text is `SeqSetExGammaTableControl`; `0x00b120c6` zeroes a length of 14, `0x00b120d4` passes control number `0x40f0`, and `0x00b120d8` calls the common converter `0x00aced80`.
- The common converter uses the pointer `0x00ab69c5` in GOT `0x0126ae58 + 0x3c64 = 0x0126eabc`. QEMU keeps the original indirect dispatch and confirms that `0x40f0` reaches the extended Gamma packing function.
- `0x00b120e4` specifies a send length of 14, and `0x00b120ea` calls the send wrapper `0x00b10c84`.
- The send wrapper calls `osal_valloc_msg_wait` to allocate a message, then copies the message data, and finally calls `osal_snd_msg` at `0x00b10cf8`. This code itself also does not read what the table address points to.
- The initialization path registers a zero value for the table pointer at `0x00a3baf0` / `0x00a3bafe`, registers `0x4da` for the switch at `0x00a3bb3c` / `0x00a3bb4c`, and registers `0x4dc` for the Picture Effect Gamma mode at `0x00a408fe` / `0x00a4090c`. These are static defaults and do not represent the current camera body state.

This original packing test still keeps `table_format_known=false`; the new findings and execution evidence are recorded in the separate `gamma-avcam/proof.json`, to avoid merging the two tests into an end-to-end verification.

## AV-CAM receiver and one-dimensional curve (added)

The input is `0700_part_image/dev/nflasha3_unpacked/av-cam.bin`, 18,449,784 bytes, SHA-256:

```text
e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7
```

All of the following are **file offsets** in this binary. The base address `0x635c6000` is consistent with its ORIL header and absolute function pointers; it is not a general address that can be passed to a Linux process.

| File offset | Static observation / executed verification |
| --- | --- |
| `0x1174a20` | Four u32 values `40f0, 63be1235, 0, 63be9d4d`, associating the receive function and the parameter check function |
| `0x61b234` | Stock receive function; reads the two switches and the little-endian 32-bit pointer from message bytes 8, 9, and 10–13, saves them to the state block `0x1039774 + 0x2bc/0x2c0/0x2c4`, and returns 1 |
| `0x623d4c` | Parameter check path; compares the state and the requested values and logs differences; no table length or memory validation found |
| Near `0x5e797a` | Transfers `+0x2bc/0x2c0/0x2c4` of the source structure to `+0x6e4/0x6e8/0x6ec` of the imaging parameter structure, and sets status bytes according to the switches and a non-zero pointer; static observation only |
| `0x7f89dc` | Writes the imaging parameters into a later parameter block; `0x7f8a54` copies the `+0x6ec` pointer to `+8` of another output structure, still without reading the curve |
| `0x7f8aae` | Independent one-dimensional sampler; the stock machine code has been executed in QEMU |
| `0x7f8a82` / `0x19f40` | The integer interpolation / unsigned division called by the sampler, both executing stock machine code |
| `0x8b5f52` | Stock identity nodes of 1025 u16 values: `min(i*64, 65535)`; extracted from the local firmware and checked entry by entry |
| `0x5e8616` | One sampler call site found so far; selects the stock contrast / Picture Effect table, **it has not yet been proven that the extended pointer is used here** |

The stock receive function copies switch values 0–255 verbatim and also does not dereference the table pointer. The offline experiment covers the two logging branches, five classes of pointer values, and the write boundaries of the state block; it is executed here only with a complete 14-byte input, which does not mean short messages are safe.

### Confirmed sampler format

- Arguments: `r0=&u16 mode`, `r1=96×u32 output`, `r2=96×u16 input sample values`, `r3=1025×u16 curve nodes`.
- For each input `x`, take `i=x>>6` and read `T[i]` and `T[i+1]`. The node abscissa is `i*64`, and the abscissa of the last node is **65536**.
- The interpolation is computed as `T[i] + (((x&63)*(T[i+1]-T[i])+32)/64)`, using the stock unsigned division. The current generator accepts only monotonically non-decreasing curves; a decreasing curve is not interpreted as a supported format.
- When the mode equals 1 the interpolated result is kept; other modes shift right by 6 bits, round on bit 5, and limit the result for a normal monotonic curve to no more than 1023.
- The last value of the stock identity nodes saturates at 65535. So input 65535 interpolates to 65534; it cannot be assumed that this table is strictly identity at every 16-bit code value.
- The format carries no metadata such as length, channels, or color space; this function alone needs an input table of at least 2050 bytes. The full allocation size or cache requirements on the camera side are not inferred.

There is also a 96-u16 Gamma loader at `0x56a09c`, which checks that the length in the input descriptor must be 96, then copies and performs address translation; the call chain also includes `0x55e304`, `0x612da0`, and `0x7fdd92 → 0x5e80bc`. This is a different table level; it has not yet been connected to the extended message and is not included in this round's execution proof.

### One command to reproduce the AV-CAM test

```sh
python3 research/gamma_avcam.py --avcam \
  "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha3_unpacked/av-cam.bin"
```

Outputs `QEMU_AVCAM_GAMMA_PASSED`: 2560 receive checks and 1,049,088 sampling comparisons. It covers all 65,536 u16 input values, four modes (0, 1, 2, 65535), and four monotonic curves (stock identity, quadratic curve, constant, experimental FL tone curve), checking the output boundaries each time. The tail block of the four groups is padded with 65535, so the number of comparisons is slightly larger than `65536×16`.

The script pins the firmware hash and keeps the stock load address and machine code in QEMU `virt` memory. The only reachable replaced call is logging; the divide-by-zero path is set as a failure trap and should not be triggered. The output `.lab/gamma-avcam/proof.json` records the hashes of the firmware, source code, candidate tone table, and logs, keeping `external_pointer_to_sampler_proven=false`, `pointer_address_space_known=false`, `jpeg_output_proven=false`, `flash_ready=false`. This is not a whole-camera or ISP emulation, nor a verification of the complete RGB LUT on ARM.

## Conditions for the next hookup step

1. Keep looking for the consumer that actually dereferences the extended pointer. It has been traced from `+8` of the `0x7f89dc` output structure to parameter block `+0x730` and the `0x2072` status packing branch (see below); this path only copies the address, and the queue run and pixel processing chain are not yet closed.
2. Find the producer, allocator, and releaser of a non-zero table pointer, and confirm whether the address is a process virtual address, a shared memory address, a physical address, or a handle. Record the address and mapping read-only, without yet dereferencing a region of unknown length.
3. For the extended interface itself, determine the table length, element bit width, channel arrangement, input/output encoding, ownership, lifetime, and cache synchronization requirements. The 1025-u16 format of the independent sampler settles only one of the candidate functions; there is still no evidence that a desktop 3D LUT can be imported directly.
4. Separately confirm the effect on preview, Picture Effect, JPEG, video, and playback. An interface name containing Gamma or LUT is no substitute for photo output verification.
5. Once a valid stock table and an explicit length are available, first do a read-only export and an unmodified reload experiment, then test an identity table. Only after that consider a reversible RAM color transform and real-shot comparison.

For now there is no basis for handing `.cube` text, an arbitrary RGB array, or a host process address directly to this interface. The next development continues from the dispatch relationships and pointer sources above, keeping the already verified Retro Wardrobe and RW icon; the on-camera same-level "Creative Look" menu still needs to be added.

## Tracing before continuing to flash: address passing and status packing

This round used `a7m3.py status` to confirm read-only that the UTM serial port and one Sony mass storage device are visible (`VM_SERIAL_BRIDGE_OK`, `VM_SONY_MSC_PRESENT`). Maintenance mode was not entered, no Gamma table was sent, and no camera partition was written. The FL native menu and photo processing are still not implemented, and the existing `flash` / `creative-*` write commands do not include FL.

Added [gamma_route.py](../research/gamma_route.py), an [ARM adapter](../research/gamma_route.S), and a [check program](../research/gamma_route_harness.c); the input is still the `av-cam.bin` with the pinned hash above. All addresses below are file offsets.

| Path | Stock code behavior | Evidence this time |
| --- | --- | --- |
| `0x61b234` → state `0x1039774 + 0x2bc/0x2c0/0x2c4` | Saves the switches, mode, and pointer | Full function executed |
| `0x5e797a–0x5e7a23` | Source structure `+0x2c4` → parameter `+0x6ec`; sets switch conditions and override values | Unmodified basic blocks executed; register context provided by the fixture |
| `0x7f8a3c–0x7f8a5f` | Parameter `+0x6ec` → descriptor `+8` | Unmodified basic blocks executed; the remaining descriptor fields provided by the fixture |
| `0x60f96a–0x60f982` | Binds this descriptor location to global `0x103728c + 0xb18`, so the address is at `+0xb20` | Static observation; the whole caller was not executed |
| `0x5e008a–0x5e0099` | Aggregate parameter `+0xb20` → frame parameter `+0x730`, and copies to diagnostic block `+0x904` | Unmodified basic blocks executed; the surrounding large function was not run |
| `0x60e990` / `0x77d220` | The former selects one of two parameter buffers of size `0xb7c`; the latter places the parameter address at context `+0x38` | Static observation; the test constructs the context directly |
| `0x6158bc` | Compares `context[+0x38] +0x730` with the cached address; when changed or forced, copies it to the last four bytes of the 12-byte output, and returns 0 when unchanged | Full function executed, `memcpy` double; the registration table `0x1173a98` is `0x2072, BASE+0x6158bd` |

In the bridge fragment, `+0x6e0` keeps the requested switch after override; when source `+0x27c==1`, `+0x6e4` is set to 0. `+0x6dc` / `+0x6dd` are set to 1 only when their respective switch **is exactly 1 and the address is non-zero**. The debug override table can replace the address. There is no length check, address translation, or reading of table contents here; passing in a non-zero value is not proof of a valid table.

The original outer call `0x60ea08` first calls `0x60fb00`, then `0x60f944`; this test did not reproduce the update timing of the real loop, so it cannot be claimed from the fragment order that the new table has been adopted in the same frame. `0x2072` is only the status packing registration number found here; the output header initialization and the queue destination have not yet been traced, and **it must not be treated as a color table upload or pixel processing command**.

Reproduce:

```sh
python3 research/gamma_route.py --avcam \
  "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha3_unpacked/av-cam.bin"
```

Expected `QEMU_GAMMA_ROUTE_PASSED`. The 15,600 path checks cover switch bytes 0–255 with complementary mode values, the four valid 0/1 switch combinations, two source override states, five classes of address bit patterns, and six debug override cases. Each one additionally checks the three outputs for address changed, unchanged, and forced, for 46,800 checks in total; it checks that the source data is preserved, the output guard regions, and the extent of writes to the complete fixture structure. The test did not read the memory these addresses point to.

The test keeps the stock fragments, addresses, and PC-relative literals; it replaces the mode query and the `memcpy` boundary, and sets logging as a failure trap. The first eight bytes of the 12-byte packing are specified by the fixture and are **not a confirmed device protocol header**. What it verifies is the fragments chained by the fixture and the packing function, not the complete imaging chain. `.lab/gamma-route/proof.json` records the hashes of the source file, stock fragments, ELF, and logs, and still keeps `native_full_call_chain_executed=false`, `pointer_address_space_known=false`, `external_pointer_to_sampler_proven=false`, `jpeg_output_proven=false`, `flash_ready=false`.
