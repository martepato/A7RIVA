# Retro Wardrobe RW icon fix

2026-11-11. v3 fixed the name and list positioning, but the icon still used the Neutral style's. This package takes the exactly matching v3 image as its prerequisite and adds the RW badge for Fn, as well as the large and small icons for the MENU list and the selected page. It does not add FL or change the +1, −1, −1 recipe.

The first and second versions completed the write and file readback; the photo after the second version's power-off still showed Ntrl in two places. After the third version's power-off the user confirmed that **the bottom is now RW, and the left side is still Ntrl**; the files, running code, new resource references, and recipe readback all matched. The earlier attribution of the left-side problem to two direct resource references was incomplete; the fourth version handles the separate number that actually takes part in the left-side table lookup. After the fourth version's power-off restart, the user has confirmed that the left side shows RW in both the selected and unselected states.

## Fourth version: separate number for the left-side list

The left-side `PAS_MenuDataSelectBeltBase` does not directly use the large and small image IDs in the row. Both the normal state `0x5b71e8` and the selected state `0x5b7bd0` call menu data vtable `+48`, corresponding to `0x14f560` in `libObj.so`, which takes the icon family number at menu row `+24` and then looks up two tables of 12-byte records (`0x7a6118`, `0x7a2174`). The added item copied the Neutral row, so its number had always been 320.

| Number | Normal-state resource | Orange selected-state resource |
| --- | --- | --- |
| 320, stock Neutral | `0x0205c7af` | `0x0205c9e7` |
| 359, slot 3 Neutral/Retro Wardrobe | `0x0205c76d` | `0x0205c9b5` |

This version sets number 359 at the end of the added row's initialization; the existing 19 rows and the stock Neutral number are unchanged. It also replaces the existing 70×35 orange image at `0x0205c9b5` with RW. The new stream keeps the original length of **1,974 bytes** through "short raw block + compression slack", and the records, index, dimensions, and pointers are all unchanged; the local fwtool decoder and the project decoder give identical results pixel by pixel. The existing bottom fix is unchanged.

QEMU uses the complete stock normal-state, selected-state, and number getter code, first reproducing the white/orange Ntrl with the old number and then verifying that the new number returns both kinds of RW; 68 items covering the two panel tables, the 13 stock base styles, and edge cases pass. The 234 bottom display switches, 256 dispatch, 34,643 parameter, 418 cursor, and 91 Fn paths were also rerun. Sector transactions, failure rollback, restore, wrong-prerequisite rejection, e2fsck, and export verification of the five whole files pass.

With the third version already installed:

```sh
python3 research/menu_icons_belt.py \
  --usr "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha15_unpacked" \
  --kernel /path/to/vmlinuz-lts \
  --busybox /path/to/alpine-root/bin/busybox \
  --sony-root "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha7_unpacked" \
  --lz77-source /path/to/fwtool.py/fwtool/lz77/__init__.py
python3 research/build_creative_icons_belt.py
python3 research/creative_icons_belt_test.py \
  --kernel /path/to/vmlinuz-lts \
  --busybox /path/to/alpine-root/bin/busybox \
  --sony-root "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha7_unpacked"
python3 research/check_creative_image.py .lab/creative-icons-belt
python3 a7m3.py creative-icons-belt --write-device
# Power off and restart, select Retro Wardrobe from MENU, and check the left-side selected item and the icon after scrolling away.
python3 a7m3.py creative-verify-icons-belt
```

This version has 1,875 differing bytes in total (14 code, 1,861 image) across 6 sectors, and has completed the on-camera write with sector-by-sector readback matching. The sector containing the added row's initialization is written last. The package is in `.lab/creative-icons-belt/`, and the stock component proof is in `.lab/menu-icons-belt/`. The image SHA-256 is `a01cafd1d3acd9c550b70d08ee1d9e19faecfde5f88fd928f8d2d6e1f5a0428d`, and the image file is `b13dba8a2ab03594dfcfa70e0b3c4b3e82c7b27989d9e9dddc106ab692c09c59`. To restore to the third version use `creative-restore-icons-belt --write-device`; the bottom RW fix is still kept.

