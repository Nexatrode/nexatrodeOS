#!/usr/bin/env python3
"""Build and record the public CNode-18 SDK overlay for mobile Ladybird."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
BOARD = "qemu_virt_aarch64_el1"
CONFIG = "smp-debug"
OVERLAY_MANIFEST = "ladybird-sdk-overlay.json"
PRE_MEMORY_OPTION_BUILDER_SHA256 = "4334dfd078de18924c8132c161abfe7dea17f08351b41ee12f5ace05552302de"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def validate_sdk_config(config: dict) -> tuple[int, int]:
    bits = int(config.get("ROOT_CNODE_SIZE_BITS", 0))
    cores = int(config.get("MAX_NUM_NODES", 0))
    if bits < 18:
        raise ValueError(f"Ladybird phone SDK requires CNode-18 or larger (found {bits})")
    if cores < 4:
        raise ValueError(f"Ladybird phone SDK requires four CPU cores (found {cores})")
    return bits, cores


def sdk_manifest(sdk_build: Path) -> dict:
    sdk = sdk_build / "sdk"
    config_path = sdk / "board" / BOARD / CONFIG / "include/kernel/gen_config.json"
    microkit = sdk / "bin/microkit"
    if not config_path.is_file() or not microkit.is_file():
        raise ValueError(f"Ladybird SDK output is incomplete: {sdk}")
    bits, cores = validate_sdk_config(json.loads(config_path.read_text()))
    return {
        "sdk_root_cnode_size_bits": bits,
        "sdk_max_num_nodes": cores,
        "sdk_config_sha256": digest(config_path),
        "composer_sha256": digest(microkit),
        "sdk_builder_sha256": digest(ROOT / "experiments/hvf-smp/build.py"),
        "sdk_path": str(sdk.resolve()),
    }


def validate_overlay_inputs(inputs: Path) -> dict:
    """Verify every public input link against the overlay's recorded target."""
    inputs = Path(inputs).resolve(strict=True)
    output = inputs.parent
    manifest_path = output / OVERLAY_MANIFEST
    if inputs.name != "inputs" or not manifest_path.is_file():
        raise ValueError(f"Missing Ladybird SDK overlay provenance beside {inputs}")
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("format") != "nexatrode-mobile-ladybird-sdk-overlay-v1":
        raise ValueError("Unsupported Ladybird SDK overlay manifest")
    links = manifest.get("links")
    required = {
        "inputs/sdk", "inputs/pds", "inputs/sel4-install", "inputs/template.plist",
        "sddf-personal-os", "mbedtls-3.6.2",
    }
    if not isinstance(links, dict) or set(links) != required:
        raise ValueError("Ladybird SDK overlay manifest has an incomplete public-input list")
    for relative, target in links.items():
        link = output / relative
        if not link.is_symlink():
            raise ValueError(f"Ladybird SDK overlay input is not a symlink: {relative}")
        try:
            actual = link.resolve(strict=True)
            expected = Path(target).resolve(strict=True)
        except (OSError, RuntimeError) as error:
            raise ValueError(f"Ladybird SDK overlay input is missing: {relative}") from error
        if actual != expected:
            raise ValueError(f"Ladybird SDK overlay input does not match its recorded target: {relative}")

    sdk = output / "inputs/sdk"
    config_path = sdk / "board" / BOARD / CONFIG / "include/kernel/gen_config.json"
    composer_path = sdk / "bin/microkit"
    bits, cores = validate_sdk_config(json.loads(config_path.read_text()))
    if bits != manifest.get("sdk_root_cnode_size_bits") or cores != manifest.get("sdk_max_num_nodes"):
        raise ValueError("Ladybird SDK overlay configuration does not match its manifest")
    if digest(config_path) != manifest.get("sdk_config_sha256"):
        raise ValueError("Ladybird SDK configuration hash does not match its manifest")
    if digest(composer_path) != manifest.get("composer_sha256"):
        raise ValueError("Ladybird SDK composer hash does not match its manifest")
    # The previous pinned builder used the same four-core CNode-18 kernel
    # options and the upstream 2 GiB RAM default.
    builders = {digest(ROOT / "experiments/hvf-smp/build.py"), PRE_MEMORY_OPTION_BUILDER_SHA256}
    if manifest.get("sdk_builder_sha256") not in builders:
        raise ValueError("Ladybird SDK builder hash does not match its manifest")
    return manifest


