# Sony A7M3 v0.01 six-look integrated edition · JPEG L/M/S

This is one package containing all current Creative Look features. FL, FL2, FL3 (Leica Film), FL4 (Classic Negative), FL5 (Classic Documentary) and FL6 (Natural Portrait) each have independent parameters, a five-point curve, post-capture grain, positive/negative halation and positive/negative vignette. The Save → Confirm/Cancel → Complete flow and the live view refresh flow are kept. The three new color looks are approximate creative work and do not promise to replicate any stock brand color rendering.

On 2026-11-15 it was written to this project's A7M3 4.04 development camera, fully read back and passed cold boot acceptance: all six entries work, and M/S shooting and playback work. The readback for this power-on showed 5 successful processing runs and 0 failures, and the running values of grain, halation and vignette match the saved values. Before the write, the same kernel module had passed three L/M/S real shots and the JPEG pixel comparison.

## What is included

- `a7fl.so`: the six-look integrated module, with a built-in post-capture kernel module that automatically recognizes L/M/S.
- `locales/`: incremental Chinese and English menu patches, including the new FL4/5/6 names.
- `tools/apply_release_locales.py`: generates the complete menu resources locally, without connecting to or writing the camera.
- `source/`: the complete project source code matching the release commit, including the build, UTM, inspection and upgrade tools.
- `docs/`: the stock vs. integrated edition comparison, dependencies, update flow and existing verification scope.
- `release-manifest.json` and `SHA256SUMS`: version and integrity verification.

The public name is uniformly v0.01. The internal installation transaction number is used to keep unique backups and logs, and no separate r version is released.

## Installation requirements and usage

The upgrade starting point accepted on a real camera is the previous six-look module with this project's loader, the six-look Chinese and English resources and schema 6 settings already configured; its SHA-256 is `5fb33e6955b81e02144463e6fb7e09aaa042b3e4df536fd9523854a91d2fa6d5`. This path updates only the module and keeps both language resources and the six sets of settings; the corresponding source tool is `source/deploy_auto_size.py`.

The deployment tools in the source depend on locally verified stock resources, backups and camera body pre-image evidence. The package contains no stock firmware, user settings or camera backups; neither direct install on stock 4.04 nor writing this module directly from the three-look version has been accepted. A camera body still on the three-look version should first install the six-look version along the previous version's verified path and save the configuration, completing the schema 6 migration.

Verify all files in the extracted directory:

```sh
shasum -a 256 -c SHA256SUMS
```

If the matching six-look language resources are already installed, skip the language patch. Only when the menu resources need to be rebuilt from the matching three-look pre-images, run:

```sh
python3 tools/apply_release_locales.py \
  --baseline-dir /absolute/path/to/r16-locales \
  --output-dir /absolute/path/to/new-six-look-locales
```

The generator checks the hashes of the old files, and the output directory must not exist; it only generates local files. The current development camera already has it installed and accepted, so the same upgrade transaction is not executed again.

In-camera path: MENU → Shooting Settings 1 → page 14 → Creative Look. Select a look, adjust parameters, Save → Confirm, then go back and take test shots. Full-frame 3:2 JPEG has been verified for L (6000×4000), M (3936×2624) and S (3008×2000). The three effects are applied post-capture, so wait until the current frame has finished saving before taking the next one. At combined strengths 9/+9/−9, processing in these real shots took about 40/26/20 seconds; for details see the [size adaptation record](docs/jpeg-size-adaptation.md). RAW, live view, APS-C and 16:9 are outside the scope of this acceptance. Sharpness, Sharpness Range and Clarity are still only confirmed to be adjustable and savable; the visual effect of each five-point curve control still needs to be compared independently.
