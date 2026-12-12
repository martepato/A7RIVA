# Recipes: SD import and standalone looks

**For the currently accepted features and operations, the [full package notes](custom-look-release.md) are authoritative.** Added looks use `A7FL-LOOK/1`; the text below includes the early six-look parameter overwrite tool and historical research records, and does not mean the current same-level entry still uses the old PATCH format.

The recipe JSON stores only the current look and the 96 control values of FL through FL6 (16 per look), with no camera body identity, firmware content, photos, or save generation. It can be shared or edited by hand; whether the same recipe produces the same colors on another model depends on that model's color tables and image processing. A7C is not wired up yet.

`tools/look_recipes.py` uses two schema 6 settings snapshots from the A7 III 4.04 six-look version to generate an offline candidate and a menu diff. Importing to the real camera uses the separate command below; it does not require reflashing firmware and does not copy the candidate file directly.

Commands are run in the repository root; `snapshot` points to the two configuration files exported by the most recent read-only tool run, and `build` is the corresponding six-look build directory. The default stock data directory is `.lab/native-fl-01`; use `--bundle` for other locations. Export needs only Python; import preparation additionally needs a C compiler and the matching local build; preview additionally needs Pillow and fonts.

```sh
snapshot=/path/to/settings-snapshot
build=.lab/native-module-six-auto-size
python3 tools/look_recipes.py export \
  --slots "$snapshot/preference-0.bin" "$snapshot/preference-1.bin" \
  --out looks.json

# After editing looks.json, generate the color chart and the import diff.
python3 tools/look_recipes.py preview --recipe looks.json \
  --build "$build" --out looks.png
python3 tools/look_recipes.py import --recipe looks.json --build "$build" \
  --slots "$snapshot/preference-0.bin" "$snapshot/preference-1.bin" \
  --out import-trial
```

The preview uses the same color table generation code as the camera to show the first five color adjustments and the five-point curve. The color chart uses an approximate display model and does not include grain, halation, or vignette. Import rejects duplicate fields, missing items, unknown fields, and out-of-range values; it generates `candidate.cfg` only after checking the original camera configuration and the color table CRC. `plan.json` lists the changed looks, parameters, and target values, and also records the hash of the old configuration the candidate corresponds to.

The first trial exported the six sets of settings from a real-camera backup, modified FL6's color, curve, and three post-capture parameters, and then regenerated the candidate. The native configuration decoder confirmed that all 96 control values were correct and that the other five sets kept their original values.

## Importing to the A7 III

Applies to an ILCE-7M3 4.04 that already has the v0.01 L/M/S six-look module installed. Requires the existing UTM USB experiment environment, an ARM toolchain, the local build of that module, the deployment binding, and the read-only inspector. First save or cancel any currently unsaved Creative Look changes on the camera body, then assign the camera to UTM in mass storage mode.

```sh
python3 tools/import_look_device.py --recipe looks.json \
  --build "$build" --binding /path/to/binding/18 \
  --probe .lab/native-inspect-auto-size
```

By default it only runs the preflight, printing the changed looks and `ready`. Once the saved configuration and the current running state match and you have confirmed the recipe is what you want to import, use the same command with `--write` added. The tool makes a complete backup of the two settings slots and the two work records on this machine, then updates the older settings slot using the same writer as the camera body's own save function. It checks the four pre-images, keeps the currently saved slot, and fully reads back the new slot and the remaining records. If it fails, examine the evidence before deciding what to do; do not repeat the write.

To import only one item, add `--only FL6.grain` (using FL6 grain as the example). The tool uses the saved settings read from the camera body in this run as the base, replaces only the specified value, and keeps the currently saved look and the remaining settings.

Seeing `IMPORT_VERIFIED_REBOOT_REQUIRED` means the settings file was written and read back identically. Do not continue editing or saving Creative Look before restarting. After powering off and on again, enter the menu and check the imported values; cold-boot loading still needs to be verified separately. If the menu values do not match, do not save or rewrite again yet; rerun the read-only preflight and compare the two settings slots, the running generation, and the menu values. `IMPORT_SAVED_VALUES_MATCH` only means the values in the current settings file match the recipe; it does not mean live view, the menu, or the capture side has loaded them. Preflights and backups are stored in `.lab/recipe-device-import/`.

