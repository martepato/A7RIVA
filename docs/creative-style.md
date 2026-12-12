# "Retro Wardrobe" Creative Style experiment

Follow-up work on 2026-11-11: [RW icon fix and verification](style-icons.md), [research on in-camera color interfaces for the FL direction](color-interface.md). The text below keeps the build and acceptance records for v3 and earlier versions; the fourth-version left-side icon fix uses `creative-verify-icons-belt`, the third version uses `creative-verify-icons-display`, the second version uses `creative-verify-icons-list`, and the first version uses `creative-verify-icons`. The command must match the version actually installed.

**Status: v3 has completed flashing, power-off restart, on-screen acceptance, and USB readback.** v2 had verified the entry and parameter persistence, but the user later found that the Fn name still showed the base style and that re-entering did not position on the added item. The current acceptance command is now `a7m3.py creative-verify-identity`; `a7m3.py flash` still writes only the title patch.

## Streamlined day-to-day workflow

This work uses stock 4.04 and this machine's partition backup as the base, compiles a small ARM patch, modifies resources, and then generates a partition diff. Firmware unpacking, the initial backup, locating the original functions, and USB/UTM configuration are one-time preparation and can be reused for the same camera body and firmware version.

**Change the patch → compile and run QEMU component tests → generate the image and restore data → write test and file system check → on-camera write, restart, readback.**

| Step | Current implementation | Pass condition |
| --- | --- | --- |
| Modify display and positioning | `research/menu_identity.S`, `research/menu_identity.py` | The Neutral recipe in slot 3 is identified as the added item; other slots keep their original names |
| Compile and test the stock calling interface | `research/menu_identity.py` | `QEMU_IDENTITY_PASSED`, 418 cursor paths, 91 Fn name paths |
| Generate the image and sector before/after data | `research/build_creative_identity.py` | Generates a manifest, image, and restore data bound to the prerequisite image |
| Verify write, restore, and file structure | `research/creative_identity_test.py`, `research/check_creative_image.py` | QEMU write/rollback passes; ext2 and exported file hashes match |
| Acceptance after restart | `a7m3.py creative-verify-identity` | The four files, running code, name attribute, and recipe match; on-screen name/positioning/switching acceptance passes |

The firmware, kernel, and runtime library paths for the build scripts are in the full commands further below. QEMU checks the changed code and the write logic; the actual screen display and shooting results are still confirmed on the camera body.

Once this v3 is installed, there is no need to rebuild just to check status. Reusing this machine's environment variables and with the camera attached to UTM, run in the repository directory:

```sh
# Quickly read the sectors touched by this fix; a report of preimage=2 means they match v3.
python a7m3.py creative-read-identity

# Before the full check, open Creative Style on the camera and select "Retro Wardrobe", then reconnect USB/UTM.
python a7m3.py creative-verify-identity
```

The quick read covers only the target sectors of the fix package; the full check also reads the four files, running memory, and saved parameters. Documentation-only changes do not need the hardware tests rerun; when changing patch code, resources, or the recipe, rebuild the affected artifacts and regenerate the verification records.

**Two constraints for developing the next version:** `recipes/retro-wardrobe.json` is currently used for the recipe description and the standalone UI model; the native code and its tests still have fixed parameters, so changing only the JSON does not change the on-camera recipe. The existing `build_creative_identity.py` / `creative-identity` is fixed to v2 → v3; after v3 is installed, the next version should generate a new incremental package using the verified v3 image as the prerequisite state, and update the acceptance parameters accordingly. Do not keep reapplying the old package. The name is also currently controlled by the build code and the existing Chinese resource, and has not yet been unified as configuration-driven.

## v3: selected name and positioning on re-entry

The added entry in v2 could apply the recipe, but what it saved was the stock "Neutral + Style Box 3". The stock reverse conversion restores the old sub-item; the Fn main page obtains the name through a separate attribute table in `CautionConfig.so`, so the Chinese name of the added entry does not automatically propagate to Fn.

v3 adds the following fixes on top of the verified v2:

