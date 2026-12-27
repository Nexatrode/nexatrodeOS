"""Prepare a private, offline build of the staged Sunfish sources."""
from pathlib import Path
from hashlib import sha256
import shutil
import subprocess

root = Path(__file__).resolve().parents[2]
parent = root / ".wifi/releases/native-wlan-stage-costs-v2"
out = parent.with_name("native-wlan-main-checkpoint-v2")
if sha256((parent / "fastboot.img").read_bytes()).hexdigest() != "6f05520bf261de5f580b2fe7af5348d0e627b912ad91d3870166c66852a80cf3":
    raise SystemExit("Unexpected parent image")
if (parent / "features.txt").read_bytes() != Path(__file__).with_name("features.txt").read_bytes():
    raise SystemExit("Unexpected feature profile")
out.mkdir(mode=0o700)
for item in parent.iterdir():
    if item.name in ("sdk", "loader-checkpoint-source", "loader-relocated-build"):
        (out / item.name).symlink_to(item.resolve(strict=True))
    elif item.name == "tool-bin":
        shutil.copytree(item, out / item.name, symlinks=True)
    elif item.suffix in (".py", ".sh", ".system", ".sb", ".txt", ".json") and item.name not in (
        "report.txt", "manifest.json", "handoff-stack.json", "receipt-stack-audit.json",
        "inline-codegen.json", "final-capability-audit.json", "packed-spec.json",
        "owner-build.json", "irq-build.json", "capability-command.json"):
        dest = out / item.name
        shutil.copy2(item, dest)
        if item.suffix == ".sh":
            dest.write_text(dest.read_text().replace(parent.name, out.name))

src = out / "source"
paths = subprocess.check_output(["git", "ls-files", "-z", "rust/src", "rust/targets",
    "rust/Cargo.toml", "rust/Cargo.lock", "rust/rust-toolchain.toml", "tests"], cwd=root)
subprocess.run(["git", "checkout-index", "-z", "--stdin", f"--prefix={src}/"],
               input=paths, cwd=root, check=True)
for path in ("rust/build", "rust/vendor", "rust/walletcore-core", "platforms", "experiments"):
    (src / path).symlink_to(root / path)
print(out)
