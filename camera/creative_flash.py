"""Verified creative-menu sector update; distinct from the old title-only flash."""
import io
import json
import os
import struct
import subprocess
import time

from pmca.backup import BackupFile
from local import LAB, ROOT, file_sha, require, sha
from camera.menu_ram import EXPECTED, payload as menu_payload, save

OUT=LAB/'creative-flash'


def configure(action):
    global OUT
    correction={'creative-fix':'fix','creative-read-fix':'read','creative-verify-fix':'verify',
                'creative-restore-fix':'restore'}
    identity={'creative-identity':'identity','creative-read-identity':'read',
              'creative-verify-identity':'verify','creative-restore-identity':'restore'}
    icons={'creative-icons':'icons','creative-read-icons':'read','creative-verify-icons':'verify','creative-restore-icons':'restore'}
    icons_list={'creative-icons-list':'icons-list','creative-read-icons-list':'read',
                'creative-verify-icons-list':'verify','creative-restore-icons-list':'restore'}
    icons_display={'creative-icons-display':'icons-display','creative-read-icons-display':'read',
                  'creative-verify-icons-display':'verify','creative-restore-icons-display':'restore'}
    icons_belt={'creative-icons-belt':'icons-belt','creative-read-icons-belt':'read',
                'creative-verify-icons-belt':'verify','creative-restore-icons-belt':'restore'}
    if action in icons_belt:
        OUT=LAB/'creative-icons-belt'
        return icons_belt[action]
    if action in icons_display:
        OUT=LAB/'creative-icons-display'
        return icons_display[action]
    if action in icons_list:
        OUT=LAB/'creative-icons-list'
        return icons_list[action]
    if action in icons:
        OUT=LAB/'creative-icons'
        return icons[action]
    if action in identity:
        OUT=LAB/'creative-v3'
        return identity[action]
    OUT=LAB/('creative-v2' if action in correction else 'creative-flash')
    return correction.get(action,action.removeprefix('creative-'))


def verified(check_image=False):
    manifest=json.loads((OUT/'manifest.json').read_text())
    proof=json.loads((OUT/'qemu-proof.json').read_text())
    require(proof['manifest_sha256']==file_sha(OUT/'manifest.json'), 'The flash test does not match the image manifest.')
    native_directory=manifest.get('native_directory','menu-persistent')
    require(native_directory in ('menu-persistent','menu-lazy','menu-identity','menu-icons','style-icons-list','menu-icons-display','menu-icons-belt'),'Unknown stock patch test directory.')
    native=LAB/native_directory/'proof.json'
    require(file_sha(native)==manifest['native_proof_sha256'], 'The stock menu test record has changed.')
    native_proof=json.loads(native.read_text())
    for record in (manifest,proof,native_proof):
        for name,digest in record['source_sha256'].items():
            require(file_sha(ROOT/name)==digest, f'Source changed after the test: {name}')
    require((manifest['model'],manifest['firmware'],manifest['partition'])==
            ('ILCE-7M3','4.04','/dev/nflasha15'), 'The flash target does not match.')
    offsets=manifest['sectors']
    require(1<len(offsets)<=32 and len(set(offsets))==len(offsets) and
            all(2048<=o<300*1024*1024 and o%512==0 for o in offsets) and
            offsets[-1]==manifest['activation_sector'], 'Abnormal sector range or activation order.')
    for name,digest in manifest['blobs'].items():
        require(file_sha(OUT/name)==digest, f'Patch data has changed: {name}')
    require((OUT/'offsets.bin').read_bytes()==struct.pack('<'+'I'*len(offsets),*offsets), 'The sector table does not match.')
    require(all((OUT/f'{name}.bin').stat().st_size==512*len(offsets) for name in ('before','after')),
            'The sector data length does not match.')
    if check_image:
        image=OUT/'a7m3-retro-wardrobe.img'
        require(image.stat().st_size==300*1024*1024 and file_sha(image)==manifest['image_sha256'], 'Image verification failed.')
        check=subprocess.run(['/opt/homebrew/opt/e2fsprogs/sbin/e2fsck','-fn',str(image)],capture_output=True,text=True)
        require(check.returncode==0, 'The independent ext2 check failed: '+check.stdout+check.stderr)
        expected={name:record['after_sha256'] for name,record in manifest['files'].items()}
        require(json.loads((OUT/'debugfs-proof.json').read_text())==expected, 'The independent file export check is missing.')
        print('CREATIVE_IMAGE_EXT2_VERIFIED',flush=True)
    return manifest,proof