- `0x005bb18e` (remembered selection) and `0x005bb9de` (re-entry) in `viewUnified2.so` call a new helper function. With base value 3 and Style Box 3, it positions on the added item 98 under root 97; all other inputs use the original function. The initialization loop for the six Style Boxes keeps the original function.
- The helper function is 28 bytes in total and is placed in the NOP region `0x005b9a60` already freed by v2. The v2 entry installation and parameter handling are kept.
- The `CreativeStyleCNeutralBox_3` name attribute in `CautionConfig.so` is changed from `0x0204e08d` to the already existing `0x0204ed84`, i.e. "Retro Wardrobe" (`复古衣橱`). The Neutral names of the other Style Boxes are kept.

**The identification method is "slot 3 + Neutral"; there is no additional style identity field.** Manually selecting Neutral in slot 3 also shows this name; adjusting parameters such as contrast in this slot does not cancel the name. The other stock base styles and slots can still be selected. The current custom Chinese resource supports Simplified Chinese only.

The component test executes the original reverse mapping, the Fn number conversion, and the Fn node selection machine code. UI storage and node virtual functions use test doubles; this can check code routing and name resolution, but cannot replace actual on-screen acceptance. The write payload additionally verifies rejection of wrong prerequisite content, rejection of repeated writes, rollback on failure, recovery from known mixed states, and that untouched sectors are unchanged.

In the repository directory, reusing the configured environment and local firmware files:

```sh
python research/menu_identity.py \
  --usr "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha15_unpacked" \
  --kernel /path/to/vmlinuz-lts \
  --busybox /path/to/alpine-root/bin/busybox \
  --sony-root "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha7_unpacked"
python research/build_creative_identity.py
python research/creative_identity_test.py \
  --kernel /path/to/vmlinuz-lts \
  --busybox /path/to/alpine-root/bin/busybox \
  --sony-root "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha7_unpacked"
python research/check_creative_image.py .lab/creative-v3
# Camera attached to UTM; only applies to the first update while the camera body is still at v2.
python a7m3.py creative-identity --write-device
# Fully power off and restart, accept the UI behavior below, then reconnect USB/UTM.
python a7m3.py creative-verify-identity
```

On-screen acceptance: select "Retro Wardrobe" → exit to Fn and confirm the name → on re-entry it stops directly on that item → switch to "Standard" and confirm the name changes accordingly → finally select the recipe again and check +1, −1, −1. This item cannot be marked as passed merely because write readback succeeded.

On 2026-11-10, after completing a power-off restart, the user confirmed: both the name and the positioning are correct, and switching to Standard also works. `creative-verify-identity` readback then passed: 4 sectors match the target, and the four complete file hashes match; the two running positioning calls, the 28-byte helper function, and the Fn name attribute are loaded; the menu still has 20 items, number 98, and both stock slot 3 and the current parameters are +1, −1, −1. This verification covers the UI and recipe saving, and does not include a comparison of real-shot color results.

v3 changes 31 bytes and 4 sectors relative to v2. Image SHA-256: `d1666d072c6b8852c44b4b3e61a4d0efadc7f56d38c43fb3c30b2578cdd35959`. `viewUnified2.so`: `43c3f773a78be3311a37827bdaf8762b3c1d8203a80b072b4e18e704fcea5923`; `CautionConfig.so`: `be38cd21ffa9e1720cc910af10e3a526ecd4f580a418a56c8c1bd1009bf00567`. The Chinese and English resources are carried over from v2. To restore to v2 use `python a7m3.py creative-restore-identity --write-device`, then after a full power-off use the v2 acceptance command. All images, exact restore data, camera body backups, and stock machine code stay in the ignored directory `.lab/`.

The following keeps the v1/v2 implementation and verification records; the related old-version commands are not suitable for directly overwriting an installed v3.

The goal is to add "Retro Wardrobe" to "Creative Style", keep the existing options, and actually apply and save the following settings on the camera body. The recipe is in [`recipes/retro-wardrobe.json`](../recipes/retro-wardrobe.json). This is an experimental recipe based on Sony's existing adjustment items; there is no real-shot comparison yet, and it does not claim to reproduce any particular Fujifilm film simulation.