Actual-screen acceptance: the user restarted following the full power-off procedure, selected Retro Wardrobe from MENU and scrolled away, and confirmed that both the left-side orange selected icon and the unselected icon are RW; the bottom white RW was already confirmed in the third version.

Read-only acceptance after restart: `creative-verify-icons-belt` has passed the sector readback, the hashes of the four complete code/language files, the direct-read hash of the image file, the running code and display jump, the added row's icon number 359, the 20-item menu, the name/cursor identity, and the BK4 recipe +1, −1, −1 checks, reporting `written=0`. The first attempt timed out while USB was switching to maintenance mode; the camera was still online, the retry succeeded, and the firmware was not written again at any point. Both the actual-screen confirmation and the machine readback are complete.

## Third version: left-side selected item and bottom parameter bar

Read-only diagnosis found that in the process mapping the index of the new resources `0x5c049/0x5c04a` was still `0xffff`, even though the direct disk hash was correct; the index, record length, and compressed stream hash of the three existing slot 3 resources were exactly the same as in the second version. The added menu row was therefore changed to use the already correctly mapped `0x0205c87e` (116×100) and `0x0205c823` (70×60). The icons of the other 19 rows are not changed, and the two new indexes are no longer relied upon.

The bottom does not directly use the added menu row's icon. The stock display function `0x5b9c60` selects the `PAS_BtnComboIcon` item by `style - 1` at `0x5b9e36`, so Neutral/slot 3 still gets the stock Neutral image. On this path, only when `style=3, box=3`, this change replaces the control's own Neutral image with a same-size RW; other combinations restore the stock Neutral. Drawing is still done by the stock `0x56a334`, the returned selection index stays 0–12, and no new style number is submitted to the model. The control count, data pointer, and original resource values are all checked.

In addition, the stock code uses `root node count - 6` when creating the control. The added 20th row would cause the bottom to wrongly include a Style Box item. This version keeps this at the stock 13 base styles; the added Retro Wardrobe entry is still at the end of the main list.

This version changes only 74 bytes in `viewUnified2.so` across 3 sectors, and has completed the on-camera write and the readback of code, files, and parameters after power-off. The sector containing the bottom call is written last. The image resources, the two language resources, and the recipe keep their second-version values. The user confirmed that the bottom RW is correct and that the left side was not fixed.

Build and verification (requires the already saved second-version local package and the original 4.04 unpacked files):

```sh
python3 research/menu_icons_display.py \
  --usr "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha15_unpacked" \
  --kernel /path/to/vmlinuz-lts \
  --busybox /path/to/alpine-root/bin/busybox \
  --sony-root "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha7_unpacked"
python3 research/build_creative_icons_display.py
python3 research/creative_icons_display_test.py \
  --kernel /path/to/vmlinuz-lts \
  --busybox /path/to/alpine-root/bin/busybox \
  --sony-root "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha7_unpacked"
python3 research/check_creative_image.py .lab/creative-icons-display
python3 a7m3.py creative-icons-display --write-device
# Power off and restart, select Retro Wardrobe from MENU, check the left-side and bottom RW, then reconnect USB/UTM.
python3 a7m3.py creative-verify-icons-display
```

QEMU has executed the complete stock display function and the stock bottom icon selection/drawing functions, covering 234 switches (6 slots × 13 styles × 3 rounds), abnormal-control protection, preservation of the 19 rows, and the fixed 13 model indexes. The external GUI drawing endpoint uses a test stub that records the resource IDs received; it does not simulate the camera body's screen. The existing dispatch, parameter, name, and cursor regressions, sector transactions, e2fsck, and five-file debugfs export checks all pass. This version did not test the left-side icon number table lookup, so it cannot be used to claim that the left side is fixed.

The local package is `.lab/creative-icons-display/`, and the stock component proof is `.lab/menu-icons-display/`. The image SHA-256 is `2a5e3d10d76ab7c27f31ab12e5b76d1001b811fec3611faa32a2cb7f0721b253`; the view library is `a19b927d4566d1849259ead2377f5aa461c4921a39e8df26584070bcb595d781`. To restore to the second version use `creative-restore-icons-display --write-device`. Acceptance commands of different versions cannot be mixed.

