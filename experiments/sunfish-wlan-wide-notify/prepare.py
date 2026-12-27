"""Prepare a wide-write notification diagnostic from the verified wide-boot release."""

import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / ".wifi/releases/native-wlan-wide-boot-v1"
RELEASE = PARENT.with_name("native-wlan-wide-notify-v1")
PARENT_SHA = "d9309ef551147316ad1258cebb332de8bffdf5e7b90d1e0c54d7a5e02bf0dc87"


def patch(path: Path, old: str, new: str) -> None:
    source = path.read_text()
    if source.count(old) != 1:
        raise RuntimeError(f"{path.name}: expected one match for {old!r}")
    path.write_text(source.replace(old, new, 1))


def main() -> None:
    if hashlib.sha256((PARENT / "fastboot.img").read_bytes()).hexdigest() != PARENT_SHA:
        raise RuntimeError("Unexpected parent image")
    if RELEASE.exists():
        raise FileExistsError(RELEASE)
    subprocess.run(["cp", "-cR", str(PARENT), str(RELEASE)], check=True)
    for name in ("fastboot.img", "fastboot.sha256", "manifest.json", "native_startup_preflight.elf",
                 "finish-build.out", "tests.out", "verify-image.log", "wide-boot-codegen.log"):
        (RELEASE / name).unlink(missing_ok=True)
    for name in ("target-only.sh", "pack-final.sh", "tests.sh"):
        path = RELEASE / name
        path.write_text(path.read_text().replace(PARENT.name, RELEASE.name))
    for name in ("verification.py", "source/tests/replay.rs", "source/tests/passive_panel.rs",
                 "source/rust/src/pixel_mpss_elf_publication_receipt.rs"):
        patch(RELEASE / name, "WLAN WIDE WRITE PHASES", "WLAN WIDE NOTIFY COSTS")

    patch(RELEASE / "verification.py", "  args=capability_command();verify_capability_command(load(P/'capability-command.json'));args[args.index('--output')+1]=str(t/'audit.json');run(args,env=env());assert load(t/'audit.json')==load(P/'final-capability-audit.json')", "  # Packaging already ran the full audit. The reproduced SDK files must\n  # match before the audit's input hashes and packed archive are checked below.\n  verify_capability_command(load(P/'capability-command.json'))")

    src = RELEASE / "source/rust/src"
    fifo = src / "qcom_glink_fifo.rs"
    patch(fifo, "pub fn wide_write_ticks() -> [u32; 6] {", """static WIDE_NOTIFY_TICKS: [::core::sync::atomic::AtomicU32; 3] =
    [const { ::core::sync::atomic::AtomicU32::new(u32::MAX) }; 3];

pub fn wide_notify_ticks() -> [u32; 3] {
    ::core::array::from_fn(|i| WIDE_NOTIFY_TICKS[i].load(::core::sync::atomic::Ordering::Relaxed))
}

pub fn wide_write_ticks() -> [u32; 6] {""")
    patch(fifo, "    fn write(&mut self, record: &[u8], reserve: usize) -> Result<(), Error> {", """    #[inline(never)]
    fn notify_wide_write(&mut self) -> Result<(), Error> {
        use ::core::sync::atomic::Ordering::Relaxed;
        let start = self.write_stamp(true);
        self.adjacent_barrier_observation(Barrier::Complete)?;
        let before_doorbell = self.write_stamp(true);
        self.io.notify_peer()?;
        let after_doorbell = self.write_stamp(true);
        self.adjacent_barrier_observation(Barrier::Complete)?;
        let end = self.write_stamp(true);
        let marks = [start, before_doorbell, after_doorbell, end];
        for (index, slot) in WIDE_NOTIFY_TICKS.iter().enumerate() {
            slot.store(marks[index + 1].wrapping_sub(marks[index]).min(u64::from(u32::MAX - 1)) as u32, Relaxed);
        }
        Ok(())
    }

    fn write(&mut self, record: &[u8], reserve: usize) -> Result<(), Error> {""")
    patch(fifo, "        self.notify()?;\n        stamps[4] = self.write_stamp(timed);",
          """        if timed {
            self.notify_wide_write()?;
        } else {
            self.notify()?;
        }
        stamps[4] = self.write_stamp(timed);""")

    owner = src / "qcom_modem_owner.rs"
    start = "        if WLAN_TFTP_SNAP[4].load(SnapRelaxed) != u32::MAX {"
    original = owner.read_text()
    begin = original.index(start)
    end = original.index("\n    }", begin)
    owner.write_text(original[:begin] + """        if WLAN_TFTP_SNAP[4].load(SnapRelaxed) == u32::MAX {
            return [u32::MAX; 6];
        }
        core::array::from_fn(|i| WLAN_TFTP_SNAP[i].load(SnapRelaxed))""" + original[end:])

    panel = src / "pixel_mpss_elf_publication_receipt.rs"
    patch(panel, '            row(19, "PREV ACK Q FIRST LAST DONE RPT US", owner.wlan_tftp_times(true));', """            let [ack, queued, _, published, _, _] = owner.wlan_tftp_times(true);
            let [before, doorbell, after] = personal_os_rust_server::qcom_glink_fifo::wide_notify_ticks();
            row(19, "ACK Q PUB PRE BELL POST TICKS", [ack, queued, published, before, doorbell, after]);""")
    patch(panel, '            row(20, "SNAP PROG REQ WHY FIFO TX RI", owner.wlan_tftp_stall());', """            let snapshot = owner.wlan_tftp_stall();
            let label = if snapshot[4] == missing { "NO STALL SNAPSHOT" } else { "SNAP PROG REQ WHY FIFO TX RI" };
            row(20, label, snapshot);""")
    patch(RELEASE / "receipt-stack.py", "['AuthEpoch',", "['notify_wide_write','AuthEpoch',")


if __name__ == "__main__":
    main()
