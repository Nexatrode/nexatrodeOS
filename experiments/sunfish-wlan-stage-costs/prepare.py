"""Attribute checked GLINK work to complete adjacent WLAN DATA intervals."""

import hashlib
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sunfish-wlan-ack-phases"))
from prepare import ROOT, patch

PARENT = ROOT / ".wifi/releases/native-wlan-ack-handoff-v2"
RELEASE = PARENT.with_name("native-wlan-stage-costs-v2")
PARENT_SHA = "883d195e1ed4adc545e7350bd5b992ae1cadb9f37e2d51bdc1cdde72852ea627"


def main() -> None:
    if hashlib.sha256((PARENT / "fastboot.img").read_bytes()).hexdigest() != PARENT_SHA:
        raise RuntimeError("Unexpected parent image")
    if RELEASE.exists():
        raise FileExistsError(RELEASE)
    subprocess.run(["cp", "-cR", str(PARENT), str(RELEASE)], check=True)
    for name in ("fastboot.img", "fastboot.sha256", "manifest.json", "native_startup_preflight.elf",
                 "finish-build.out", "tests.out", "verify-image.log"):
        (RELEASE / name).unlink(missing_ok=True)
    for name in ("target-only.sh", "pack-final.sh", "tests.sh"):
        path = RELEASE / name
        path.write_text(path.read_text().replace(PARENT.name, RELEASE.name))
    for name in ("verification.py", "source/tests/replay.rs", "source/tests/passive_panel.rs",
                 "source/rust/src/pixel_mpss_elf_publication_receipt.rs"):
        patch(RELEASE / name, "WLAN ACK HANDOFF", "WLAN STAGE COSTS")

    src = RELEASE / "source/rust/src"
    trace=src/"qcom_wlan_data_receipt.rs"
    (src/"qcom_wlan_stage_costs.rs").write_bytes(Path(__file__).with_name("cost.rs").read_bytes())
    patch(trace,"const SLOTS: usize = 4;",'''#[path="qcom_wlan_stage_costs.rs"]
pub mod costs;
const SLOTS: usize = 4;''')
    patch(trace,"        cycle.begin(key, peer, head as u32,",'''        costs::head(key,peer,head as u32);
        cycle.begin(key, peer, head as u32,''')
    patch(trace,"        CYCLES[slot].mark(kind, clock() as u32);",'''        let now=clock() as u32;
        CYCLES[slot].mark(kind, now);
        costs::ack(key,peer,kind,now);''')
    owner=src/"qcom_modem_owner.rs"
    anchor="            let rx = self.adapter.poll_receive(self.generation)?;"
    patch(owner,anchor,'''            #[cfg(feature="sunfish-wlan-elf-timing")]
            crate::qcom_glink_qmi::wlan_receipt::costs::poll(self.rmtfs_event_clock,false,false,false);
'''+anchor+'''
            #[cfg(feature="sunfish-wlan-elf-timing")]
            crate::qcom_glink_qmi::wlan_receipt::costs::poll(self.rmtfs_event_clock,true,
                matches!(rx,Receive::Idle),matches!(rx,Receive::Pending{..}));''')
    native=src/"sunfish_mpss_linux_transport_native.rs"
    cfg='        #[cfg(all(feature="sunfish-wlan-elf-timing",feature="sunfish-elf-admission-domain-phases"))]\n'
    patch(native,'        admission_category:usize,','        admission_category:usize,\n'+cfg+'        wlan_write:bool,')
    patch(native,'            category,\n/* ELF_ADMISSION_DOMAIN_END */','            category,\n'+cfg+'            (detail==Some(1)),\n/* ELF_ADMISSION_DOMAIN_END */')
    patch(native,'            4,\n/* ELF_ADMISSION_DOMAIN_END */','            4,\n'+cfg+'            false,\n/* ELF_ADMISSION_DOMAIN_END */')
    anchor='        let validation_clock=validation_clock.or(admission_phase_clock);'
    patch(native,anchor,anchor+'\n'+cfg+'''        let wlan_active=crate::qcom_glink_qmi::wlan_receipt::costs::active();
'''+cfg+'''        let original_observer=validation_clock.is_some();
'''+cfg+'''        let validation_clock=validation_clock.or(self.clock.filter(|_|wlan_active));''')
    anchor='                    use domain::RetainedDomainStage as S;'
    patch(native,anchor,cfg+'                    if !original_observer {return;}\n'+anchor)
    anchor='        if self.prearm_domain.active(){'
    patch(native,'/* REGISTRY_PHASES_BEGIN */\n        #[cfg(feature="sunfish-registry-validation-phases")]\n'+anchor,cfg+'''        if wlan_active {
            crate::qcom_glink_qmi::wlan_receipt::costs::operation(admission_category,wlan_write,
                &validation_samples,result.is_ok() && registry_clocks_match(self.clock,validation_clock));
        }
/* REGISTRY_PHASES_BEGIN */
        #[cfg(feature="sunfish-registry-validation-phases")]
'''+anchor)
    panel=src/"pixel_mpss_elf_publication_receipt.rs"
    t=panel.read_text()
    start=t.index('        row(4, "TRACE BAD BIG N')
    end=t.index('        let iw = transport.as_ref()',start)
    old=t[start:end]
    labels=[stage+' '+label for stage in ('HEAD','ACK','NEXT') for label in
            ('TICKS N PRE POST BODY CUR N','OBS CUR READ WRITE CTRL POLL NIO','POLL IDLE PART TICKS VAL BODY')]
    labels.append("PAIRS DROP BADIO CLOCK SAT BADPOLL")
    rows=''.join(f'            row({i+4}, "{label}", costs::row({i}));\n' for i,label in enumerate(labels))
    patch(panel,old,'''        if owner.tftp_wire_counts()[2]!=0 && owner.capacity_diagnostic().is_none() {
            use personal_os_rust_server::qcom_glink_qmi::wlan_receipt::costs;
'''+rows+'''        } else {
'''+old+'        }\n')

    from scope import scope
    scope(src,patch)

if __name__ == "__main__":
    main()
