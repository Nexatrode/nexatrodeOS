"""Additional candidate-specific audit. Preserve the standard stack and package checks."""
from pathlib import Path
import json, subprocess, tempfile, sys
p = Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else Path(__file__).resolve().parents[2]/".wifi/releases/native-wlan-stage-costs-v2"
src = p/"source/rust/src"
audit = (p/"receipt-stack.py").read_text()
extra = ["::wlan_ack_handoff","::wlan_ack_gate","::service_combined_tftp_step","wlan_receipt::costs::Ledger>::operation","wlan_receipt::costs::poll","wlan_receipt::costs::Ledger>::head"]
assert audit.count("['wlan_receipt::',") == 1
audit = audit.replace("['wlan_receipt::',", repr(extra)[:-1]+",'wlan_receipt::',")
with tempfile.TemporaryDirectory() as work:
    t = Path(work)
    (t/"audit.py").write_text(audit)
    subprocess.run(["python3","-B",t/"audit.py","--elf",p/"native_startup_preflight.elf","--output",p/"handoff-stack.json"],check=True)
    a = json.loads((p/"handoff-stack.json").read_text())
    for fragment in extra:
        hits = [v['bytes'] for name,v in a["selected_paths"].items() if fragment in name]
        print(fragment,hits)
        assert hits
    (t/"rate.rs").write_text('#[path="'+str(src/"qcom_wlan_data_receipt.rs")+'"] mod receipt;\n'+"""
use receipt::*;
fn main() {
    let h = u32::MAX as u64 - 5;
    started(0x5100, 22, &[0,3,0,1], h, 12);
    observed(0x5100,22,&[0,4,0,1],ACK_RX,Some(|| 12));
    observed(0x5100,22,&[0,4,0,1],ACK_APPLIED,Some(|| 32));
    started(0x5100, 22, &[0,3,0,2], h+100, 12);
    started(0x5100, 22, &[0,3,0,2], h+120, 12);
    started(0x5100, 22, &[0,3,0,4], h+140, 12);
    assert_eq!(rates(),[1,100,18,20,62,100]);
}
""")
    subprocess.run(["rustc","+nightly-2026-09-25","--edition=2024","-A","dead_code",t/"rate.rs","-o",t/"rate"],check=True)
    subprocess.run([t/"rate"],check=True)
    print("Timing sums, rollover, repeat and gap checks passed")