| Parameter | Value |
| --- | --- |
| Base style | Neutral |
| Contrast | +1 |
| Saturation | −1 |
| Sharpness | −1 |
| White balance | Daylight, must be set manually on the camera |
| Picture Profile / Picture Effect | Off / Off, must be set manually on the camera |

The on-camera version adds a menu entry named "Retro Wardrobe" and uses the stock third Style Box to save the Neutral style and the three adjustment values. Selecting the added entry applies +1, −1, −1; the third Style Box therefore serves as this recipe's storage slot. No ISP color algorithm, LUT, or new parameter storage slot was added. White balance and the two Off items are shooting prerequisites and are currently not switched automatically by the added entry; the QEMU standalone UI prototype once simulated automatic setting of these three items, which cannot be used to claim that the real camera supports it too.

Sony's description of Creative Style and the six Style Boxes is in the [stock Help Guide](https://helpguide.sony.net/ilc/1720/v1/en/contents/TP0001653152.html). Manually saving a recipe using an existing Style Box is an existing stock feature; it is not the added firmware menu item this experiment requires.

## Running the UI prototype

Reuse the [dependencies of the UI experiment](ui.md), then run:

```sh
export A7M3_FIRMWARE_ROOT="/path/to/firmware.tar_unpacked"
python ui/build.py --retro-wardrobe
python ui/run-ui.py --guest ui/build/retro-wardrobe/a7m3-ui.elf
```

Press `M` to return to live view and `F` to open Fn; move down and then right four times to select "Creative Style", press Enter, move up to jump to the added item, then press Enter again to view the recipe. Confirm only modifies this emulator's in-memory state; Cancel keeps the previous selection. Restarting QEMU resets the state. It has no sensor, ISP, JPEG color transform, or camera body parameter persistence.

The new recipe's confirmation page sets the base style, the three parameters, daylight white balance, and the two Off items in the simulated state. When an old style is selected, the model zeroes the three parameters. When a non-Off Picture Effect or Picture Profile is selected, the model returns the style to Standard; this describes the behavior of the test model and does not represent a verified complete stock state machine.

```sh
python ui/run-ui.py --headless --guest ui/build/retro-wardrobe/a7m3-ui.elf \
  --qmp /tmp/a7-creative.sock --serial /tmp/a7-creative.log
# In another terminal; the test must be run against a freshly started guest.
python ui/verify-creative.py /tmp/a7-creative.sock /tmp/a7-creative.log .lab/creative-shots
```

The automated test covers confirm, cancel, repeated application, simulated parameter values, keeping all 13 old options, reapplication after a Picture Effect conflict, and Chinese and English screenshots. The original 38-page navigation check can still be run independently.

## Component tests of stock code

`research/creative_dispatch.py` extracts a Thumb function with no external calls from the user's local 4.04 libraries and loads the **unmodified machine code** into bare-metal ARM QEMU for execution. The extracted range is `viewUnified2.so` virtual address `0x005b98dc` to `0x005b9b6e`, 658 bytes in total. The script has fixed SHA-256 checks for the two stock libraries; it stops if the input version does not match. Stock bytes, ELF, logs, and reports all stay in the ignored directory `.lab/creative-research/`; the repository does not distribute Sony binaries.

```sh
python research/creative_dispatch.py --usr \
  "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha15_unpacked"
```

Execution results on 2026-11-10:

- Inputs 0–96, 97 paths in total: return values are in 0–13 and output slot values are in 0–6.
- Inputs −1, 97, and 98 all return 14 and do not modify the output slot; the initial slot value in the test is −99.
- Therefore, simply appending a new number and reusing the current conversion function cannot accomplish adding a style. The downstream semantics of the return value 14 have not been verified, and it cannot be treated as a usable fourteenth style based on the number alone.
- This verifies only one UI number conversion function; it is not a stock UI boot test and does not verify the ISP or image output.

Static analysis also located `CmnViewSettingNodeCreativeStyle::_getSubNode()` (`0x0069335c`) in `CautionConfig.so`. It reads setting ID `0x01070316` and then selects among different node arrays. In the existing camera body backup this value is `0x3e`, which by the static branch corresponds to `cmnViewSettingNodesCreativeStyleTypeEmnt`, containing 91 node references. A later read-only check of the running process confirmed: the root node's child pointer and count match this array; the Neutral node is connected to the root node, and the Real node is not yet connected.