### SD card import prototype

Supplementary interface acceptance: `.lab/sd-fsys-probe/1794815389677695000`.
The end of directory for the three drive letters returns 2; after reading 25 bytes and then one more byte,
EOF is 1 and the PrFILE error code is 8 (normal EOF), and close returns 0.
External Fsys drive letters change across reconnects, and cannot be used directly as pf2's internal drive letter.
The device owning the directory is obtained through the stock `GetDriveInfoFromFindInfo`, and then, following the stock
`fsys_CreatePathInfo`, the internal drive letter at offset 10 of the device record is used; the test file read succeeded.
Later menus must keep the device that the selected item belongs to, and must not call pf2 directly with the displayed drive letter.
The generic read module has been wired to this mapping; the device mapping and file contents are rechecked before confirmation.

On-camera card read evidence (2026-11-16): `.lab/sd-fsys-probe/1794815080545852000`.
Stock Fsys root directory enumeration confirmed that drive B contains `FL6-grain-1.a7look`,
which was then read and closed using the loaded library's `pf2_fopen("B:/FL6-grain-1.a7look","rb")`,
`pf2_fread(buffer,1,25,file)`, and `pf2_fclose(file)`,
returning a read count of 25 and a close result of 0, with contents byte-for-byte identical to the test recipe.
This proves that stock long-file-name reading works under a maintenance connection; it does not yet mean that the locks,
context, and repeated import in the normal shooting mode menu thread have been verified. Production reading must establish the corresponding context after the card is selected,
must not hard-code drive B, and must not substitute the test's fixed 25-byte read for a bounded complete read.
The file list excludes Mac-generated `._` metadata files.

Current target format: any file name in the card root directory with the suffix `.a7look` (case-insensitive).
The menu should list the matching files and let the user choose and confirm the change. A file overrides only the parameters it lists;
unlisted parameters and the current look keep their original values. For example `recipes/FL6-grain-1.a7look`
specifies only `FL6.grain=1`. The first line of the format is `A7FL-PATCH/1`, followed by
`look.field=integer` lines; unknown fields, duplicate items, and out-of-range values are rejected.
`tools/sd_look_recipes.py` implements listing, parsing, and merging on the computer side;
the camera body C parser and dynamic file selection are wired up, listing at most 32 recipes, each file no larger than 16 KiB.
Only the root directory of mounted drives is scanned; the file name suffix is case-insensitive.

2026-11-16: the existing USB single-item import has passed full power-loss acceptance. After removing the battery the user confirmed
that FL6 grain shows 1; readback shows running generation 70, the kernel running for about 58 seconds, and running and saved values both matching.
Compared item by item with before the import, only FL6 grain changed 0→1, and the other 95 items are unchanged.
Evidence `.lab/auto-size-resident-read/1794813644523737000/auto-size-status.json`.
Earlier, when 0 was displayed, the running generation was still 69 and the kernel had been running for about 78 minutes, so it cannot be regarded as a cold-boot failure.
The power-loss acceptance above belongs to USB import and does not mean the SD menu has been accepted on the real camera.

The current SD candidate adds "Import from SD card" on page 4 of "Creative Look".
The dialog shows the actual file name including the drive letter; choose with left/right, confirm the selected file, and then confirm the import;
on success it shows "Complete". Canceling with MENU does not write settings. Before confirmation the file is reread and the contents and settings generation are checked,
and card read errors, unknown fields, duplicate fields, out-of-range values, and unsaved current modifications are rejected.
The in-camera save transaction is reused, keeping the current look and unspecified parameters unchanged.

