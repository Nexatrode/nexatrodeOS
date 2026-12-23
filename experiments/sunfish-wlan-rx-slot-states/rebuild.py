"""Build the candidate twice into separate Cargo target directories and compare ELFs."""

from pathlib import Path
import subprocess

import verification as v


def main() -> None:
    before = v.sources()
    native = v.ROOT / ".cache/sunfish-wifi-build" / v.P.name / "native"
    def build(log: str) -> None:
        env = v.env()
        env["CARGO_TARGET_DIR"] = str(native)
        with (v.P / log).open("w") as output:
            subprocess.run(["bash", str(v.P / "target-only.sh")], cwd=v.ROOT,
                env=env, stdout=output, stderr=subprocess.STDOUT, check=True)

    build("target-build-check-a.log")
    elf = v.P / "native_startup_preflight.elf"
    first = v.sha(elf)
    build("target-build-check-b.log")
    second = v.sha(elf)
    assert before == v.sources(), "repository inputs changed during build"
    assert first == second, (first, second)
    print("Repeated candidate ELF builds match", first)


if __name__ == "__main__":
    main()