The report contains 99 exported CreativeStyle attribute tables and the relocation names of each node array. The numeric keys in the attribute tables, UI numbers, underlying style values, and settings backup IDs must not be mixed up with one another. The appearance of the name `CreativeStyleReal` in the library also cannot be taken to mean there is a hidden style that can be enabled directly.

### Execution test of the stock setter function

`research/creative_setter.py` executes `0x00420d18–0x00420faf` (664 bytes) of `viewUnified2.so` at its original virtual address, keeping its original instructions and parameter ID table. Memory allocation, backup writes, parameter objects, and model requests are all taken over by recording stub functions; QEMU does not connect to the camera. Run command:

```sh
python research/creative_setter.py --usr \
  "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha15_unpacked"
```

38,416 combination tests have passed: internal style numbers −1 to 14, Style Boxes 0 to 6, and each of the three adjustment values from −3 to +3. Numbers 0–11 and 13 are accepted paths; 12, −1, and 14 are rejected. The test checks the fields and byte values of the save request, and the parameter list sent to `@M00B`, command 38. Model parameters 383, 386, 389, and 392 carry the base style, contrast, saturation, and sharpness respectively; the original function also adds parameter 383 a second time, and the test keeps this original behavior.

Neutral corresponds to internal number 2 of this function, and the base style value sent is 3. The save path for Style Box 3 contains `0x01070762=2`, `0x0107075e=3`, and the three adjustment fields `0x01070a11`, `0x01070a17`, `0x01070a1d`, corresponding to the differences in this camera body snapshot. This shows the user's current recipe is saved in the stock third Style Box; no additional parameter storage slot was created.

**The test also confirmed: with the return value of the model request stub function set to failure, the original setter function still returns 1.** Therefore the function return value alone cannot be used to claim that the parameters were accepted by the ISP. The tests above verify the call and the save request; they do not verify that the camera body completed the commit, the imaging result, or restoration after restart. This function has not been exposed as a USB write-setting command; the original function itself also has no complete Style Box range protection.

The call chain traced so far is: UI wrapper setter function `0x002d2e74` → `CmnViewProcessDataMgr` (data item 40) → type table entry 45 → setter function `0x00420d18`. The read path corresponds to `0x002d2e00` and `0x004231f4`. These internal addresses apply only to the hash-matched 4.04 libraries and cannot be directly added to the load address of other versions and executed.

## Read-only verification of on-camera settings and the running process

On 2026-11-10, the user manually selected Neutral on the camera body, adjusted the parameters, and reconnected after powering off and on again. Multiple independent BK4 snapshots passed the length and checksum checks; the fields below were finally read. This process did not write these settings over USB, and did not add a new style entry.

| BK4 attribute ID | Stock `libObj.so` registered name | Final value |
| --- | --- | --- |
| `0x01070175` | `COLOR_MODE_TYPE` | `03`, corresponding to selecting Neutral on the camera body this time |
| `0x01070178` | `CONTRAST_LEVEL` | `01`, +1 |
| `0x01070187` | `SATURATION_LEVEL` | `ff`, signed single byte −1 |
| `0x0107018a` | `SHARPNESS_LEVEL` | `ff`, signed single byte −1 |

The stock registration sites are at `0x004ba91e`, `0x004ba93a`, `0x004ba956`, and `0x004ba972` in `libObj.so`, and the adjacent strings give the names above respectively. In the contrast test `02` was read first, and `01` after restoring the recipe; saturation and sharpness changed from `00` to `ff`. The same save also changed other fields, so the four addresses above cannot be treated as the complete style save protocol. The initial snapshot taken without a restart did not reflect the manual adjustments, and later tests explicitly required powering off and on again.

Reusing the environment configuration from the [on-camera operation manual](updater.md):

```sh
python a7m3.py settings-snapshot
python research/settings_diff.py --pmca .lab/Sony-PMCA-RE \
  .lab/settings-snapshots/settings-BEFORE.bin \
  .lab/settings-snapshots/settings-AFTER.bin
```