`research/native_sd_integration_test.py` builds and runs ARM QEMU:
real stock node/key instructions combined with a simulated file system, covering dynamic file names, selection, confirmation,
cancel, read failure, the file changing before confirmation, and FL6 grain=1 changing only the specified field;
the six-look, curve, and post-capture parameter regressions and startup recovery of an existing configuration pass.
This is still an offline test; normal shooting mode and physical power-loss acceptance are recorded separately.
`research/native_fl_sd_strings.py` appends four Chinese and English resources, entry ID 0x0204fdb5;
the stock ARM resource parser check of 91,289 items passes. The remaining old entries are unchanged.

The install entry point is `deploy_sd_import.py`, used only for trial installation of the candidate that matches the current pre-image,
and it does not automatically retry existing logs; it first appends the two resources and finally replaces the module, keeping a separate backup for each file,
performing a complete readback, and comparing the bytes of the configuration slots and work records before and after installation.
Candidate package `.lab/native-fl-releases/update-v001-sd-import-zgow4zto`.
The user has explicitly agreed to install the candidate first and then perform in-camera menu verification.
At present this candidate must not be described as an official version that has passed normal shooting mode acceptance.

Historical maintenance mode mount records show only the internal flash and temporary file systems, with no SD card.
The card path therefore cannot be specified from them; evidence of memory card access in normal shooting mode is still needed,
and the Alpine virtual machine's mount table cannot be used in place of the camera body's mount table.

The stock 4.04 update script `udtrbody.bin_unpacked/bin/startupdate.sh` explicitly first mounts
`/dev/nflasha1` at `/mnt`, then copies dat2/dat3 as model and region data;
therefore `/mnt/dat2` and `/mnt/dat3` are ruled out and cannot be used as the SD card directory.
`PplFileOpen` (0xd6ab8) in `libmintx.so` calls libc open directly,
and `PplFileRead` (0xd6b42) calls read directly; they are not confirmed memory-card-specific interfaces.
The SD card detection and file management logs in `libmpr.so` are still only leads.

Further, the stock camera profile card-reading call chain was found: in `libInfraCameraProfile.so`,
`DataBaseCameraProfile::CacheProfileData` calls
`Fsys_Open(path, &handle, 1)` at 0x800c, calls
`Fsys_Read(handle, buffer, length, &handle)` at 0x804e (whether the fourth register is a valid
argument still needs to be checked against the called function), and calls `Fsys_Close(handle)` at 0x8086.
These interfaces are exported by `libInfraFsys.so`; the drive letter query is `Fsys_GetDriveLetter`,
which internally uses a device lock and a device-to-drive-letter mapping. The stock Fsys route should therefore be verified,
and POSIX mount paths can no longer be treated as the prerequisite for reading the card. These candidate interfaces have not yet been called on the real camera,
and the device ID, read return values, and calling-thread requirements during normal shooting have not yet been confirmed.
`AvbbcFileReader` is also used for system sounds, so its existence cannot prove that the memory card is accessible.
These strings must not be directly bound as a verified SD path.

2026-11-16 candidate installation complete: `write-1794816564912805000/verified.json`
records that the three target files and the old file backups were fully read back identically; the four configurations are unchanged and /usr is read-only.
The user has been asked to complete in-camera selection, confirmation, saving, and two complete power-loss verifications; no result has been received yet.
Before the import FL6 grain was already 1, so it should be checked whether generation 70 increases because of the in-camera import,
and the remaining parameters compared item by item; displaying 1 alone cannot prove that this round's import was executed.

2026-11-16 normal mode acceptance complete: the user confirmed that the file is selectable, that confirming the import shows Complete,
and that after removing the battery again FL6 grain is still 1. Read-only evidence
`.lab/sd-import-acceptance/1794816787209226000/acceptance.json`:
saved generation 70→72, running and saved both 72, mode6, no unsaved modifications or faults,
kernel uptime about 135 seconds. The three file hashes match, and all 96 parameters are identical to before installation.
This was a same-value import (it was already 1), not a test of the value changing from 0 to 1;
the generation advance and the user's feedback on in-camera operation together prove that the save flow was exercised; the exact number of operations is not inferred.
The read-only review tool `research/sd_import_acceptance.py` does not write settings or firmware.

### Next stage: import as an added standalone look (not yet installed on the camera)

