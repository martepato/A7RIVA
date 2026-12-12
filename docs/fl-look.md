# FL Inspired v0: local algorithm and quick verification

2026-11-11. Implemented so far: the desktop experimental algorithm, 3D LUT export, and the FL menu and RGB color preview in the standalone QEMU model; the stock one-dimensional sampler has also processed its tone curve in an isolated test. On the same day, an [on-camera approximate FL trial table switched from the Mac](native-fl.md) was separately implemented and loaded, and its readback passed; there is no on-camera FL menu or eight adjustments yet, and final images and persistence across reboot are pending acceptance. It is an approximate effect made by this project; there is no Sony FL LUT and no A7 IV comparison shots, so it must not be labeled as the original FL.

## Launch the interactive QEMU simulation

After setting the existing `A7M3_FIRMWARE_ROOT`, run:

```sh
python3 ui/play-fl.py --qemu /path/to/qemu-system-arm
```

This rebuilds and opens the FL simulation interface. On a Mac you can point at a local QEMU that already has the Retina scaling fix; when `--qemu` is omitted, `A7M3_QEMU` or PATH is used. No camera connection is needed.

The added location is **MENU → Camera Settings 1 → page 12 → Creative Look → FL Experimental**. "Creative Look" and "Creative Style" are side-by-side items at the same level; FL is not in the Creative Style list. The original 13 styles and Retro Wardrobe remain in the original Creative Style.

Fn also provides two separate cells, "Style" and "Look" (cells 11 and 12); the Picture Effect that used to be in cell 12 can still be reached from MENU. The added menu row splits the color page into two pages, and Picture Profile stays on page 13; the FL model has 39 pages in total, while the regular model still has 38.

After FL is selected, a Standard / FL synthetic color chart and the eight adjustments are shown. Left/right selects the item, up/down changes the value; C or Delete resets this edit, Enter confirms, and Esc cancels this edit (including a reset that has not yet been confirmed). After confirming you return to Fn; press Esc again to see the simulated live view. "Creative Look → Off" restores the previous Creative Style and its parameters; reselecting Standard or Retro Wardrobe in Creative Style also turns the look off. While a look is in effect, the original Creative Style main menu row shows "Look active", and the original selection is still saved.

