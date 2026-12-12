"""Publish tool-only artifacts after all three platform jobs have succeeded."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile


def main():
    if os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch':
        raise SystemExit('Run through the manual GUI-tool publish workflow.')
    artifacts = Path(sys.argv[1])
    selected = []
    for job in ('windows-latest','macos-15','ubuntu-22.04'):
        folder = artifacts/('A7M3-Tool-'+job)
        candidates = list(folder.glob('Sony_A7M3-Tool-*-*.zip'))
        if len(candidates) != 1:
            raise ValueError('Expected one tested native tool per platform: '+job)
        selected.extend(candidates)
    selected.append(artifacts/'A7M3-Tool-ubuntu-22.04'/'Sony_A7M3-Tool.zip')
    repo = os.environ['GITHUB_REPOSITORY']
    with tempfile.TemporaryDirectory(prefix='tool-publish-') as tmp:
        out = Path(tmp)
        hashes = []
        for source in selected:
            checksum, name = source.with_suffix('.zip.sha256').read_text().strip().split('  ',1)
            actual = hashlib.sha256(source.read_bytes()).hexdigest()
            if name != source.name or checksum != actual:
                raise ValueError('Artifact checksum mismatch: '+source.name)
            with zipfile.ZipFile(source) as z:
                if z.testzip(): raise ValueError('Broken artifact ZIP')
            shutil.copyfile(source,out/source.name)
            hashes.append(f'{actual}  {source.name}\n')
        sums = out/'Sony_A7M3-Tool-SHA256SUMS.txt'
        sums.write_text(''.join(hashes),encoding='utf-8')
        assets = [str(out/p.name) for p in selected]+[str(sums)]
        subprocess.run(['gh','release','upload','v0.01',*assets,'--clobber','--repo',repo],check=True)
        body = subprocess.check_output(['gh','release','view','v0.01','--repo',repo,'--json','body','--jq','.body'],text=True)
        marker = '<!-- A7M3 GUI TOOL -->'
        body = body.split(marker,1)[0].rstrip()
        commit = os.environ['GITHUB_SHA']
        run = os.environ['GITHUB_RUN_ID']
        note = f'''\n\n{marker}
## Cross-platform GUI tool

Adds standalone tool packages for Windows x64, macOS Apple Silicon and Linux x64 (Python included), plus a source package shared by all three platforms. Extract all files, then start it as described in the README inside the package.

Features: 12 recipes, editing and saving of 16 parameters, SD card copy with full readback, full feature ZIP verification, and an operation guide. **The GUI is not connected to a firmware flashing backend and is not a stock 4.04 first installer.** Copying recipes requires that the camera body already has the "Import from SD card" entry.

[README](https://github.com/{repo}/blob/{commit}/tool/README.md) · [Three-platform build and start/copy/readback tests](https://github.com/{repo}/actions/runs/{run})

Tool source: `{commit}`. Only the computer tool assets are added here; the firmware assets, firmware source commit and v0.01 tag above are unchanged. Tool checksums are in `Sony_A7M3-Tool-SHA256SUMS.txt`.
'''
        notes = out/'notes.md'; notes.write_text(body+note,encoding='utf-8')
        subprocess.run(['gh','release','edit','v0.01','--repo',repo,'--notes-file',str(notes)],check=True)


if __name__ == '__main__': main()