## Second version: the expanded vertical list

The same style uses four groups of icons of different sizes. The first version changed the Fn 70×35 icon and assigned new large and small icons to the added MENU item. File offset `0x8c834` of the stock `viewUnified7.so` also references `0x0205c7c8` (58×50); the second version completed this family of resources, but later user photos proved that this was not enough to fix the two displays where the problem actually appeared.

This change completes three existing resources of the same slot: `0x0205c7c8` (58×50 vertical list), `0x0205c823` (70×60), and `0x0205c87e` (116×100). The latter two have direct references at `0xa594f8` and `0xa594e8` in the stock `viewUnified2.so`. The icons of the existing stock "Neutral" and the other Style Boxes are left as they are; the RW icon that was already correct in the first version is also left as it is.

The second version modifies only 1,632 bytes of the image resource file, involving 9 sectors, and does not change menu code, text, selection positioning, or the recipe. All indexes, dimensions, data pointers, and bytes outside these three images were compared segment by segment and are unchanged; the new streams use their own original space and do not enlarge the file. The stock code component proof that passed for the first version is reused, and the new package's sector transaction and file system checks were rerun.

With the first-version RW icon package installed, use the following procedure; you cannot jump directly from v3 to this incremental package:

```sh
python3 research/style_icons_list.py --usr \
  "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha15_unpacked"
python3 research/build_creative_icons_list.py
python3 research/creative_icons_list_test.py \
  --kernel /path/to/vmlinuz-lts \
  --busybox /path/to/alpine-root/bin/busybox \
  --sony-root "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha7_unpacked"
python3 research/check_creative_image.py .lab/creative-icons-list
# If the direct-read probe has not yet been set up for the first time, run research/image_hash_test.py first.
python3 a7m3.py creative-icons-list --write-device
# Fully power off, check the vertical list, select Retro Wardrobe again in MENU, then reconnect USB/UTM.
python3 a7m3.py creative-verify-icons-list
```

After the second version is installed, the day-to-day read-only commands are `creative-read-icons-list` / `creative-verify-icons-list`. To restore to the first-version icon package use `creative-restore-icons-list --write-device`; if you also need to restore to v3, then follow the first-version restore steps. The first version's acceptance command cannot be used to judge the second version's whole-file hash.

Second-version target image SHA-256: `8e8f65c08d15ad1dbbbf362ba0534e6b88194391503f24cb1b8dd94b3fbba405`. Icon file SHA-256: `b0cd50e8d0fa40b49c8747309412638307c23690ec6ea9194779d1daead8d6ae`. The local package and exact restore data are in `.lab/creative-icons-list/`, and the resource proof is in `.lab/style-icons-list/`.

## First-version build and acceptance (v3 → RW base package)

With the local v3 image and test records available, run the following steps in the repository directory. Stock resources, the kernel, and runtime libraries are all taken locally; firmware is not downloaded or published.

```sh
python3 research/test_style_icons.py
python3 research/menu_icons.py \
  --usr "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha15_unpacked" \
  --kernel /path/to/vmlinuz-lts \
  --busybox /path/to/alpine-root/bin/busybox \
  --sony-root "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha7_unpacked"
python3 research/build_creative_icons.py
python3 research/creative_icons_test.py \
  --kernel /path/to/vmlinuz-lts \
  --busybox /path/to/alpine-root/bin/busybox \
  --sony-root "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha7_unpacked"
python3 research/check_creative_image.py .lab/creative-icons
python3 research/image_hash_test.py
# Camera attached to UTM; only applies to the verified v3 → this icon package.
python3 a7m3.py creative-icons --write-device
# Power off and restart, check Creative Style in Fn and in MENU separately, then reconnect USB/UTM.
python3 a7m3.py creative-verify-icons
```

With only the first version installed, run `creative-read-icons` or `creative-verify-icons` day to day. Before the full check you must select Retro Wardrobe once in MENU → Camera Settings 1 → Creative Style, to make sure the stock lazily initialized menu has been built; merely opening Fn cannot prove that the MENU root node has been initialized. The commands do not automatically reflash.