The user explicitly corrected the goal: the entry goes one level above "Creative Look", and importing adds a standalone look;
overwriting the parameters of FL1-FL6 can no longer be passed off as adding one. The existing accepted SD import is only a parameter patch.

`tools/custom_look_recipes.py` adds a host prototype of the standalone format `A7FL-LOOK/1`:
a stable recipe ID, a custom display name, a base color look, and a complete set of 16 independent parameters.
Import assigns independent numbers starting from 7, duplicate IDs are explicitly rejected, and nothing is implicitly overwritten; the recipe library
is content-validated and can be restored after serialization. The prototype provisionally sets an upper limit of 16 extension items, which is not an on-camera capacity conclusion.
The old `A7FL-PATCH/1` is not accepted as an added recipe. The host regression tests have passed.

An added look references one of the existing six color bases and carries an independent name and 16 parameters; it does not include a custom LUT.
The original schema6 six-look configuration is still kept in A7FL0/1.CFG; the added library separately uses
the dual slots `/setting/A7CU0.CFG` and `A7CU1.CFG`, containing the selected number and the save generation.
Duplicate recipe IDs are refused rather than overwritten. Import does not automatically switch the current look; after selecting an added look it needs to be saved.
When there are unsaved modifications, save or cancel first; modifications cannot be implicitly discarded before importing.

2026-11-16: the candidate has been integrated and installed, and is awaiting normal shooting mode acceptance:

- The same-level "Import from SD card" action is wired into the stock menu; any file name, `.a7look` suffix.
- After importing `A7FL-LOOK/1`, a stock selection node is appended, with independent numbers starting from 7; the old
  `A7FL-PATCH/1` parameter patch is not imported as an added look.
- Dynamic UTF-8 names are drawn through the stock `GEN_Label::setTextDirect`, restricted to the module's own menu
  controls and the added resource numbers; the resource identity is kept for later refreshes.
- Production `model_write` / `film_change` use the new look's independent working copy and call the existing
  live view/CAP color generation and the grain, halation, and vignette adapters, without borrowing the original FL6 save slot.
- `commit_checked` saves the new look and the selected state to the independent dual slots; at startup the original six-look
  configuration is restored first, then the standalone looks. Returning to an original FL restores the original parameters.
- The independent storage validates regular file, size, CRC, complete pre-image, and post-write readback, and fsyncs the file and the new directory entry.
  When one slot is corrupted, the other slot is recovered read-only, and automatically overwriting the corrupted slot is refused.

Test entry point `research/native_custom_integration_test.py`: stock ARM node selection,
same-level import → confirm → append → independent selection → actual color function → independent save, and cold-boot recovery;
the bytes of the original six-look configuration are unchanged. In the stock dialog lifecycle test and the dynamic text test, the controls and drawing still
depend on models and cannot replace camera LCD acceptance. `custom_look_posix_test.c` tests, on real temporary
files on this machine, writes, pre-images, fsync failure, symbolic links, and rejection of overlong files.

Candidate module SHA-256 `fc25a8f9f430c01f1f8c6f130ebf1d603d815c8041401712bec6ec1697c447e2`,
149344 bytes. Install package `.lab/native-fl-releases/update-v001-custom-looks-gw1l8spw`;
`write-1794819564533584000/verified.json` records that the complete readback of the three files passed, the bytes of the original six-look configuration
and work records are unchanged, /usr was restored to read-only, and view and WBI are unchanged. Replaying this package is prohibited.

The test file in the card root directory is `Portrait-grain-1.a7look`, display name "Portrait Grain 1" (`人像颗粒 1`); it copies the 16 parameters of FL6
from before installation and specifies grain=1 (the original FL6 was already 1); this value is not used to prove that a 0→1 change occurred.
What should be checked is that a standalone option was really added, the save generation, the selected number after power loss, and that the original six-look records are unchanged.
Normal live view/JPEG and the actual Chinese name still require joint acceptance through the user's cold-boot trial and read-only readback.

