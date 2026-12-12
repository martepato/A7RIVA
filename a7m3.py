#!/usr/bin/env python3
"""Sony A7 III 4.04 menu experiment: backup, build, QEMU verification, flashing and restore."""
import argparse
import fcntl
import os
from pathlib import Path
import subprocess
import sys

from build_image import DEFAULT_TITLE, build, verify_build
from local import BACKUP, LAB, SETTINGS, require
from qemu_test import payload, test


def path(value):
    return Path(value).expanduser().resolve()


def device(action):
    if action not in ("serial-check", "status"):
        pmca = path(os.environ.get("A7M3_PMCA_DIR", LAB / "Sony-PMCA-RE"))
        require((pmca / "pmca" / "usb" / "sony.py").is_file(),
                "Point A7M3_PMCA_DIR at the local Sony-PMCA-RE source directory.")
        sys.path.insert(0, str(pmca))
        from camera.service import settings_ok
        if action in ("creative-read", "creative-flash", "creative-restore", "creative-verify", "creative-inspect",
                      "creative-fix", "creative-read-fix", "creative-verify-fix", "creative-restore-fix",
                      "creative-identity", "creative-read-identity", "creative-verify-identity", "creative-restore-identity",
                      "creative-icons", "creative-read-icons", "creative-verify-icons", "creative-restore-icons",
                      "creative-icons-list", "creative-read-icons-list", "creative-verify-icons-list", "creative-restore-icons-list",
                      "creative-icons-display", "creative-read-icons-display", "creative-verify-icons-display", "creative-restore-icons-display",
                      "creative-icons-belt", "creative-read-icons-belt", "creative-verify-icons-belt", "creative-restore-icons-belt"):
            from camera.creative_flash import payload as creative_payload, verified, configure
            operation=configure(action)
            verified(check_image=operation in ("flash","fix","identity","icons","icons-list","icons-display","icons-belt"))
            creative_payload("write" if operation in ("flash","fix","identity","icons","icons-list","icons-display","icons-belt") else "restore" if operation=="restore" else "read")
        elif action in ("menu-ram-install", "menu-ram-inspect", "menu-ram-restore"):
            from camera.menu_ram import payload as menu_payload
            menu_payload(action.removeprefix("menu-ram-"))
        elif action in ("fl-apply", "fl-status", "fl-restore"):
            from camera.native_fl import configured
            configured(apply=action == "fl-apply")
        elif action in ("lut-probe-apply", "lut-probe-status", "lut-probe-restore"):
            from camera.lut_probe import configured
            configured(apply=action == "lut-probe-apply")
        elif action in ("settings-snapshot", "settings-runtime-snapshot", "lut-snapshot"):
            if action == "settings-runtime-snapshot":
                payload("runtime")
        elif action == "backup":
            require(not BACKUP.exists() and not BACKUP.with_suffix(".partial").exists(),
                    "A complete or partial backup already exists; archive it, the tool will not overwrite it.")
            payload("backup")
        elif action in ("write", "restore"):
            settings_ok(SETTINGS.read_bytes())
            verify_build(check_image=action == "write")
            payload(action)
        else:
            verify_build(check_image=False)
            payload("readback")
    from camera.handoff import run
    run(action)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="action", required=True)
    image = actions.add_parser("build", help="Build the image from the local backup and the original Simplified Chinese resources")
    image.add_argument("--resource", type=path, required=True)
    image.add_argument("--title", default=DEFAULT_TITLE)
    qemu = actions.add_parser("qemu-test", help="Compile the ARM payloads and verify them in QEMU")
    qemu.add_argument("--kernel", type=path, required=True)
    qemu.add_argument("--busybox", type=path, required=True, help="Static ARMv7 BusyBox, or bin/busybox from an Alpine ARMv7 rootfs")
    qemu.add_argument("--sony-root", type=path, required=True, help="Locally unpacked Sony nflasha7_unpacked")
    qemu.add_argument("--read-only", action="store_true", help="Test backup and readback only; does not need the original backup from the real camera")
    for name, help_text in (
        ("check", "Check the local image and the original partition backup"),
        ("serial-check", "Check the dedicated UTM serial port without accessing the camera"),
        ("status", "Check whether UTM sees exactly one target camera"),
        ("backup", "Read the BK4 settings and the complete /usr partition from the real camera"),
        ("settings-snapshot", "Read-only: take a new BK4 settings snapshot without overwriting the initial backup"),
        ("lut-snapshot", "Read-only: check the four stock LUT properties against the complete BK4 snapshot; does not write color tables"),
        ("lut-probe-apply", "Write the 27-byte LUT diagnostic change that passed the stock-function test; not FL"),
        ("lut-probe-status", "Read-only: check the LUT diagnostic state"),
        ("lut-probe-restore", "Restore the stock LUT saved in the prepared bundle and read it back"),
        ("fl-apply", "Load the experimental FL approximation color table and read it back; switched from the Mac, no in-camera menu yet"),
        ("fl-status", "Read-only: check the experimental FL color table in the camera"),
        ("fl-restore", "Restore the stock color table from before experimental FL and read it back"),
        ("settings-runtime-snapshot", "Read-only: capture BK4 and the maintenance process library layout, for research into stock settings calls"),
        ("menu-ram-install", "Temporarily add a stock menu entry; modifies running memory only and references existing style slot 3"),
        ("menu-ram-inspect", "Read the temporary menu entry and its call counters"),
        ("menu-ram-restore", "Restore the stock menu entry and dispatch function in memory"),
        ("creative-read", "Read-only: check the sectors touched by the Creative Style patch"),
        ("creative-inspect", "Read-only: compare running in-memory code, the menu table and on-disk resources"),
        ("creative-fix", "Change the already written first version to initialise when the menu opens, and restore the English resources"),
        ("creative-read-fix", "Read-only: check the second-version patch sectors"),
        ("creative-verify-fix", "After reboot, read back the second-version patch and the three files"),
        ("creative-restore-fix", "Restore the first-version files from before the second version was written"),
        ("creative-icons", "Fix the Retro Wardrobe RW icons in Fn, the list and the selection page"),
        ("creative-read-icons", "Read-only: check the RW icon patch sectors"),
        ("creative-verify-icons", "After reboot, read back the RW icon resources, the code and the original recipe"),
        ("creative-restore-icons", "Restore v3 from before the RW icon fix"),
        ("creative-icons-list", "Add the missing Retro Wardrobe vertical-list and slot 3 icons"),
        ("creative-read-icons-list", "Read-only: check the vertical-list icon patch sectors"),
        ("creative-verify-icons-list", "Verify the vertical-list icons, the existing menu and the recipe"),
        ("creative-restore-icons-list", "Restore the first-version RW icons from before the vertical-list patch"),
        ("creative-icons-display", "Correct the actual display path of the RW vertical list and the bottom parameter bar"),
        ("creative-read-icons-display", "Read-only: read back the sectors of the display-path fix"),
        ("creative-verify-icons-display", "Verify the display-path code, the resources and the original recipe"),
        ("creative-restore-icons-display", "Restore the second-version icon package"),
        ("creative-icons-belt", "Correct the Retro Wardrobe left-side icon number and the orange selected icon"),
        ("creative-read-icons-belt", "Read-only: read back the left-side icon fix sectors"),
        ("creative-verify-icons-belt", "Verify the left-side number, the display code and the recipe"),
        ("creative-restore-icons-belt", "Restore the third-version display package, keeping the bottom RW"),
        ("creative-identity", "On top of the second version, fix the Fn name and the cursor position when re-entering Creative Style"),
        ("creative-read-identity", "Read-only: check the third-version patch sectors"),
        ("creative-verify-identity", "After reboot, verify the third-version files, the running code and the recipe"),
        ("creative-restore-identity", "Restore the second version from before the third version was written, keeping the added entry and the recipe"),
        ("creative-flash", "Flash the Creative Style entry, recipe and name patch that passed the stock-component test"),
        ("creative-verify", "After reboot, read back the Creative Style sectors and the three complete files"),
        ("creative-restore", "Restore the ten sectors from before the Creative Style patch, keeping the earlier title change"),
        ("flash", "Flash only the menu title patch and read it back; does not include Creative Style"),
        ("verify", "After reboot, read the sector and the menu and check the modified version"),
        ("restore", "Write the original sector back and read it back"),
        ("verify-original", "After reboot, read the sector and the menu and check the original version"),
    ):
        action = actions.add_parser(name, help=help_text)
        if name in ("flash", "restore", "creative-flash", "creative-restore", "creative-fix", "creative-restore-fix",
                    "creative-identity", "creative-restore-identity", "creative-icons", "creative-restore-icons",
                    "creative-icons-list", "creative-restore-icons-list",
                    "creative-icons-display", "creative-restore-icons-display",
                    "creative-icons-belt", "creative-restore-icons-belt",
                    "lut-probe-apply", "lut-probe-restore", "fl-apply", "fl-restore"):
            action.add_argument("--write-device", action="store_true", required=True)
    args = cli.parse_args()
    os.umask(0o077)
    LAB.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        with (LAB / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if args.action == "build":
                build(args.resource, args.title)
            elif args.action == "qemu-test":
                test(args.kernel, args.busybox, args.sony_root, args.read_only)
            elif args.action == "check":
                verify_build()
                print("Local image and backup checks passed.")
            else:
                if args.action in ("flash", "restore"):
                    print(f"Write operation on the real camera: {args.action}; keep the battery charged and USB connected.", flush=True)
                    print("Scope: the menu title resource sector; does not include Creative Style or image-processing changes.", flush=True)
                device("write" if args.action == "flash" else args.action)
                if args.action in ("flash", "restore"):
                    print("The write has been read back. Power off, disconnect USB, power on again, then run the matching verification command.")
        return 0
    except (OSError, ValueError, ImportError, KeyError, subprocess.SubprocessError) as exc:
        print(f"Failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
