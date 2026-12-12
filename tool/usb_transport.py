"""Direct Windows/Linux libusb transport. Importing does not enumerate USB.

Normal mode requires explicit consent to switch. No payload or write retry is
performed here; the caller owns one authenticated session and its transaction.
"""
from contextlib import contextmanager
import importlib.util
from pathlib import Path
import struct
import sys
import time

VENDOR, NORMAL, SERVICE = 0x054c, 0x0c02, 0x0336
BUILD = b'37114_13.2026020901'


def dependencies():
    vendor = Path(__file__).resolve().parent/'vendor'
    if vendor.is_dir() and str(vendor) not in sys.path:
        sys.path.insert(0,str(vendor))
    return {name: importlib.util.find_spec(name) is not None
            for name in ('usb','libusb_package','Cryptodome','pmca')}


class TransportError(RuntimeError):
    pass


def runtime_check():
    """Check bundled native libraries only. Never call find/list/open devices."""
    if not all(dependencies().values()): raise TransportError('USB dependencies missing')
    import libusb_package
    from Cryptodome.Hash import SHA1
    from pmca.usb.sony import SonySenserAuthDevice
    from pmca.usb.driver.generic.libusb import UsbBackend
    if libusb_package.get_libusb1_backend() is None: raise TransportError('libusb library unavailable')
    assert SHA1.new(b'abc').hexdigest() == 'a9993e364706816aba3e25717850c26c9cd0d89d'
    return dict(libusb_loaded=True, crypto_loaded=True, protocol_imported=True, devices_enumerated=False)


def usb_error(error):
    return TransportError('Cannot open the camera USB interface. On Windows, 054C:0C02 (mass storage) and '
        '054C:0336 (Sony USB Device) each need a libusb-compatible driver; close other software using the camera. '
        'The tool does not replace drivers or retry writes. Cause: '+str(error))


class Factory:
    missing = (0,0x10000006)
    prefix = '/tmp/jiritsu/'

    def __init__(self,camera):
        self.camera = camera

    def call(self,code,data=b'',maximum=32*1024*1024):
        class Response(bytearray):
            def write(self,raw):
                if len(self)+len(raw)>maximum: raise TransportError('Maintenance response exceeds the limit')
                self.extend(raw)
        reply=Response()
        result,_=self.camera.dev.sendSenserPacket(0x40,struct.pack('<HH',0x1001,code)+data,reply)
        status=struct.unpack_from('<I',reply)[0] if len(reply)>=4 else None
        return (result,status),bytes(reply[4:])

    def read(self,path,maximum=32*1024*1024):
        if not path.startswith('/') or '\0' in path: raise ValueError('Invalid camera path')
        return self.call(0x4008,b'\x01\0\0/..'+path.encode('ascii')+b'\0',maximum)

    def contents(self,path,maximum=32*1024*1024):
        status,raw=self.read(path,maximum)
        if status!=(0,0): raise TransportError(f'Camera file read failed: {path} {status}')
        return raw

    def checked(self,code,data=b''):
        status,raw=self.call(code,data)
        if status!=(0,0): raise TransportError(f'Maintenance command failed: {code:#x} {status}')
        return raw

    def run(self,payload,report):
        if not report.isascii() or not report.replace('.','').isalnum(): raise ValueError('Invalid report name')
        names=('libJit.so',report)
        self.checked(0x4002,b'\0\0')
        for name in names:
            if self.read(self.prefix+name)[0]!=self.missing:
                raise TransportError('An uncleaned task already exists on the camera; stopping, cannot overwrite: '+name)
        try:
            self.checked(0x000f,b'\0libJit.so\0')
            self.checked(0x0010,b'\0\xff\0'+payload)
            return self.contents(self.prefix+report)
        finally:
            # A disconnect propagates; it never initiates a new authentication.
            for name in names:
                status,_=self.read(self.prefix+name)
                if status==(0,0):
                    self.checked(0x000f,b'\0'+name.encode()+b'\0')
                    self.checked(0x0012,b'\0\xff')
                    status,_=self.read(self.prefix+name)
                if status!=self.missing: raise TransportError('Temporary file cleanup not confirmed: '+name)


