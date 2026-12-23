"""Prepare a capture-only receive-slot snapshot build from the verified quiet-startup release."""

from pathlib import Path
import hashlib
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / ".wifi/releases/native-wlan-startup-quiet-v1"
RELEASE = ROOT / ".wifi/releases/native-wlan-rx-slot-states-v1"
PARENT_MANIFEST = "6557adeec1102251fe268fb74d357969cd04dc9f65a5a399d49542b7dc5d235f"
OLD_NAME = "native-wlan-startup-quiet-v1"
NEW_NAME = "native-wlan-rx-slot-states-v1"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    assert sha(PARENT / "manifest.json") == PARENT_MANIFEST
    if not RELEASE.exists():
        subprocess.run(["cp", "-cR", str(PARENT), str(RELEASE)], check=True)
    elif (RELEASE / "manifest.json").exists():
        raise RuntimeError("refusing to overwrite a sealed candidate")

    for name in ("target-only.sh", "pack-final.sh", "tests.sh"):
        path = RELEASE / name
        text = path.read_text()
        if OLD_NAME in text:
            path.write_text(text.replace(OLD_NAME, NEW_NAME))

    target_script = RELEASE / "target-only.sh"
    text = target_script.read_text()
    text = text.replace(
        'export CARGO_TARGET_DIR="/Volumes/untitled/sel4-personal-os/.cache/sunfish-wifi-build/'
        + NEW_NAME
        + '/native"',
        'export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-/Volumes/untitled/sel4-personal-os/.cache/sunfish-wifi-build/'
        + NEW_NAME
        + '/native}"',
    )
    target_script.write_text(text)
    (RELEASE / "rebuild.py").write_bytes((Path(__file__).resolve().parent / "rebuild.py").read_bytes())

    # finish-build.py launches a verification subprocess with `python -c` from
    # the repository root. Make the private release directory importable there.
    finish = RELEASE / "finish-build.py"
    finish_text = finish.read_text()
    old = "def command(args,log):\n with (p/log).open('w') as f:subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,check=True,env=v.env())"
    new = "def command(args,log,extra_env=None):\n environment=v.env();environment.update(extra_env or {})\n with (p/log).open('w') as f:subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,check=True,env=environment)"
    if new not in finish_text:
        assert finish_text.count(old) == 1
        finish_text = finish_text.replace(old, new)
    old_verify = "'],'verify-image.log')"
    new_verify = "'],'verify-image.log',{'PYTHONPATH':str(p)})"
    if new_verify not in finish_text:
        assert finish_text.count(old_verify) == 1
        finish_text = finish_text.replace(old_verify, new_verify)
    finish.write_text(finish_text)

    stale_manifest = RELEASE / "manifest.json"
    if stale_manifest.exists():
        assert sha(stale_manifest) == PARENT_MANIFEST
        stale_manifest.unlink()
    stale_sum = RELEASE / "fastboot.sha256"
    if stale_sum.exists():
        stale_sum.unlink()

    runtime = RELEASE / "source/rust/src/pixel_mpss_runtime.rs"
    text = runtime.read_text()
    needle = '        display.replace_line(29, "RESTART WHEN DONE");\n'
    addition = '''        #[cfg(feature = "sunfish-registry-grant-headers")]
        let rx_capacity_snapshot = match self.stage.as_ref() {
            Some(Stage::Services(owner)) if self.error != 0 && owner.capacity_diagnostic().is_some() => {
                Some(owner.receive_snapshot())
            }
            _ => None,
        };
        #[cfg(not(feature = "sunfish-registry-grant-headers"))]
        let rx_capacity_snapshot: Option<()> = None;
        if let Some(snapshot) = rx_capacity_snapshot {
            display.header_label(29, "RX STATE SERVICE REPLY");
            display.header_row(29, true, &[
                (snapshot.states, 8), (snapshot.services, 8), (snapshot.replies, 8),
            ]);
        } else {
            display.replace_line(29, "RESTART WHEN DONE");
        }
'''
    if addition not in text:
        assert text.count(needle) == 1
        text = text.replace(needle, addition)
        runtime.write_text(text)

    verification = RELEASE / "verification.py"
    text = verification.read_text()
    text = text.replace(
        "b'WLFW LIVE']:",
        "b'WLFW LIVE',b'RX STATE SERVICE REPLY']:",
    )
    verification.write_text(text)
    print(RELEASE)


if __name__ == "__main__":
    main()
