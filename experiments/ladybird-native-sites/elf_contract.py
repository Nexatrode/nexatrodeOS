"""ELF checks required before a native Ladybird image is composed."""

import shutil
import subprocess
from pathlib import Path


def require_initialized_setvar_symbols(elf: Path, symbols: tuple[str, ...]) -> None:
    """Ensure Microkit-patched addresses survive startup's BSS initialization."""
    tool = shutil.which("llvm-nm") or "/opt/homebrew/opt/llvm/bin/llvm-nm"
    if not Path(tool).is_file():
        raise RuntimeError("llvm-nm is required to validate Ladybird setvar slots")
    output = subprocess.check_output([tool, "-S", str(elf)], text=True)
    initialized = {
        fields[-1]
        for line in output.splitlines()
        if len(fields := line.split()) >= 4 and fields[-2] == "D"
    }
    missing = sorted(set(symbols) - initialized)
    if missing:
        raise RuntimeError(
            f"{elf.name}: Microkit setvar addresses must live in initialized data: {missing}"
        )
