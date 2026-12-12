# r16: post-capture positive and negative vignette

Development and acceptance date: 2026-11-15. r16 has been persistently written, fully read back, and accepted through the user's cold-boot trial and a read-only status check. The public version stays at v0.01, with the asset overwriting the old package as r16-vignette; this page records the temporary real shots, the persistent write, and the cold-boot results separately.

## Operation and scope

Go to MENU → Camera Settings 1 → page 14 → Creative Look. The third page adds "Vignette (Capture)" after "Grain (Capture)" and "Halation (Capture)", with Save last. Range −9...+9: negative values darken the four corners, positive values brighten the four corners, 0 turns it off. FL, FL2, and FL3 each save their own value; the Save → Confirm/Cancel → Complete flow is unchanged.

The currently verified scope is full-frame, 3:2, 6000×4000 JPEG L, processed before encoding. The vignette does not apply to live view or RAW. When testing the effect you can temporarily set grain and halation to 0 to observe the vignette on its own; the upgrade itself keeps existing settings.

The new configuration is schema 5, still 128 bytes long. Three signed bytes at 116...118 store the vignette of the three looks respectively, 119...123 are reserved as 0, and 124...127 are the CRC. After decoding an old schema 4, the vignette defaults to 0; an old configuration is not rewritten before a save is confirmed. The old r15 does not recognize schema 5; rolling back requires a matching backup of the old settings.

## Algorithm and real frames

`payloads/a7-film-vignette.c` uses an integer elliptical distance and a smoothstep transition: the gain in the central region is unchanged and varies smoothly toward the four corners. The corner gain is 0.25 at −9 and 2 at +9, and 0 is a byte-for-byte identity; this is a gain on encoded YUV and is not claimed to be equivalent to linear exposure stops. Chroma is centered on 128 and uses the average gain of adjacent pixels. Row padding, picture boundaries, and the work area have separate checks.

The kernel module `a7capvig` reuses the already verified JPEG pre-encode callback, exclusive DMM occupancy, and cache synchronization; it runs the existing grain/halation first, then the vignette. At the start of each shot it atomically snapshots the mode and the three strengths, which do not follow menu changes during processing. It skips when there is no effect or when turned off; it does not write pixels when the format/geometry does not match what has been confirmed.

The three-level test and the persistent candidate use the same kernel binary. The read-only load parameter `diagnostic=1` runs −9, 0, +9 in order and then stops; a normal boot omits this parameter, which defaults to 0, and uses the menu value. After the upgrade, the resident `diagnostic=0` must be confirmed.

In the first round only the negative level succeeded, and the second shot exited on a busy DMM lock; the record is kept in `.lab/capture-kernel/1794730182166987000/` and is not used as evidence that the three levels passed. The fixed version attempts a non-blocking acquire at most 64 times, restores the interrupt flags after each failure, and has no sleep or unbounded wait; if it still fails, it stops effect processing and cannot bypass the occupancy check. The ARM tests cover brief contention, all 64 attempts failing, the two observed buffers and their release, and the synchronization failure path.

## Three-level real JPEG verification

The final diagnostic directory is `.lab/capture-kernel/1794730878828623000/`. The user confirmed that the three shots and their playback were normal; the readback was 3 completed, 0 failed, after which the callback was disabled. The three shots are `_DSC1791.JPG`, `_DSC1792.JPG`, and `_DSC1793.JPG`, all with EXIF 1/10 s, F4, ISO 100.

Each photo is compared against its own pre-encode samples, 8×8 pixels at each of the four corners and the center. An independent integer reference checks the source image transform byte-for-byte; the luminance error is checked after lossy JPEG encoding:

| Strength | Result | RMS range of the four-corner and center JPEG vs. the processed samples |
|---|---|---:|
| −9 | Four corners darkened, center unchanged | 0.000–1.118 |
| 0 | All five source samples byte-identical | 0.515–1.179 |
| +9 | Four corners brightened, center unchanged | 0.771–1.244 |

For the positive and negative levels, the final JPEG at no fewer than two visible corners is significantly closer to the processed samples. The report is `jpeg-vignette-proof.json`, `passed=true`; it proves that the vignette of this same binary reached the straight-out-of-camera output this time, and does not represent per-pixel verification of the whole photo or of other capture sizes. `research/capture_vignette_jpeg_test.py` keeps the hashes of the photos, metadata, source samples, and callback records.

## Boot recovery problem found and fixed this round

On the cold boot after the first experiment, the user reported that the entire "Creative Look" entry had disappeared. A read-only check proved that the r15 module and language resources were still the accepted versions and that the two user configurations were unchanged. The stock color tables had actually kept the previous confirmed generation 52 / FL; the latest configuration was generation 53 / FL3, while both preview logs were already FL3. The old recovery logic could not recognize the previous confirmed value still left in the color tables; on the next boot it again repeated preparation of the already existing read-only capture table and returned −11.

This round first backed up the configuration and the work logs, confirmed byte-for-byte that the actual three color tables were exactly the result generated for generation 52, then added that confirmed recipe through the existing work-log interface and reset the preparation flag under the lock, letting the original boot path recover generation 53. The user then confirmed that the entry and FL/FL2/FL3 were all restored. Only the recovery log was updated here; no user parameters were changed and the persistent module was not replaced. Recovery evidence:

- `.lab/fl-menu-recovery/1794731098201028000/`: file identity, configuration, and color table comparison.
- `.lab/fl-startup-history-recovery/1794731888495330000/`: backups before and after the log repair, write results, user configuration unchanged.
- `.lab/fl-menu-recovery/1794731952624461000/`: after recovery, runtime_ready=1, generation=53, no errors.

The permanent fix in r16 reads the complete and immediately preceding confirmed generation from the other configuration slot, and allows recovery only when the actual color tables match that recipe byte-for-byte; unknown color tables, CRC errors, and identity mismatches are still rejected. A boot retry reuses the already prepared read-only table; when a native table write fault occurs, the fault is kept and the write is not retried automatically.

`research/native_boot_recovery_test.py` runs three ARM fixtures: the one missing history recognition fails at the first assertion, the one missing the preparation retry fix fails at a later assertion, and only with both fixes present does it pass. It also simulates one backend load failure and checks the subsequent recovery and retention of the original parameters. `film_worklog_harness.c` covers the previous slot, an interrupted write, non-consecutive generations, a bad CRC, and rejection of unknown bytes.

## Build, install, and acceptance

The full menu command keeps the existing bootstrap, three looks, independent parameters, save dialog, live-view refresh, and curve options, and adds:

```sh
--capture-vignette-kernel .lab/capture-kernel/1794730878828623000 \
--capture-vignette-bridge-proof .lab/vignette-backend-live/1794732271006663000/proof.json \
--capture-vignette-basis .lab/capture-kernel/1794730878828623000
```

Output is `.lab/native-module-vignette-capture/`. Without the real three-level JPEG evidence, `ready_for_staging=false`. The binding simultaneously validates the current source, the same kernel's self-test, the real parameter bridge, the pixel reference, the stock ARM occupancy test, and the boot recovery regression test.

```sh
python3 deploy_fl_vignette.py --build-dir .lab/native-module-vignette-capture
# Use only the actual path newly generated by the previous step; the same package can be executed only once.
python3 deploy_fl_vignette.py --package <newly generated path> --host-identity-check --write-device
```

The upgrade applies only to this camera's accepted r15 halation baseline `a44876fb…`; it is not a general installer for stock camera bodies. The write order is Simplified Chinese, English, module; each has its own backup and transaction, starting only after all pre-images and identities pass, followed on completion by a full readback and a check that the two user configurations are unchanged. The original loader is unchanged.

Cold-boot acceptance must check the entry, the old values of the three looks, positive and negative adjustment in the vignette menu, saving and recovery after reboot, and full-frame JPEG L capture and playback. The read-only tool `research/vignette_resident_read.py` reads the actual module identity, schema 5, the three vignette values, the runtime selection, and `diagnostic=0`, without loading or restarting the kernel module.

## Persistent write result: completed

`.lab/native-fl-releases/update-r16-vignette-21etjldm/` has been executed; the write evidence is `write-1794732914378618000/verified.json`. All three transactions succeeded, the readback hashes of the complete new files match, the old files and logs have been retained, `/usr` has been restored to read-only, and the two user configurations are byte-for-byte identical to before the write. This package must not be executed again.

| File | Bytes | SHA-256 |
|---|---:|---|
| a7fl.so | 120468 | `9fcaf13e5bcc5914d5721d797f16c3b059dc6f9b0cb99c94eda7632176306fe8` |
| string_simplifiedchinese.uxc | 350388 | `99c3292522faeb0bcd6e8ede63cc2da41baf54ff572901273007fbc2eef9d611` |
| string_english.uxc | 393104 | `4e797657592371db1eb1912e73e9c928ac7dbbe93df0d711b26ce5c86f6f47d0` |

The embedded kernel module SHA-256 is `69213b30f04f6a9d97ae92cbc3d1b4e9da8c24a6192d84b1dc8435e468ca6277`, the same as for the three-level real shots. The cold-boot read-only inspector `.lab/native-inspect-vignette-r16/` has passed 2,155 ARM checks, and the decoding of old schema 4 values and the default vignette of 0 have been checked.

```sh
python3 research/vignette_resident_read.py \
  --binding .lab/native-fl-releases/update-r16-vignette-21etjldm/16 \
  --probe .lab/native-inspect-vignette-r16 \
  --kernel .lab/capture-kernel/1794730878828623000 --live
```

## Cold-boot acceptance passed

The user confirmed that the entry and the three FL looks are normal, the positive and negative vignette effects are normal, and +9 was retained after a reboot; afterwards the user deliberately set it back to −9 and saved. Read-only check evidence `.lab/vignette-resident-read/1794733214834355000/acceptance-final.json`:

- The installed module has the same hash as the r16 readback, the status is `resident-ready`, the menu is installed, `last_error=0`, `fault=0`.
- The same kernel module started normally, `diagnostic=0`, post-capture processing succeeded 2 times and failed 0 times; the last processed strength was −9.
- The latest configuration is schema 5, generation 55, FL3: grain 0, halation 0, vignette −9, consistent with the current runtime and atomic selection values. The other slot, generation 54, has a vignette of +9, consistent with the order in which the user first verified +9 and then changed back to −9.
- This check was read-only; it did not change parameters on the user's behalf, reload the kernel module, or flash again. Retention of +9 across reboot was confirmed by the user on the camera; the previous saved record of that value has also been read back.

r16 is now the baseline for subsequent upgrades on this camera. The scope remains full-frame 3:2 JPEG L; acceptance has not been extended to live view, RAW, or other geometries. The public release stays at v0.01, distinguished from old packages by r16-vignette in the manifest and the module hash.