def payload(name):
    _,proof=verified()
    require(name in ('read','write','restore'), 'Unknown Creative Style operation.')
    data=(OUT/f'{name}.so').read_bytes()
    require(0<len(data)<=32768 and data[:7]==b'\x7fELF\x01\x01\x01' and data[16:20]==b'\x03\0(\0' and
            sha(data)==proof['payloads'][name], 'The payload does not match the tested ARM shared library.')
    return data


def inspect_payload():
    directory=LAB/'creative-inspection'
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    obj=directory/'inspect.o';target=directory/'inspect.so'
    subprocess.run(['arm-none-eabi-gcc','-mcpu=cortex-a9','-marm','-mfloat-abi=soft','-Os','-fPIC',
                    '-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables',
                    '-fno-asynchronous-unwind-tables','-c',str(ROOT/'payloads/a7-creative-inspect.c'),'-o',str(obj)],check=True)
    subprocess.run(['arm-none-eabi-ld','-shared','--no-undefined','-z','noexecstack',str(obj),'-o',str(target)],check=True)
    data=target.read_bytes()
    require(len(data)<=16384 and data[:7]==b'\x7fELF\x01\x01\x01','Abnormal read-only probe format.')
    return data


def identity_inspect_payload():
    directory=LAB/'identity-inspection'
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    obj=directory/'inspect.o';target=directory/'inspect.so'
    subprocess.run(['arm-none-eabi-gcc','-mcpu=cortex-a9','-marm','-mfloat-abi=soft','-Os','-fPIC',
                    '-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables',
                    '-fno-asynchronous-unwind-tables','-c',str(ROOT/'payloads/a7-identity-inspect.c'),'-o',str(obj)],check=True)
    subprocess.run(['arm-none-eabi-ld','-shared','--no-undefined','-z','noexecstack',str(obj),'-o',str(target)],check=True)
    data=target.read_bytes()
    require(len(data)<=16384 and data[:7]==b'\x7fELF\x01\x01\x01','Abnormal read-only probe format.')
    return data


def display_inspect_payload():
    directory=LAB/'display-inspection'
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    obj=directory/'inspect.o';target=directory/'inspect.so'
    subprocess.run(['arm-none-eabi-gcc','-mcpu=cortex-a9','-marm','-mfloat-abi=soft','-Os','-fPIC',
                    '-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables',
                    '-fno-asynchronous-unwind-tables','-c',str(ROOT/'payloads/a7-display-inspect.c'),'-o',str(obj)],check=True)
    subprocess.run(['arm-none-eabi-ld','-shared','--no-undefined','-z','noexecstack',str(obj),'-o',str(target)],check=True)
    data=target.read_bytes()
    require(len(data)<=16384 and data[:7]==b'\x7fELF\x01\x01\x01','Abnormal display-path read-only probe format.')
    return data


def direct_image_hash(factory,record,stem,phase='after'):
    directory=LAB/'image-hash'
    proof=json.loads((directory/'proof.json').read_text())
    for path,digest in proof['source_sha256'].items():
        require(file_sha(ROOT/path)==digest,'Source of the direct icon readback test has changed: '+path)
    data=(directory/'hash.so').read_bytes()
    require(len(data)<=16384 and data[:7]==b'\x7fELF\x01\x01\x01' and
            sha(data)==proof['payload_sha256'],'The read-only icon hash probe does not match the test.')
    raw=factory.run(data,'a7imagehash.bin')
    save(stem.with_suffix('.image-hash.bin'),raw)
    require(len(raw)==44,'Abnormal direct icon readback report length.')
    magic,status,size=struct.unpack_from('<IiI',raw)
    require(phase in ('before','after'),'Unknown icon readback phase.')
    require(magic==0x41374948 and status==0 and size==record[phase+'_bytes'] and
            raw[12:].hex()==record[phase+'_sha256'],'The direct icon file readback SHA-256 does not match.')
    print(f'LIVE_CREATIVE_IMAGE_DIRECT_HASH_VERIFIED bytes={size} sha256={raw[12:].hex()}',flush=True)