Each snapshot creates a new file and does not overwrite the initial backup. By default the diff tool outputs only the attribute ID, length, hash, and whether the attribute/reset value changed; `--show-small-values` can locally display changed values of no more than 8 bytes. These results are only parameter candidates, and the tool does not provide a function to automatically write back based on them. Snapshots contain private camera body information and are all saved in the ignored directory.

`settings-runtime-snapshot` also temporarily loads a probe compiled from `a7-runtime-probe.c` into the maintenance process's RAM. It sequentially reads `/proc/self/maps` and `cmdline`, checks ranges against the mapping permissions, and then reads a few known nodes; it only creates a report in the maintenance temporary directory, which is cleaned up after being read back. It does not change nodes, firmware, or settings. `a7m3.py qemu-test` must be completed before running, and the tool verifies that the SHA-256 of the loaded payload matches the test record.

The runtime check confirmed that the maintenance entry is in the `/usr/bin/im.elf` process, and that `libObj.so`, `viewUnified2.so`, and `CautionConfig.so` are all loaded. This result shows that interfaces in the same process can be studied further; it **does not prove** that adding a node or calling the settings service has succeeded.

The probe's QEMU checks include: no dereferencing when the target library is not loaded; reading known markers when a synthetic node library is loaded; and the disk test sectors matching before and after. The synthetic library contains only test integers, and stock libraries are not distributed. The existing backup, wrong-prerequisite-image rejection, write, and restore tests also passed.

The extended probe also reads the menu root object of `viewUnified2.so`, the 19 top-level entries, and two settings service objects, returning 67,044 bytes in total. It first verifies the root object's pointer, count, and number before following pointers; QEMU verifies these checks with an independent synthetic library. The on-camera readback on 2026-11-10 gave `node_status=2`, `view_status=2`; the top-level menu data matches the local stock library (differing only in load relocations), and both service objects have initialized virtual function tables.

This menu root is at library offset `0x00a60c90`, and the entry array is at `0x00a60998`. The root number is **97**; there are already 13 base items and 6 Style Box parent items, and the Style Boxes also have sub-items. Number 97 therefore cannot be used as an added leaf. The numbering order of the static sub-items differs from the internal style order of the conversion function; the complete relationship between menu initialization, cursor positioning, and these numbers has not yet been verified. The probes above are read-only; only the separate experiment below modifies running memory.

## Temporary stock menu entry experiment

`research/menu_ram.py` builds three ARM payloads: install, inspect, and restore. It keeps the existing 19 top-level entries, copies the table in anonymous RAM, and appends an entry numbered **98**; the root number 97 is unchanged. The new item temporarily borrows the already existing title resource `0x0204f7e6`, which on this already modified camera body is displayed as "My Camera/Firmware Experiment" (`我的相机/固件实验`), not yet the final "Retro Wardrobe" name.

The replacement dispatch function keeps the stock return values for inputs 0–96; 98 returns base style value 3 and Style Box 3, and other invalid inputs continue to return 14 without modifying the output slot. This entry references the already configured stock third Style Box; it does not create a new parameter storage slot, and does not directly call the settings service, modify white balance, or write BK4. Whether it can correctly select the recipe through the stock UI must be verified on the camera body.

```sh
python research/menu_ram.py \
  --usr "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha15_unpacked" \
  --kernel /path/to/vmlinuz-lts \
  --busybox /path/to/alpine-root/bin/busybox \
  --sony-root "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha7_unpacked"
# Reuse the UTM and PMCA environment configuration from updater.md:
python a7m3.py menu-ram-install
python a7m3.py menu-ram-inspect
python a7m3.py menu-ram-restore
```

QEMU runs Linux, Sony's locally extracted glibc, and a synthetic menu library laid out at the original addresses; this is not booting the whole camera firmware. The test driver dynamically loads the payload after libc initialization completes. The tests cover missing-library rejection, original code and table verification, appending the entry, preservation of original input behavior, routing of 98, call counts, repeated installation, restore, wrong root object/code rejection, and the test disk being unchanged. Stock machine code and libraries all stay in `.lab/` and are not distributed with the repository. An earlier test that nested `dlopen` inside a preload constructor crashed; it passed after being changed to load from the normal process main function, and that failing version was not uploaded to the camera.