2026-11-16 on-camera anomaly and fix: with the first standalone look candidate fc25a8f9, the whole camera restarted when the user entered
Creative Look, and it did not pass acceptance. Readback shows the original six-look configuration unchanged and the new library not yet existing.
The original dynamic text implementation traversed low-level child controls and wrongly used the PAS_LabelCustom type cast
to handle heterogeneous nodes; it was changed to access only the verified embedded GEN_Label within the seven rows of the stock category menu.
This is a confirmed implementation error; because no crash stack was preserved after the restart, it is not claimed to be the only cause of the fault.
The new regression test forbids calling the heterogeneous tree traversal and checks the in-row text offset and isolation from the original menu, and the complete
import/color/save/cold-boot regression passes. The fixed module 87e8f719 (149632 bytes) has been installed
and fully read back, and is awaiting the user's re-verification. The independent library, six-look configuration, and work records are not modified.

2026-11-16 added delete and dropdown name candidate: module 2e13c731, 153104 bytes, installed and
read back identically, awaiting on-camera acceptance. The text rows of the stock popup differ from the main rows of the category menu, so a targeted name update
for the six GEN_Labels of the embedded popup was added, and heterogeneous control traversal continues to be forbidden.

In "Creative Look", select an added look and choose "Delete" on page 4; the confirmation page shows the exact name.
Cancel keeps the original state; Confirm deletes that look and its unsaved adjustments and returns to the original built-in look.
The Delete row is unavailable for the built-in FL-FL6; the .a7look file on the SD is kept and can be imported again.
The independent library's save generation increments, and the remaining custom list is kept in order; internal position numbers are compacted,
and recipe string IDs are unchanged. The host and stock ARM integration tests cover cancel, confirm, preservation of the original six looks,
cold boot after deletion, consecutive deletions, and re-import. Normal mode behavior still needs user feedback.

## Latest on-camera status of the dropdown name fix

**2026-11-16 latest installation: dropdown text setter callback fix, awaiting cold-boot name acceptance.** The previous version's delete has been confirmed by the user, and `.lab/custom-delete-acceptance/1794821408695896000/acceptance.json` read-only check: independent library generation4/count0/active0, the original six looks' generation72 unchanged, running normally; but the user still reports the dropdown placeholder name, so the previous name fix cannot be claimed effective. This version performs an exact pre-image check of the stock GEN_Label::setText data vtable slot and hooks in a callback, first running the stock setter and then using the recipe name only for already existing custom resource numbers; it covers the path where the dropdown independently resets text, and keeps the original delete function. Offline NATIVE_POPUP_TEXT_DISPATCH_PASSED, the import/delete/cold-boot chain, and the 47796-item updater core check pass; this is not yet actual display acceptance.

Package `.lab/native-fl-releases/update-v001-custom-text-0xpff8wf` has been executed; evidence `.lab/native-fl-releases/update-v001-custom-text-0xpff8wf/write-1794821851625217000/verified.json` and `catalog-preserved.json`. Module `a820f62cbea336e16b945f95278ed760a1b0190ca97e6576e23113ac2991cdf9` (153424 bytes), complete readback identical, the four original settings and the two independent library slots unchanged, language/view/WBI unchanged, /usr read-only. Replaying the package is prohibited. The first preflight stopped because /usr had only 117KB left, and the replacement payload was not sent; the old crashing candidate `.a7fl-fc25a8f9.orig` was fully archived to `.lab/custom-failed-backup-archive/1794821829570873000`, and only that in-camera copy was removed after hash verification, with the current and most recent backups kept. The normal preflight and write then passed. Next step: cold boot, re-import Portrait-grain-1.a7look from the SD, then check the dropdown name and scrolling back; repeating the delete acceptance is no longer required.


## Selected value name fix

**2026-11-16 latest installation: selected value name fix, awaiting cold-boot acceptance.** The user confirmed that the previous version's dropdown name is correct, but after selection the custom placeholder name is still shown. The direct import slot for GEN_Label::setText and the import slot for setVariantInfo in viewUnified2 were additionally hooked, with strict checking of the pointer pre-images, executing the stock function first and restoring the recipe name only for the current custom resource number; the dropdown vtable callback and delete function are kept. Offline NATIVE_SELECTED_TEXT_DISPATCH_PASSED covers the selected value, formatted overwrite, and switching back to a built-in item; the dropdown/import/delete/save/startup regressions pass, and the 49683-item updater core check passes. It has not yet been proven that the selected name is fixed on the real camera.