To restore to the earlier v3: `python3 a7m3.py creative-restore-icons --write-device`, then fully power off and use the v3 acceptance procedure. The scripts above are all bound to the images and exact hashes saved on this machine and cannot be applied across versions.

## Icons and layout

| Purpose | Resource ID | Size |
| --- | --- | --- |
| Fn slot 3 Neutral icon, currently serving as the Retro Wardrobe identity | `0x0205c76d` | 70 × 35 |
| Selected icon of the added item | `0x0205c049` | 116 × 100 |
| List icon of the added item | `0x0205c04a` | 70 × 60 |

RW is a self-drawn 5×7 geometric glyph with a box and does not depend on Sony fonts. The selected icon uses orange and the normal icon uses off-white. Only Retro Wardrobe uses the new large and small icons; the icon references of the existing 19 top-level menu items are unchanged. Because the identity still uses "Neutral + slot 3", manually selecting Neutral in that slot also shows RW.

The format of `image_cmn_43.uxc` is a fixed 16-bit index, image records, and chunked LZ77 data; pixels are little-endian RGBA4444, arranged in 8×8 Morton order. The codec is in `research/style_icons.py`. A strict SHA-256 prerequisite check of the original file is used, and unrecognized nine-patch records are kept as is.

The resource package size is still 26,481,288 bytes. The first resource is losslessly recompressed, freeing 40 bytes to hold the new records, and all decoded pixels are identical to the original; the short compressed stream of the new RW Fn icon frees the space for the two new icons. The patch verifies that the records and compressed bytes of the other regular resources are unchanged; the file system does not need to allocate new blocks.

`viewUnified2.so` adds a call at `0x005b9a1e` that uses the confirmed NOP space `0x005b9ab0` to write the two icon IDs of the added menu item. The v3 reverse selection, name identification, and stock parameter path are kept.

## Verification scope and cache discrepancy

- Stock ARM component tests: 256 dispatch, 34,643 parameter combinations, 418 cursor paths, and 91 Fn name paths, plus checks of the added item's two icons and the original 19 items' references.
- Codec tests cover block boundaries, overlapping matches, corrupted input, and Morton edge padding; the new icons were also compared against the local fwtool's independent LZ77 decoder and match.
- The sector transaction test passes read, write, rollback, repeat rejection, restore, recovery from known mixed states, and rejection of wrong prerequisite content. Independent e2fsck and debugfs export checks pass.
- The original camera's screen, real picture results, and ISP performance cannot be replaced by these QEMU tests.

Observed in this round: after a power-off restart, an ordinary read of the icon file still showed the old `ff ff ff ff` at index offsets `0xa2–0xa5`; reading the same file with ARM `O_DIRECT=0x10000` gave the correct new index `8f 7a 94 7a`, and the 10 target sectors also matched. The cause has been narrowed to the cached view differing from the disk data, but the specific retention mechanism has not yet been confirmed.

Full verification therefore uses a fixed-path read-only probe for the icon file, which directly reads the **entire file** and computes SHA-256; it does not modify the returned data, does not ignore differences, and does not flush or write the icon file. The probe writes only a 44-byte temporary report, which is cleaned up when done. SHA-256 is compared against Python hashlib in ARM QEMU, and 75 chunking and padding boundary tests pass; the first version has already completed the on-camera direct hash check of 26,481,288 bytes. The large-file direct read and the running MENU icon references are accepted separately; the disk hash cannot stand in for the UI result.

## Local package fingerprints

v3 prerequisite image SHA-256: `d1666d072c6b8852c44b4b3e61a4d0efadc7f56d38c43fb3c30b2578cdd35959`.

Target image SHA-256: `1d0285f123cb79999517d9e0e80dde0bc40a622b111c60683a8f20c6ab4cb7f8`, 2,278 differing bytes in total, 10 512-byte sectors; the activation code sector is written last. Icon file SHA-256: `5b6e94231de326292babb99aeae97f9fa98bc09d086368f6336a58405a5a4ea7`.

The new package and restore data are in `.lab/creative-icons/`, the stock component proof is in `.lab/menu-icons/`, and the direct hash proof is in `.lab/image-hash/`. These directories and all camera backups stay local and are not committed to GitHub.