def assemble_overlay(base_inputs: Path, sdk_build: Path, output: Path) -> dict:
    base_inputs = base_inputs.resolve()
    sdk_build = sdk_build.resolve()
    output = output.resolve()
    sdk_info = sdk_manifest(sdk_build)
    required = {
        "pds": base_inputs / "pds",
        "sel4-install": base_inputs / "sel4-install",
        "template.plist": base_inputs / "template.plist",
        "sddf-personal-os": base_inputs.parent / "sddf-personal-os",
        "mbedtls-3.6.2": base_inputs.parent / "mbedtls-3.6.2",
    }
    for name, path in required.items():
        if not path.exists():
            raise ValueError(f"Missing public SDK input {name}: {path}")

    output.mkdir(parents=True, exist_ok=True)
    inputs = output / "inputs"
    inputs.mkdir(exist_ok=True)
    links = {
        inputs / "sdk": Path(sdk_info["sdk_path"]),
        inputs / "pds": required["pds"].resolve(),
        inputs / "sel4-install": required["sel4-install"].resolve(),
        inputs / "template.plist": required["template.plist"].resolve(),
        output / "sddf-personal-os": required["sddf-personal-os"].resolve(),
        output / "mbedtls-3.6.2": required["mbedtls-3.6.2"].resolve(),
    }
    manifest = {
        "format": "nexatrode-mobile-ladybird-sdk-overlay-v1",
        **sdk_info,
        "public_input_bundle": "caller-provided UTM SDK inputs; no installation manifest or VM disk read",
        "links": {str(path.relative_to(output)): str(target) for path, target in links.items()},
    }
    manifest_path = output / OVERLAY_MANIFEST
    if manifest_path.exists():
        old = json.loads(manifest_path.read_text())
        if old != manifest:
            raise ValueError(f"SDK overlay provenance changed; choose a fresh output directory: {output}")
    for link, target in links.items():
        if link.is_symlink():
            if link.resolve() != target:
                raise ValueError(f"SDK overlay link points elsewhere: {link}")
        elif link.exists():
            raise ValueError(f"Refusing to replace a non-symlink SDK input: {link}")
        else:
            link.symlink_to(target, target_is_directory=target.is_dir())
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def prepare_mobile_inputs(base_inputs: Path, sdk_build: Path | None, output: Path,
                          build_sdk: bool = False) -> tuple[Path, dict]:
    """Prepare the Ladybird-specific inputs and return their build root."""
    base_inputs = Path(base_inputs).resolve()
    output = Path(output).resolve()
    sdk_build = Path(sdk_build).resolve()
    if not (sdk_build / "sdk").exists():
        if not build_sdk:
            raise ValueError(f"Ladybird SDK is missing at {sdk_build}; enable build_sdk to create it")
        if sdk_build.exists():
            raise ValueError(f"incomplete CNode-18 SDK output exists at {sdk_build}; choose a fresh SDK directory")
        subprocess.run([
            sys.executable, ROOT / "experiments/hvf-smp/build.py", "4",
            "--root-cnode-bits", "18", "--output", sdk_build,
        ], cwd=ROOT, check=True)
    manifest = assemble_overlay(base_inputs, sdk_build, output)
    return output / "inputs", manifest


def resolve_mobile_inputs(inputs: Path | None, ladybird: bool,
                          base_inputs: Path | None = None,
                          sdk_build: Path | None = None,
                          overlay_output: Path | None = None,
                          build_sdk: bool = False) -> tuple[Path, dict | None]:
    """Resolve either an existing input bundle or a fresh Ladybird overlay."""
    if base_inputs is not None:
        if not ladybird:
            raise ValueError("one-step SDK preparation requires --ladybird")
        if inputs is not None:
            raise ValueError("choose either --inputs or --ladybird-base-inputs")
        if overlay_output is None:
            raise ValueError("one-step SDK preparation requires an overlay output path")
        if sdk_build is None or overlay_output is None:
            raise ValueError("one-step SDK preparation requires SDK and overlay output paths")
        return prepare_mobile_inputs(base_inputs, sdk_build, overlay_output, build_sdk)
    if inputs is None:
        raise ValueError("--inputs is required unless --ladybird-base-inputs is provided")
    return Path(inputs).resolve(), None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True,
                        help="public UTM input bundle containing pds, sel4-install and template.plist")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "build/mobile-browser/ladybird-cnode18-env")
    parser.add_argument("--sdk-build", type=Path,
                        default=ROOT / "build/mobile-browser/ladybird-sdk-cnode18-4",
                        help="separately built four-core CNode-18 SDK")
    parser.add_argument("--build-sdk", action="store_true",
                        help="build the pinned four-core CNode-18 SDK when it is missing")
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "build/mobile-browser"):
        parser.error("overlay output must stay under this worktree's build/mobile-browser directory")
    try:
        _, manifest = prepare_mobile_inputs(args.inputs, args.sdk_build, output,
                                            build_sdk=args.build_sdk)
    except ValueError as error:
        parser.error(str(error))
    print(f"PASS mobile Ladybird SDK overlay: CNode-{manifest['sdk_root_cnode_size_bits']}, "
          f"{manifest['sdk_max_num_nodes']} cores, composer {manifest['composer_sha256']}")


if __name__ == "__main__":
    main()