Package `.lab/native-fl-releases/update-v001-custom-selected-hfjp6yjd` has been executed; evidence `.lab/native-fl-releases/update-v001-custom-selected-hfjp6yjd/write-1794822281280608000/verified.json`, `catalog-preserved.json`; new module `b3d387dfb2dbfa3d58adbcb5bcc8a07df4bb80339c74fbf2ed38bdeb47c31fe3` (153740 bytes), complete readback identical, the four original settings and the two independent libraries unchanged, view/WBI/language unchanged, /usr restored to read-only. Replay is prohibited. To make room, the earlier backup `.a7fl-87e8f719.orig` was fully archived and verified to `.lab/custom-old-backup-archive/1794822262331409000` before being removed from the camera body; the current pre-image a820f62c and the previous 2e13c731 rollback copy are kept. Awaiting the user's acceptance after cold boot: select Portrait Grain 1, collapse the list, switch back to FL and select it again, save, and restart. The read-only post-check tool `research/custom_selected_acceptance.py` requires that the user has selected the new item and saved.


## Name fix acceptance

**2026-11-16 the name fix has been accepted.** The user confirmed that the correct name is shown both in the dropdown and after selection, and that restart works; the delete function had also been accepted earlier. Read-only evidence `.lab/custom-look-incident/1794822522384389000/name-acceptance.json`: the current module b3d387dfb2dbfa3d58adbcb5bcc8a07df4bb80339c74fbf2ed38bdeb47c31fe3 loads normally, fault0/last_error0, and the original six looks' dual slots are byte-for-byte identical to before installation; independent library generation7/count1, with the name "Portrait Grain 1" and all recipe parameters preserved. Saved active0, running dirty1; the user has explicitly confirmed switching again after the test or not saving the selected state, which is expected operation, so it is not treated as a recovery defect, nor is it claimed that the currently saved selected item is the custom one. Settings were not modified during the read-only process. The initial post-check script wrongly rejected a legitimate empty old slot, which has been fixed; its active7-specific test condition is not met in this round, so the final acceptance is recorded separately according to the user's actual state, and that condition was not bypassed or faked. This round's changes have not been committed or published.

## Original six-look delete candidate (unpublished)

**2026-11-16 latest installation: candidate allowing the original FL-FL6 to be deleted, awaiting on-camera acceptance.** The user asked that the original six looks also support deletion, and that the old test recipes on the SD be cleaned up and six files be put there for manual import. `.lab/native-fl-releases/update-v001-builtin-delete-det1551f` has been installed, with complete write readback `.lab/native-fl-releases/update-v001-builtin-delete-det1551f/write-1794823873424896000/verified.json`, `catalog-preserved.json`; module `a6545d1306c78872b2b28acecb3640d139cd6919a5818e5aa3de4ecb4870e927` (155148 bytes), the original four settings and the independent library byte-for-byte unchanged at installation, view/WBI/language unchanged, /usr read-only. No look was deleted automatically. Replaying the package is prohibited.

Deleting an original look uses the independent library's hidden_builtin bitmap to remove its menu item, keeping the base color algorithm and the original bank parameters to support re-import from SD; deleting the current item immediately switches to Off, and deleted items continue to be filtered after restart. Stable internal numbers are separated from visible indexes, so name/capture selection does not shift as the list shortens. The original A7CU schema1 is read compatibly; the first deletion of a built-in item writes a same-length 2848-byte schema2 (count in the low 8 bits, hidden_builtin in six high bits), which old modules do not support, so do not roll back directly without handling the configuration. Offline real ARM menu delete/re-import/compaction at two positions, cold-boot recovery, importing recipes after all six looks are deleted, and failure paths pass, and the 51570-item updater core check passes. In-camera deletion of the original FL looks has not yet actually been accepted.

