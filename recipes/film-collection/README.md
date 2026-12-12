# Six creative recipes

Designed on top of the existing FL color looks and in-camera adjustment items; they are not new LUTs or official brand recipes. They have passed the Python format validation and validation by the C parser that shares its source with the in-camera one; real-shot acceptance of the six recipes has not been done. The actual effect varies with scene, exposure and white balance.

| Name | Base | Design intent |
|---|---|---|
| Warm Portrait (`暖调人像`) | FL6 | Gentle color, slightly lifted black point, lowered highlights, grain 1 |
| Cool Street (`冷调街拍`) | FL5 | Cool shadows, higher contrast and light vignette, grain 2 |
| Faded Negative (`褪色负片`) | FL4 | Lifted blacks, low saturation, pronounced fade, grain 3 |
| Rich Cinema (`浓郁电影`) | FL3 | Deep shadows, rich color, light halation and vignette, grain 2 |
| Soft Daylight (`柔和日系`) | FL6 | Bright midtones, low contrast and low saturation, the three post-capture effects turned off |
| Warm Documentary (`暖调纪实`) | FL4 | Warm light tones, moderate contrast, light vignette, grain 2 |

Copy the `.a7look` files to the SD root, select a file in the same-level "Import from SD card" and confirm, then select it in "Creative Look" and save. Each recipe has its own ID; do not import the same ID repeatedly. Grain, halation and vignette act on the post-capture JPEG and may increase the save time; Soft Daylight turns these effects off, so you can use it first for a quick comparison. The camera holds at most 16 custom items.
