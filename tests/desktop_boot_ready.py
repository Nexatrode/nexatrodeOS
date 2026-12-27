"""Structured readiness for disposable desktop profiles."""
import re,struct

APP_MAGIC = 0x4e584445534b3031


def boot_readiness_timeout_seconds(wrapped_session):
    """Allow the wrapped-session first boot to finish its full memory scrub."""
    return 600 if wrapped_session else 120

def gpu_serial_ready(text):
    """Only probe GPU shared memory after the guest service is initialized.

    A QMP pmemsave during CapDL construction can block the VM's startup path
    and turn an ordinary boot wait into a monitor timeout. The GPU ready marker
    is emitted after device negotiation and before the first presented frame.
    """
    return 'DESKTOP_GPU|READY|' in text

def locked_boot_serial_ready(text):
    """Accept a locked desktop boot without claiming protected apps are ready.

    A wrapped session intentionally leaves app frontends unstarted until the
    user unlocks. The compositor can still prove the lock screen is presented.
    """
    if any(marker in text for marker in ('DESKTOP_GPU|FAIL|', 'DISPLAY_AGENT|FAIL|',
                                         'VMFault', 'MON|ERROR', 'panicked at')):
        return False
    return all(marker in text for marker in (
        'SIMPLEX_SESSION|BOOT_LOCKED',
        'TRIO|LOCK_COMPLETE|',
        'DESKTOP|WORKSPACE_READY|',
        'DESKTOP_GPU|frame=',
    ))

def cpu_serial_ready(text):
    """CPU-profile readiness tolerates debug lines interleaved across cores.

    The supervised app shell can boot without emitting intact READY lines
    when concurrent debug writes interleave. Ladybird's frame-publication
    marker is emitted only after its initial local page has been painted into
    the app surface, so pair it with the browser READY prefix as a fallback.
    """
    return (('DESKTOP_APPS|READY|' in text and
             text.count('SLINT|FRAME_COPY_RAM_V1') >= 2) or
            ('BROWSER|READY' in text and
             'BROWSER|FRAME-PUBLISHED|rgb888' in text))

def browser_frame_address_from_report(report_path):
    """Resolve the browser frame from this composed CapDL map."""
    report=report_path.read_text(errors='replace')
    match=re.search(r"Page\(2 MiB\): 'frame_mr_browser_frame_000000000' @ 0x([0-9a-fA-F]+)",report)
    if not match:
        raise RuntimeError('composed CapDL report has no native browser frame')
    return int(match.group(1),16)

def cpu_boot_readiness(q, data, text, browser=False, browser_frame_address=None):
    """Prefer non-blocking serial evidence before probing guest memory.

    QMP memory snapshots can stall while the guest is under load. A serial
    frame marker is already sufficient proof that the CPU-rendered surface is
    live, so do not make that boot wait for pmemsave. Treat a transient QMP
    failure as not-ready and let the caller poll again for serial progress.
    """
    if cpu_serial_ready(text):
        return {'source':'serial-ready', 'browser':browser}
    # The startup loop first polls serial output without touching QMP. This
    # pass intentionally has no monitor object yet; only the caller's later
    # shared-memory probe can use one.
    if q is None:
        return None
    try:
        if cpu_shared_ready(q, data, browser, browser_frame_address):
            return {'source':'stable-cpu-app-surfaces', 'browser':browser}
    except RuntimeError:
        return None
    return None

def qemu_process_has_vm_uuid(tag, process_listing):
    """Recognize this UTM VM after its CLI start response has timed out."""
    return any(tag in line and 'qemu-aarch64-softmmu' in line
               for line in process_listing.splitlines())

def cpu_shared_ready(q, data, browser=False, browser_frame_address=None):
    """Read the actual CPU-rendered app surfaces instead of lossy SMP logs."""
    def read(address, size):
        path=data/'desktop-cpu-ready.bin'
        try:
            q.send('pmemsave',{'val':address,'size':size,'filename':str(path)})
            return path.read_bytes()
        finally:
            path.unlink(missing_ok=True)

    chat=struct.unpack('<Q',read(0x5fbb0000,8))[0]
    wallet=struct.unpack('<Q',read(0x5fbb2000,8))[0]
    if chat != APP_MAGIC or wallet != APP_MAGIC:
        return False
    if not browser:
        return True
    if browser_frame_address is None:
        raise ValueError('browser readiness requires the composed frame address')
    first=read(browser_frame_address,28)
    revision,width,height,stride,fmt,damage_y,damage_height=struct.unpack('<7I',first)
    after=struct.unpack('<I',read(browser_frame_address,4))[0]
    return bool(revision and not revision&1 and revision==after and
                width==1120 and 360<=height<=1040 and stride==width*3 and fmt==1 and
                damage_y<=height and damage_height<=height-damage_y)

def ready(gpu, after, chat, wallet):
    return (gpu[0] != 0 and not gpu[0]&1 and gpu[0] == after and
            gpu[2] >= 2 and gpu[13] == 0x4d4f5431 and
            1600 <= gpu[9] <= 3840 and 1200 <= gpu[10] <= 2160 and
            chat == wallet == APP_MAGIC)

def gpu_boot_state(q, data, locked=False):
    def read(address, size):
        path=data/'desktop-boot-state.bin'
        try:
            q.send('pmemsave',{'val':address,'size':size,'filename':str(path)})
            return path.read_bytes()
        finally:path.unlink(missing_ok=True)
    gpu=list(struct.unpack('<32I',read(0x5fba0000,128)))
    after=struct.unpack('<I',read(0x5fba0000,4))[0]
    chat=struct.unpack('<Q',read(0x5fbb0000,8))[0]
    wallet=struct.unpack('<Q',read(0x5fbb2000,8))[0]
    if locked:
        status=struct.unpack('<IIQQQIIQQQ',read(0x5fb93000,64))
        status_after=struct.unpack('<I',read(0x5fb93000,4))[0]
        ack=struct.unpack('<IIQQII',read(0x5fb94000,32))
        ack_after=struct.unpack('<I',read(0x5fb94000,4))[0]
        active=struct.unpack('<QQ',read(0x5fb95000,16))[1]
        covered=status[0] and not status[0]&1 and status[1]==1 and status[5]==2 and not status[6] and status[7]>0 and not active and not chat and not wallet and ack[0] and not ack[0]&1 and ack[1]==3 and ack[2]==status[2] and tuple(ack[4:6])==tuple(gpu[9:11])
        return dict(ready=bool(covered and status[0]==status_after and ack[0]==ack_after and gpu[0]==after and not gpu[0]&1 and gpu[2]>=2),gpu=gpu,locked=True,status=list(status),display_ack=list(ack),session_active=active,
                    chat_initialized=chat==APP_MAGIC,wallet_initialized=wallet==APP_MAGIC)
    return dict(ready=bool(ready(gpu,after,chat,wallet)),gpu=gpu,
                chat_initialized=chat==APP_MAGIC,wallet_initialized=wallet==APP_MAGIC)
