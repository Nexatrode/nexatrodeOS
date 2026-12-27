# SPDX-License-Identifier: BSD-2-Clause
"""Resolve mutable Homebrew aliases to the exact compiler recorded by a build."""
import hashlib
from pathlib import Path


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def candidates(path, cellar=Path('/opt/homebrew/Cellar')):
    path = Path(path)
    values = [path]
    rendered = str(path)
    if '/opt/llvm/bin/' in rendered or '/opt/homebrew/opt/llvm/bin/' in rendered:
        values.extend(sorted((cellar / 'llvm').glob('*/bin/' + path.name), reverse=True))
    elif rendered.endswith('/bin/' + path.name) and path.name in ('ld.lld', 'llvm-ar', 'llvm-ranlib'):
        for package in ('lld', 'llvm'):
            values.extend(sorted((cellar / package).glob('*/bin/' + path.name), reverse=True))
    return values


def resolve_pinned_tool(path, expected_sha256, cellar=Path('/opt/homebrew/Cellar')):
    """Return an installed tool whose bytes match the recorded fingerprint.

    Homebrew's ``opt`` and top-level ``bin`` entries move when packages update.
    Builds keep those canonical paths in their provenance; when an alias has
    moved, resolve only to an installed Cellar binary with the exact recorded
    digest. Never silently accept a newer compiler.
    """
    for candidate in candidates(path, Path(cellar)):
        if candidate.is_file() and _sha(candidate) == expected_sha256:
            return candidate
    raise FileNotFoundError(f'No installed tool matches {path} sha256={expected_sha256}')


def resolve_pinned_input(path, expected_sha256, cellar=Path('/opt/homebrew/Cellar')):
    """Validate an immutable build input, resolving only moved tool aliases."""
    path = Path(path)
    if path.is_file() and _sha(path) == expected_sha256:
        return path
    try:
        return resolve_pinned_tool(path, expected_sha256, cellar)
    except FileNotFoundError as error:
        raise AssertionError(f'Pinned build input changed: {path} sha256={expected_sha256}') from error


def manifest_tool(manifest, name, cellar=Path('/opt/homebrew/Cellar')):
    """Resolve a named compiler/linker from a build manifest's exact inputs."""
    import json

    data = json.loads(Path(manifest).read_text())
    records = {}
    for group in ('inputs', 'build_inputs', 'runtime_inputs', 'port_sources'):
        records.update(data.get(group, {}))
    matches = [(path, digest) for path, digest in records.items()
               if Path(path).name == name and
               ('/opt/llvm/bin/' in path or '/opt/homebrew/opt/llvm/bin/' in path
                or path.startswith('/opt/homebrew/bin/')
                or ('Cellar' in Path(path).parts and 'bin' in Path(path).parts))]
    for path, digest in matches:
        try:
            return resolve_pinned_tool(path, digest, cellar)
        except FileNotFoundError:
            continue
    if name == 'clang':
        # Some older stage manifests fingerprint clang++ but not the C driver.
        # Resolve its sibling from that exact LLVM Cellar version.
        cxx = manifest_tool(manifest, 'clang++', cellar)
        sibling = cxx.with_name('clang')
        if sibling.is_file():
            return sibling
    raise FileNotFoundError(f'No pinned {name} in {manifest}')
