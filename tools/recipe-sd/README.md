# Sony A7M3 SD recipe toolkit

For cameras that already have the "Import from SD card" menu. Requires Python 3.10+; no extra libraries need to be installed. This tool only copies recipes to the SD card and does not install firmware.

Extract the ZIP and enter the extracted directory. Connect the SD card with a card reader or the camera's USB mass storage mode, and confirm the drive letter or mount path.

**Windows (PowerShell or Command Prompt):**

```powershell
py -3 prepare_recipe_sd.py --sd E:/ recipes
```

Replace `E:/` with the SD card's drive letter. If the system has no `py`, try `python`.

**Mac (Terminal):**

```sh
python3 prepare_recipe_sd.py --sd "/Volumes/Untitled" recipes
```

Change the path to your own SD card mount path. You can also replace the trailing `recipes` in the command with one or more `.a7look` files. The tool checks the format, refuses to overwrite a file with the same name but different content, and reads back the new files to verify them.

After a successful copy, safely eject the SD card, choose "Import from SD card" on the camera and confirm, then enter "Creative Look" to select the recipe and save. The package contains six film-look example recipes.