def report(factory,name,stem):
    manifest,_=verified()
    raw=factory.run(payload(name),'a7creative.bin')
    save(stem.with_suffix('.bin'),raw)
    require(len(raw)==40+512*len(manifest['sectors']), 'Abnormal flash report length.')
    keys=('magic','action','status','error','capacity','header_ok','preimage','written','readback_ok','rollback_ok')
    result=dict(zip(keys,struct.unpack_from('<10i',raw)))
    save(stem.with_suffix('.json'),(json.dumps(result,indent=2)+'\n').encode())
    print('LIVE_CREATIVE_SECTOR_REPORT '+json.dumps(result),flush=True)
    require(result['magic']==0x41374346 and result['action']==('read','write','restore').index(name) and
            result['status']==1 and result['error']==0 and result['capacity']==300*1024*1024 and
            result['header_ok']==1 and result['readback_ok']==1, 'The sector operation failed; the complete readback report has been saved.')
    if name!='read':
        require(raw[40:]==(OUT/('after.bin' if name=='write' else 'before.bin')).read_bytes(), 'The sector readback does not match.')
    return result,raw[40:]


def perform(camera,factory,action):
    directory=LAB/'creative-live'
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    stem=directory/f'{action}-{time.time_ns()}'
    manifest,_=verified()
    if action=='inspect':
        raw=factory.run(inspect_payload(),'a7inspect.bin')
        save(stem.with_suffix('.inspect.bin'),raw)
        require(len(raw)==2556,'Abnormal code diagnostic report length.')
        head=struct.unpack_from('<4I',raw)
        print('LIVE_CREATIVE_MEMORY_LAYOUT '+json.dumps(dict(zip(('magic','base','status','count'),head))),flush=True)
        print('LIVE_CREATIVE_MEMORY_CODE sha256='+sha(raw[56:714]),flush=True)
        print('LIVE_CREATIVE_MEMORY_HOOK '+raw[716:720].hex()+' INIT '+raw[720:724].hex(),flush=True)
        print('LIVE_CREATIVE_MEMORY_CREATE '+raw[2552:2556].hex(),flush=True)
        english=factory.contents('/usr/share/app/string_english.uxc',maximum=manifest['files']['/share/app/string_english.uxc']['after_bytes']+16)
        save(stem.with_suffix('.english.uxc'),english)
        print(f'LIVE_CREATIVE_ENGLISH bytes={len(english)} sha256={sha(english)}',flush=True)
        print(f'LIVE_CREATIVE_INSPECTION_SAVED {stem}',flush=True)
        return
    if action in ('flash','fix','identity','icons','icons-list','icons-display','icons-belt'):
        settings=camera.getBackupPresetData(True)
        backup=BackupFile(io.BytesIO(settings))
        require(backup.revision==4 and backup.size==len(settings), 'The settings backup is incomplete.')
        save(stem.with_suffix('.settings.bin'),settings)
        expected=EXPECTED if action=='flash' else {k:EXPECTED[k] for k in (0x0107075e,0x01070a11,0x01070a17,0x01070a1d)}
        require(all(backup.getProperty(k).data==v for k,v in expected.items()), 'The recipe in the camera body does not match the measured configuration.')
        if action in ('identity','icons','icons-list','icons-display','icons-belt'):
            # Both full file preimages and the running previous helper are required.
            # The sector payload independently checks every changed sector again.
            previous=None
            for path in (manifest['files'] if action in ('icons','icons-list','icons-display','icons-belt') else ('/lib/viewUnified2.so','/lib/CautionConfig.so')):
                record=manifest['files'][path]
                if path=='/share/app/image_cmn_43.uxc':
                    direct_image_hash(factory,record,stem,phase='before')
                    continue
                data=factory.contents('/usr'+path,maximum=record['before_bytes']+16)
                require(len(data)==record['before_bytes'] and sha(data)==record['before_sha256'],
                        'The file in the camera body is not the previous version this fix requires: '+path)
                save(stem.with_name(stem.name+'-'+path.rsplit('/',1)[-1]+'.before'),data)
                if path.endswith('viewUnified2.so'):previous=data
            native=factory.run(inspect_payload(),'a7inspect.bin')
            save(stem.with_suffix('.memory-before.bin'),native)
            require(len(native)==2556 and struct.unpack_from('<4I',native)[2:]==(3,20) and
                    native[56:714]==previous[0x5b98dc:0x5b9b6e], 'Running memory does not match the verified version from before the update.')
            report(factory,'write',stem)
            print(f'LIVE_CREATIVE_{action.upper()}_READBACK_VERIFIED image_sha256={manifest["image_sha256"]}',flush=True)
            return
        if action=='fix':
            native=factory.run(inspect_payload(),'a7inspect.bin')
            save(stem.with_suffix('.memory-before.bin'),native)
            previous=(LAB/'creative-v1/viewUnified2.so').read_bytes()
            prior=json.loads((LAB/'creative-v1/manifest.json').read_text())
            require(sha(previous)==prior['files']['/lib/viewUnified2.so']['after_sha256'], 'Backup verification of the previous-version library failed.')
            require(len(native)==2556 and struct.unpack_from('<4I',native)[2:]==(3,19) and
                    native[56:714]==previous[0x5b98dc:0x5b9b6e], 'Running memory does not match the located previous-version state.')
            report(factory,'write',stem)
            print(f'LIVE_CREATIVE_FIX_READBACK_VERIFIED image_sha256={manifest["image_sha256"]}',flush=True)
            return
        # Require the actual RAM entry's UI dispatch witness before the first installation.
        native=factory.run(menu_payload('inspect'),'a7menu.bin')
        save(stem.with_suffix('.ram-before.bin'),native)
        require(len(native)==48, 'The stock menu call report is missing.')
        values=struct.unpack('<11Ii',native)
        require(values[0]==0x41374d54 and values[1:3]==(1,2) and values[6]==20 and
                values[7]>0 and values[8:12]==(98,3,3,0), 'No on-camera selection record of the added entry was confirmed.')
        restored=factory.run(menu_payload('restore'),'a7menu.bin')
        save(stem.with_suffix('.ram-restored.bin'),restored)
        require(len(restored)==48 and struct.unpack('<11Ii',restored)[1:3]==(2,3) and
                struct.unpack('<11Ii',restored)[5:7]==(0,19) and struct.unpack('<11Ii',restored)[11]==0,
                'The temporary memory patch has not been restored.')
        print('LIVE_RAM_EXPERIMENT_RESTORED',flush=True)
        report(factory,'write',stem)
        print(f'LIVE_CREATIVE_FLASH_READBACK_VERIFIED image_sha256={manifest["image_sha256"]}',flush=True)
    elif action=='restore':
        report(factory,'restore',stem)
        print('LIVE_CREATIVE_ORIGINAL_SECTORS_RESTORED',flush=True)
    else:
        result,data=report(factory,'read',stem)
        if action=='verify':
            require(data==(OUT/'after.bin').read_bytes(), 'The sectors in the camera body are not the Creative Style patch.')
            view_bytes=None
            for path,record in manifest['files'].items():
                if path=='/share/app/image_cmn_43.uxc':
                    # The camera can retain pre-update resource-header pages even
                    # after power cycling. Hash the ENTIRE file using O_DIRECT;
                    # do not mask differences or patch bytes before hashing.
                    direct_image_hash(factory,record,stem)
                    continue
                contents=factory.contents('/usr'+path,maximum=record['after_bytes']+16)
                if len(contents)!=record['after_bytes'] or sha(contents)!=record['after_sha256']:
                    save(stem.with_name(stem.name+'-'+path.rsplit('/',1)[-1]+'.mismatch'),contents)
                    print(f'LIVE_CREATIVE_FILE_MISMATCH {path} bytes={len(contents)} sha256={sha(contents)}',flush=True)
                require(len(contents)==record['after_bytes'] and sha(contents)==record['after_sha256'],
                        f'File verification after reboot does not match: {path}')
                if path=='/lib/viewUnified2.so':view_bytes=contents
                print(f'LIVE_CREATIVE_FILE_VERIFIED {path} sha256={sha(contents)}',flush=True)
            if OUT.name in ('creative-v2','creative-v3','creative-icons','creative-icons-list','creative-icons-display','creative-icons-belt'):
                native=factory.run(inspect_payload(),'a7inspect.bin')
                save(stem.with_suffix('.memory.bin'),native)
                require(len(native)==2556 and struct.unpack_from('<4I',native)[2:]==(3,20) and
                        native[56:714]==view_bytes[0x5b98dc:0x5b9b6e] and
                        native[716:720]==view_bytes[0x5b9fba:0x5b9fbe] and
                        native[2552:2556]==view_bytes[0x5bb266:0x5bb26a], 'The running code or the menu count does not match.')
                entry=struct.unpack_from('<10I',native,724+190*4)
                require(entry[2:4]==(98,0x0204ed84),'The added menu record does not match.')
                if OUT.name in ('creative-icons','creative-icons-list','creative-icons-display','creative-icons-belt'):
                    expected_icons=(0x0205c87e,0x0205c823) if OUT.name in ('creative-icons-display','creative-icons-belt') else (0x0205c049,0x0205c04a)
                    require((entry[4],entry[8])==expected_icons,'The RW large/small icon references do not match.')
                    print('LIVE_CREATIVE_RW_ICON_REFERENCES_VERIFIED',flush=True)
                if OUT.name in ('creative-icons-display','creative-icons-belt'):
                    display=factory.run(display_inspect_payload(),'a7display.bin')
                    save(stem.with_suffix('.display.bin'),display)
                    require(len(display)==20 and struct.unpack_from('<I',display)[0]==0x41374449 and
                            struct.unpack_from('<I',display,8)[0]==1 and
                            display[12:16]==view_bytes[0x5b9e36:0x5b9e3a] and
                            display[16:20]==view_bytes[0x5bb998:0x5bb99c],
                            'The display path is not fully loaded yet; power-cycle and restart, then read back.')
                    print('LIVE_CREATIVE_DISPLAY_HOOKS_VERIFIED',flush=True)
                if OUT.name=='creative-icons-belt':
                    require(entry[6]==359,'The left-side list icon number has not been loaded as RW yet.')
                    print('LIVE_CREATIVE_BELT_INDEX_VERIFIED index=359',flush=True)
                settings=camera.getBackupPresetData(True)
                backup=BackupFile(io.BytesIO(settings))
                require(backup.revision==4 and backup.size==len(settings),'The settings backup after reboot is incomplete.')
                save(stem.with_suffix('.settings.bin'),settings)
                require(all(backup.getProperty(k).data==v for k,v in EXPECTED.items()), 'The saved recipe parameters after reboot do not match.')
                print('LIVE_CREATIVE_RUNTIME_MENU_AND_RECIPE_VERIFIED count=20 id=98 style_box=3 C=1 S=-1 H=-1',flush=True)
                if OUT.name in ('creative-v3','creative-icons','creative-icons-list','creative-icons-display','creative-icons-belt'):
                    identity=factory.run(identity_inspect_payload(),'a7identity.bin')
                    save(stem.with_suffix('.identity.bin'),identity)
                    require(len(identity)==28 and struct.unpack_from('<I',identity)[0]==0x41374944 and
                            struct.unpack_from('<I',identity,12)[0]==7 and
                            identity[16:20]==view_bytes[0x5bb18e:0x5bb192] and
                            identity[20:24]==view_bytes[0x5bb9de:0x5bb9e2] and
                            struct.unpack_from('<I',identity,24)[0]==0x0204ed84,
                            'The name or cursor restore logic is not loaded yet; fully power-cycle and restart, then verify again.')
                    print('LIVE_CREATIVE_IDENTITY_RUNTIME_VERIFIED cursor_hooks=2 fn_resource=0x0204ed84',flush=True)
            print('LIVE_CREATIVE_REBOOT_VERIFIED',flush=True)