FL.a7look and FL2.a7look through FL6.a7look have been written to the root directory of the 120.6GB SD card, taken from the actual parameters of the six looks at generation72 before installation (not reset defaults). The local `.lab/sd-six-look-export/export-manifest.json` records the hashes. The two old test files FL6-grain-1.a7look and Portrait-grain-1.a7look and the corresponding AppleDouble metadata were removed after a complete backup in `.lab/sd-recipe-cleanup/1794823525354038000`; photos were not touched. The six new files have been read back and verified and the card safely ejected, and the user has reconnected UTM. The `._FL*.a7look` files automatically generated by the Mac are explicitly filtered by the original parser. The user intends to import them personally; this is not done on their behalf. Before installation the older 2e13c731 copy was archived, verified, and removed from the camera body to make room, evidence `.lab/custom-old-backup-archive/1794823847948598000`; the b3d387df and a820f62c rollback copies are still there. This candidate has not been committed and the public v0.01 has not been updated.

## Live list and consecutive selection fix (unpublished)

**2026-11-16 latest installation: fix for the live list on import and consecutive selection, awaiting user acceptance.** The original deletable candidate a6545d13 failed acceptance: the user reported that after import a restart was needed to see the item, and that after import no other item could be selected. Read-only `.lab/custom-look-incident/1794824196048816000` confirmed running with no fault, dirty1; independent library schema2/gen12/count2/hidden6 (original FL2 and FL3 deleted), with imported FL2 and FL3 present. That candidate must not be published as an accepted version.

The current candidate tracks the stock mode node copies and, when the list changes, replaces their independent pointer arrays and synchronizes the count and selected position; the stock clone only shallow-copies child pointers, so when destroying the old array the borrowed embedded nodes are removed to avoid clearing the template's parent relationship, and destruction unregisters the registration. The condition that a save was required before switching is removed; unsaved custom parameters are kept in the working library, and saving after returning to a built-in look also commits the working library; the built-in working parameters are kept before switching into a custom look. The real ARM test adds a pre-opened list copy going through import/delete/re-import, destruction, and consecutive unsaved switching, NATIVE_LIVE_CLONE_SELECTION_PASSED; the cold-boot, capture source table, and original menu tree regressions pass. This is not on-camera acceptance.

`.lab/native-fl-releases/update-v001-live-list-zp6tdr0i` has been executed; evidence `.lab/native-fl-releases/update-v001-live-list-zp6tdr0i/write-1794824541467165000/verified.json` and `catalog-preserved.json`. New module `30474345352eaed6b1feb8f33e389278febaeb6c3fc493dc2355ab560ca591a4` (155840 bytes), complete readback passed, the bytes of the four original configurations and the two independent libraries unchanged, view/WBI/language unchanged, /usr read-only. Replay is prohibited. The earlier a820f62c copy was archived in `.lab/custom-old-backup-archive/1794824518165258000` and then removed from the camera body to make room; the current pre-image a6545d13 and the b3d387df backup are kept. Awaiting, after cold boot, first consecutive selection of FL/imported FL2/FL3, then importing FL4.a7look from the card to check that it is immediately visible and switchable without a restart. User recipes or parameters are not cleared without authorization. Not yet committed or published.

## Live list on-camera acceptance

**2026-11-16 the live list and consecutive switching fix has received on-camera acceptance.** The user confirmed that items appear immediately after import and that consecutive switching works. Read-only `.lab/custom-look-incident/1794824744407403000/live-list-acceptance.json`: module 30474345 loads normally, fault0/last_error0; independent library schema2/gen14/count3, with the FL2, FL3, and FL4 standalone recipes saved; hidden_builtin=14, corresponding to the original FL2/3/4 having been removed. The original six looks' A7FL dual slots are byte-for-byte identical to before this installation. Currently running base4, dirty1, saved active0, so only the persistence of the recipe contents and the deletion bitmap is confirmed, and it is not claimed that the last selected item has been saved; there is no need to force extra user operations for the UI acceptance. This round did not write to the camera and only read records; not yet committed and v0.01 not overwritten, and the public package is still the 0eab97e version.
