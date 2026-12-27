from pathlib import Path
import subprocess,tempfile
d=Path(__file__).resolve().parent
s=d.parents[1]/"rust/src"
assert (s/"qcom_wlan_stage_costs.rs").read_bytes()==(d/"cost.rs").read_bytes()
with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/"test.rs"
    src.write_text('#[path="'+str(s/"qcom_wlan_data_receipt.rs")+'"] mod receipt;\n'+(d/"replay.rs").read_text())
    subprocess.run(["rustc","+nightly-2026-09-25","--edition=2024","-A","dead_code",src,"-o",src.with_suffix("")],check=True)
    subprocess.run([src.with_suffix("")],check=True)