The feature naming and hierarchy follow the [Sony A7 IV Creative Look description](https://service.sony.com.cn/Enjoyment/ILCE-7M4/02.html): on that camera the entry is at "Exposure/Color → Color/Tone → Creative Look". This project keeps the A7M3 menu framework and adds an item at the same level; currently the look contains only "Off / FL Experimental", and the eight adjustments use this project's own simulation algorithm, not a port of the stock algorithm. The comparison page is an experimental tool page, not a screenshot of the stock menu. Camera imaging, real-time performance, and saved photos are still not simulated.

### The eight adjustments and what they do

The items and ranges are based on the [official A7 IV Help Guide](https://helpguide.sony.net/ilc/2110/v1/zh-cn/contents/TP1000651009.html). The specific processing below is an experimental model defined by this project, applied to encoded sRGB pixels after the base FL RGB LUT.

| Item | Range | How this model processes it |
| --- | --- | --- |
| Contrast | −9 to +9 | Adjusts the slope around code value 128 |
| Highlights | −9 to +9 | Adjusts bright areas, weighted by luminance squared |
| Shadows | −9 to +9 | Adjusts dark areas, weighted by inverse luminance squared |
| Fade | 0 to 9 | Lifts the black point and compresses the tonal range |
| Saturation | −9 to +9 | Scales color differences around the weighted luminance |
| Sharpness | 0 to 9 | 3 is neutral in this model; below 3 softens, above 3 enhances edges |
| Sharpness Range | 1 to 5 | The higher the value, the smaller the spatial filter radius, acting on finer edges |
| Clarity | 0 to 9 | Enhances local contrast with a larger-radius luminance difference |

The initial values are `0,0,0,0,0,3,3,0`, the neutral delta settings of this model, **not an FL default recipe extracted from the A7 IV**. With these values, none of the extra adjustments change the output of the original FL LUT. After an adjustment, `*` is shown next to the name; turning the look off and on again still keeps the confirmed values. The settings are stored only in the memory of the current QEMU run; closing and restarting the simulator restores the initial values. Sharpness Range cannot be changed during simulated movie recording.

The fine-line area at the bottom of the preview is for observing Sharpness, Sharpness Range, and Clarity; these three go through actual spatial filtering and cannot be put into an ordinary per-pixel 3D LUT. The desktop export of `research/fl_look.py` still exports only the base FL recipe and **does not automatically read the eight values changed in QEMU**.

Added code locations:

- `ui/ui.c`: list entry, comparison page, select/cancel, and simulated live-view processing.
- `ui/fl_assets.py`: generates the 33³, RGB u16 lookup table and test vectors from the same FL recipe.
- `ui/fl_lut.h`: ARM-side integer trilinear interpolation; picture colors are actually computed inside QEMU, without substituting a pre-rendered FL comparison image for the algorithm.
- `ui/fl_adjust.h`: the eight adjustments, luminance processing, separable blur with edge replication, and detail enhancement; processed by picture region, without changing menu text.
- `ui/verify-fl.py`: 512 ARM/desktop reference vectors, 7 actual framebuffer color patches, and verification of the same-level entry, Fn/MENU, cancel, repositioning, Retro Wardrobe parameter retention, and Picture Profile mutual exclusion, all passed.
- `ui/verify-fl-adjust.py`: upper and lower limits of the eight values, each item's effect on the right-hand preview pixels, the left-hand Standard image staying identical, confirm/cancel/reset/re-entry, and the movie-state restriction, all passed.
- `ui/test_fl_adjust.c`: the same algorithm code as on ARM passes under host ASan/UBSan; includes 48 independent 2D convolution comparisons, single-row/single-column boundaries, the full LCD size, and buffer checks with row stride.

The display is still 640×480. The QEMU model does not write any menu or LUT to a real camera; the stock AV-CAM test and this self-written RGB kernel are two independent verification targets.

## Change the recipe once, rebuild quickly

Run in the repository root, using the project's Python/Pillow environment:

```sh
python3 research/fl_look.py build
```

After modifying `recipes/fl-inspired-v0.json`, just repeat the command; the default output is `.lab/fl-v0/`:

| File | Purpose |
| --- | --- |
| `fl-inspired.cube` | Full RGB transform, 33³ nodes by default, optional `--size 17/33/65` |
| `tone-u16le-1025.bin` | Only the scalar tone curve, for offline stock sampler experiments; contains no matrix or hue adjustment, and is not a flash package |
| `recipe.json` | Snapshot of the parameters for this run |
| `proof.json` | Input/output spaces, interpolation, and source and artifact hashes; explicitly states the in-camera hookup and flash status as false |

Before/after comparison for a JPEG/PNG already decoded to sRGB:

```sh
python3 research/fl_look.py preview \
  --input /absolute/path/photo.jpg \
  --out .lab/fl-photo
```

When an ICC profile is present, the image is first converted to sRGB; without ICC it refuses to guess, so add `--assume-srgb` once you have confirmed the pixels are already sRGB. It outputs `fl-preview.png` and `comparison.png`, both with an embedded sRGB ICC profile. The input file is kept, and the original image's EXIF is not copied; this is not a RAW decoder, and ARW, S-Log, or HLG cannot be fed in directly. The preview supports 8-bit RGB images.

## Algorithm order and adjustable parameters

Input and output are both display-referred sRGB, normalized 0–1, D65. First the sRGB inverse transfer function is applied, exposure and a 3×3 matrix are applied in linear RGB, then the result is clamped to 0–1 and re-encoded as sRGB. Each matrix row sums to 1, so neutral gray stays neutral; out-of-range colors are clipped here.

Next, HSV hue and saturation adjustments are made on the encoded RGB. Three smooth hue weights target the orange, green, and blue regions respectively; they are only color range selections and do not recognize faces, clothing, or sky. The first version lowers saturation overall, nudges green toward cyan, and reduces the amount of desaturation in the orange region. Finally a monotonic piecewise-linear curve is applied per RGB channel: slightly lifting the black point, increasing midtone contrast, and holding back the brightest end.

`strength` blends the original and processed results in encoded sRGB; at 0 the reference algorithm is the identity value for value. `exposure_ev`, `linear_matrix`, `saturation`, `hue_bands`, and `tone_curve` in the configuration are independent parameters. The camera body's three settings for contrast, saturation, and sharpness are not invoked. The desktop base recipe contains no spatial grain, halation, or sharpening; QEMU separately implements the spatial adjustments from the previous section.

The full transform is sampled into an RGB 3D LUT; the export order is red fastest, green next, blue slowest, conforming to the [Adobe Cube 1.0 specification (mirror)](https://kono.phpage.fr/images/a/a1/Adobe-cube-lut-specification-1.0.pdf). The image preview uses the trilinear interpolation of [Pillow Color3DLUT](https://pillow.readthedocs.io/en/stable/reference/ImageFilter.html#PIL.ImageFilter.Color3DLUT), and the tests additionally have an independent trilinear reference computation.

## Verification this round

```sh
python3 -m unittest discover -s research -p test_fl_look.py -v
python3 research/gamma_avcam.py --avcam \
  "$A7M3_FIRMWARE_ROOT/0700_part_image/dev/nflasha3_unpacked/av-cam.bin"
```

8 desktop tests pass: sRGB transfer function round trip, grayscale monotonicity and neutrality, identity at zero strength, rejection of invalid parameters, Cube channel order, endpoints, interpolation, reproducible build, stock-format table length and monotonicity, and image ICC / output size. For the 33³ LUT relative to direct floating-point computation, on 6000 RGB inputs with a fixed seed, the maximum normalized channel error is `0.01751823` and the RMS is `0.00108709`; this is the error over the sample set, not an upper bound over the full gamut. Pillow and the independent trilinear computation differ by no more than 1 8-bit code value.

The AV-CAM test runs the stock receive, sampling, interpolation, and division machine code, and includes this recipe's 1025-node tone table. 2560 receive checks and 1,049,088 sampling comparisons pass. For the scope of what it proves, see the [in-camera interface research](color-interface.md): it only confirms that the stock function can process this scalar table; **the whole 3D LUT was not handed to the camera, and it was not proven that the final JPEG is changed**.

Currently the generation and preview flow is verified only with synthetic grayscale, hue gradients, and color patches; there is no real-shot acceptance of the effect yet. The next in-camera work is to identify the consumer of the extended Gamma pointer, the memory convention, and the photo path, and to look for a color matrix or multi-dimensional color table entry; a single Gamma curve cannot carry all of the RGB color changes of this algorithm.