class LibusbAdapter:
    def __init__(self):
        missing=[n for n,ok in dependencies().items() if not ok]
        if missing: raise TransportError('USB dependencies not installed: '+', '.join(missing))
        import usb.core
        import usb.util
        import libusb_package
        self.core,self.util=usb.core,usb.util
        self.backend=libusb_package.get_libusb1_backend()
        if self.backend is None: raise TransportError('libusb dynamic library not loaded')

    def list(self):
        try:
            return [d for d in self.core.find(find_all=True,idVendor=VENDOR,backend=self.backend)
                    if d.idProduct in (NORMAL,SERVICE)]
        except self.core.USBError as error: raise usb_error(error) from error

    def open(self,device):
        from pmca.usb.driver.generic import GenericUsbDriver,MscBbbDriver,MscCbiDriver
        from pmca.usb.driver.generic.libusb import UsbBackend
        try:
            interface=device.get_active_configuration()[(0,0)]
            expected=8 if device.idProduct==NORMAL else 255
            if interface.bInterfaceClass!=expected: raise TransportError('USB interface class mismatch')
            # Use only the current interface; never a whole-device reset.
            if sys.platform.startswith('linux') and device.is_kernel_driver_active(0):
                device.detach_kernel_driver(0)
            self.util.claim_interface(device,0)
            class Backend(UsbBackend):
                def reset(self): pass
            backend=Backend(device)
            if device.idProduct==NORMAL:
                if interface.bInterfaceProtocol==0x50: cls=MscBbbDriver
                elif interface.bInterfaceProtocol in (0,1): cls=MscCbiDriver
                else: raise TransportError('This mass storage protocol is not supported')
            else: cls=GenericUsbDriver
            driver=cls(backend)
            device.default_timeout=12000
            return driver
        except Exception as error:
            self.close(device)
            if isinstance(error,self.core.USBError): raise usb_error(error) from error
            raise

    def close(self,device):
        self.util.dispose_resources(device)

    def normal_identity(self,driver):
        from pmca.usb import MscDevice
        from pmca.usb.sony import SonyExtCmdCamera,SonyMscExtCmdDevice,isSonyMscCamera
        if not isSonyMscCamera(MscDevice(driver).getDeviceInfo()): raise TransportError('The device is not a Sony camera')
        info=SonyExtCmdCamera(SonyMscExtCmdDevice(driver)).getCameraInfo()
        if info.modelName!='ILCE-7M3': raise TransportError('Only ILCE-7M3 is supported')

    def authenticate(self,driver):
        from pmca.usb.sony import SonySenserAuthDevice
        auth=SonySenserAuthDevice(driver)
        auth.start()
        try: auth.authenticate()
        except Exception:
            auth.stop()
            raise
        return auth

    def camera(self,driver):
        from pmca.usb.sony import SonySenserCamera,SonySenserDevice
        return SonySenserCamera(SonySenserDevice(driver))


@contextmanager
def connect(*,allow_switch=False,adapter=None,progress=lambda message:None,timeout=40):
    adapter=adapter or LibusbAdapter()
    devices=adapter.list()
    if len(devices)!=1: raise TransportError('Connect exactly one A7M3; current number of targets: '+str(len(devices)))
    device=devices[0]
    if device.idProduct==NORMAL:
        if not allow_switch: raise TransportError('The camera is in mass storage mode; switching to service mode must be explicitly allowed first')
        if sys.platform=='darwin': raise TransportError('Mass storage mode on Mac still needs the UTM handover; this entry only accepts a Sony service device already handed back to the Mac')
        driver=adapter.open(device)
        try:
            adapter.normal_identity(driver)
            progress('ILCE-7M3 verified; switching to service mode')
            adapter.authenticate(driver)
            # Do not stop authentication here: that reverses the mode switch.
        finally: adapter.close(device)
        del driver
        deadline=time.monotonic()+timeout
        while True:
            found=adapter.list()
            if len(found)>1: raise TransportError('Multiple target devices appeared during the switch; stopping')
            if found and found[0].idProduct==SERVICE:
                device=found[0];break
            if time.monotonic()>=deadline:
                raise TransportError('Timed out waiting for Sony USB Device; check the 054C:0336 driver. The switch is not repeated automatically')
            time.sleep(.1)
    driver=adapter.open(device)
    auth=None
    try:
        auth=adapter.authenticate(driver)
        camera=adapter.camera(driver)
        factory=Factory(camera)
        if bytes(camera.readBackup(0x3e0005))!=b'ILCE-7M3'+bytes(8) or factory.contents('/version.txt')!=BUILD:
            raise TransportError('The maintenance mode model or internal version is not a matching A7M3 4.04')
        progress('Service mode model and 4.04 build number verified')
        yield camera,factory
    finally:
        try:
            if auth is not None: auth.stop()
        finally: adapter.close(device)