Before upload, the host verifies that the hashes of the payload and the five source files match the QEMU success record. Before installation it also creates a new camera body BK4 snapshot and confirms the nine fields of the current Neutral recipe and the third Style Box; it refuses if they do not match. The payload again checks the camera body load address, the readable/writable ranges, all 19 rows, and the original dispatch machine code. It modifies only the running memory of the code page and the menu root object, and additionally writes a temporary report; it does not open firmware partitions or write settings. Restore reverts the root object and the code; the anonymous allocation is kept until power-off to avoid dangling existing UI pointers. Power-off also clears the whole experiment.

On 2026-11-10 the real camera returned `status=1`, `count=20`, `code_changed=1`, `error=0`, and the nine fields of the original recipe matched. The install payload SHA-256 is `65854c0bf59db72b906f6205ec91284ebb731eb2406400197b50fdacb44ff92b`. The user then confirmed that the temporary entry appeared and that selecting it showed +1, −1, −1; an independent USB check gave call count 19, last number 98, returned style 3, and Style Box 3. This confirms the stock selection path for the added entry; a comparison of real-shot results has not yet been provided.

On-camera verification steps: wait for the access lamp to go out, unplug USB, and keep the camera on; open Creative Style from Fn, look for the temporary title at the end of the list and select it, and check the three adjustment values. Then reconnect USB/UTM and run `menu-ram-inspect` to check whether number 98, returned style 3, and slot 3 were received. Complete this check first, then research the final name, parameter application, and the permanent file patch.

## Permanent patch and flashing

The v2 base implementation uses `research/menu_lazy.S`. The 658-byte space of the original dispatch function is filled with a 388-byte compact dispatch table, menu creation handling, and parameter handling, with the rest filled with Thumb NOPs. The call at `0x005bb266` is changed to first prepare the 20-item menu and then continue with the stock `CmnMenuTableUtil::initMenuData`, fully preserving the call arguments and return path. It executes every time Creative Style is opened; when the added item already exists it does not allocate again. The final version keeps the stock `DT_INIT`, `.init_array`, and ELF load segments.

The selection path adds one jump at `0x005b9fba`: it queries the current menu number, and only for 98 changes the three parameters before the stock setter call to +1, −1, −1; other numbers keep their original values. The Neutral base value and the Style Box are obtained via the dispatch path already verified on the real camera, and the commit still goes through the stock settings service. The Sony glibc/QEMU tests cover 256 dispatch inputs, 34,643 parameter combinations, the original call arguments/return values during menu creation, and repeated opening.

Resource number `0x04ed84` in the Simplified Chinese UXC table was originally unallocated. `research/uxc_strings.py` fills this index slot and appends a 20-byte "Retro Wardrobe" record in the free space of the existing last block. The existing allocated strings, index positions, and table length are all unchanged, and the earlier "My Camera/Firmware Experiment" title is also kept. **The final version adds only the Simplified Chinese name**; the file contents and length of the English resource have been restored to stock values, and no new name was added for other languages.

### Basis for the initialization fix

The first version, `menu_persistent.S`, installed the entry in `DT_INIT`; the 10-sector write readback passed, but the user did not see the new menu after restarting. Diagnosis found: the running dispatch code already matched the new file, the dynamic initialization fields were still at their original values, and the menu table still had 19 items; the English file's read length was also still the old value. The disk file having been updated cannot be treated as the running initialization having executed.

The second version therefore changed to installing the entry at menu creation time and restored the English resource. Relative to the first version it corrects 7 sectors and 174 bytes; the real camera reported `status=1`, `error=0`, `written=7`, `readback_ok=1`. The first-version source and exact image are kept as the basis for experiments and recovery, and are not the currently recommended implementation.

### Build and checks

`research/ext2_patch.py` parses ext2 directories and direct/indirect blocks, replaces only existing file data and the necessary file lengths, and does not allocate or free blocks. The v2 image passes all five checks of `e2fsck -fn`; after exporting the three target files with an independent `debugfs`, the hashes all match the build targets. The file count and number of used blocks are the same as in the prerequisite image.

