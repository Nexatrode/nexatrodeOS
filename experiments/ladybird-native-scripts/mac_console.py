"""Read only the Mac console lock flag, without logging console-user details."""
import plistlib,subprocess,time
_checked=0.0
_locked=None
def locked(force=False):
    global _checked,_locked
    now=time.monotonic()
    if not force and now-_checked<1:return _locked
    _checked=now
    try:
        result=subprocess.run(['/usr/sbin/ioreg','-n','Root','-d1','-a'],capture_output=True,timeout=5,check=True)
        rows=plistlib.loads(result.stdout)
        if isinstance(rows,dict):rows=[rows]
        _locked=next((row['IOConsoleLocked'] for row in rows if isinstance(row,dict) and isinstance(row.get('IOConsoleLocked'),bool)),None)
    except (OSError,ValueError,subprocess.SubprocessError):_locked=None
    return _locked