This project records a two-stage experiment on this machine. The prerequisite image of `build_creative_fix.py` comes from the archived `.lab/creative-v1/` and must match its manifest hash; it cannot be applied directly to arbitrary firmware. After keeping the first-version image and restore payload, the second-version build commands are:

```sh
python research/menu_lazy.py \
  --usr "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha15_unpacked" \
  --kernel /path/to/vmlinuz-lts \
  --busybox /path/to/alpine-root/bin/busybox \
  --sony-root "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha7_unpacked"
python research/build_creative_fix.py
python research/creative_fix_test.py \
  --kernel /path/to/vmlinuz-lts \
  --busybox /path/to/alpine-root/bin/busybox \
  --sony-root "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha7_unpacked"
python research/check_creative_image.py .lab/creative-v2
```

`menu_lazy.py` reuses the original dispatch mapping and the Sony runtime library test startup files generated by the RAM experiment, so `research/menu_ram.py` should be run first as described earlier. Firmware, images, stock machine code, settings, and field reports are all in the ignored directory and are not uploaded to GitHub.

`creative-fix --write-device` accepts only a camera body that has had the first version written and whose running state matches the diagnosis. Before writing it backs up settings and verifies the third Style Box; the payload checks the complete partition capacity, the file system header, and each target sector, and only at the end modifies the menu creation call. If the write or readback fails, it attempts to restore the exact bytes from before this operation. QEMU has verified readback, write, restore, repeated-install rejection, unknown-prerequisite-content rejection, recovery from known mixed states, and rollback after injected failures. Power loss cannot be handled by compensating code; power and the connection must still be maintained during the write.

It is currently the second version already, so the day-to-day check only needs:

```sh
python a7m3.py creative-read-fix
python a7m3.py creative-verify-fix
```

To completely undo Creative Style and restore to the state containing only the old title modification, keep USB connected and run the following two steps in order, and power off and restart only after all readbacks succeed:

```sh
python a7m3.py creative-restore-fix --write-device
python a7m3.py creative-restore --write-device
```

The first step restores to the first version; only the second step restores to before the Creative Style experiment. The restore path has been verified in QEMU; this time the feature the user had just installed was not removed in order to test the restore.

### Final on-camera acceptance

On 2026-11-10, after following the power-off restart steps, the user confirmed that "Retro Wardrobe" appears in Fn → Creative Style and that selecting it shows +1, −1, −1. An independent USB check then passed:

- All second-version target sectors match the expected post-write bytes.
- The length and SHA-256 of the three complete files match; see the table below.
- The running dispatch function, parameter jump, and menu creation jump all match the target file.
- Menu count 20; the new item is number 98, name resource `0x0204ed84`.
- The complete BK4 snapshot passes the format check, and the nine current/Style Box fields match: Neutral, third Style Box, contrast +1, saturation −1, sharpness −1.

| File | Verified SHA-256 |
| --- | --- |
| `/usr/lib/viewUnified2.so` | `8a010075b48c8e5db202990fcf37a3f49f5d3b7461327edfdfdb89c8a53d9604` |
| `/usr/share/app/string_simplifiedchinese.uxc` | `ee8160400a4c4610ba3df655a6333e0ad0c5f94aeecc56c0b898a6603c8aedc9` |
| `/usr/share/app/string_english.uxc` | `eb4793ba3191a7aeb2f4e6f73694bf93e8f67c1f5ec6f1638dc67a291e015426` |

The final local complete image SHA-256 is `820eb129bbbfc6a82044f33787b58b9bf5b69a9f6cf881500ba670173aaca7db`. Relative to the original title-modified image, the final partition differs in 8 sectors and 686 bytes; this includes record bytes that the first version left after the EOF of the English file and that are not part of valid file content. The image hash comes from the local complete image and cannot be described as a hash obtained by just reading back the entire 300 MiB partition of the real camera.

`native_integration_verified: true` and `reboot_verified: true` record the acceptance scope above. There is no same-scene JPEG real-shot comparison yet, and not all camera body mode combinations have been exhausted; this version is still a parameter recipe based on the stock Neutral style.
