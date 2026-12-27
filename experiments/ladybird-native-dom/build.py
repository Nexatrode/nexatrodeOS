#!/usr/bin/env python3
"""Link the first upstream bindings/DOM-collection migration, without fake DOM nodes."""
import argparse
import concurrent.futures
import hashlib
import json
import re
import subprocess
from pathlib import Path
from compile import flags
from generate import ROOT, STAGE

HERE = Path(__file__).resolve().parent
INTERFACES = ('NodeList', 'ExperimentalNode', 'ExperimentalDocument')

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def compile_source(pair):
    name, source = pair
    output = STAGE / 'runtime-objects' / (name + '.o')
    output.parent.mkdir(exist_ok=True)
    command = ['/opt/homebrew/opt/llvm/bin/clang++', *flags(), '-c', str(source), '-o', str(output)]
    output.with_suffix('.command.json').write_text(json.dumps(command, indent=2) + '\n')
    with output.with_suffix('.log').open('w') as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(output.with_suffix('.log').read_text()[-5000:])
    return output

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, default=Path.home() / 'github/ladybird',
                    help='Git checkout containing the pinned public Ladybird commit')
    denial = ap.add_mutually_exclusive_group()
    denial.add_argument('--denial-test', action='store_true')
    denial.add_argument('--named-property-denial-test', action='store_true')
    args = ap.parse_args()
    assert (STAGE / '.disposable-build').is_file()
    subprocess.run(['python3', str(HERE / 'prepare.py'), '--source', str(args.source)], check=True)
    subprocess.run(['python3', str(HERE / 'generate.py')], check=True)
    generation = json.loads((STAGE / 'generation.json').read_text())
    for name, expected in generation['files'].items():
        assert sha(STAGE / 'generated' / name) == expected, f'Generated binding changed: {name}'
    assert sha(STAGE / 'host-tools/bin/BindingsGenerator') == generation['generator_sha256']
    overlay_files = {p.relative_to(STAGE / 'overlay').as_posix() for p in (STAGE / 'overlay').rglob('*') if p.is_file()}
    expected_overlay = {f'LibWeb/DOM/{name}.{ext}' for name in ('ExperimentalNode', 'ExperimentalDocument') for ext in ('h', 'idl')}
    expected_overlay |= {
        'LibSync/RWLock.h',
        'LibCore/Timer.h',
        'LibIPC/Transport.h',
        'LibWeb/HTML/MessagePort.h',
    }
    assert overlay_files == expected_overlay, 'Unexpected native header override'
    for name in (f'LibWeb/DOM/{interface}.{extension}'
                 for interface in ('ExperimentalNode', 'ExperimentalDocument')
                 for extension in ('h', 'idl')):
        assert (STAGE / 'overlay' / name).read_bytes() == (HERE / Path(name).name).read_bytes(), name
    assert (STAGE / 'overlay/LibSync/RWLock.h').read_bytes() == (HERE / 'native_rwlock.h').read_bytes()
    assert (STAGE / 'overlay/LibCore/Timer.h').read_bytes() == (ROOT / 'experiments/ladybird-native-page/support/LibCore/Timer.h').read_bytes()
    assert (STAGE / 'overlay/LibIPC/Transport.h').read_bytes() == (HERE / 'native_ipc_transport_forward.h').read_bytes()
    message_port_source = (STAGE / 'source/Libraries/LibWeb/HTML/MessagePort.h').read_text()
    message_port_source = message_port_source.replace('#include <LibCore/Socket.h>', '')
    message_port_source = message_port_source.replace(
        '#include <LibIPC/Transport.h>',
        '#include <AK/OwnPtr.h>\n#include <LibIPC/Forward.h>',
    )
    assert (STAGE / 'overlay/LibWeb/HTML/MessagePort.h').read_text() == message_port_source
    subprocess.run(['python3', str(HERE / 'platform_adapter_test.py')], check=True)
    subprocess.run(['python3', str(HERE / 'compile.py')], check=True)
    web = ROOT / 'build/ladybird-native-web'
    baseline = json.loads((web / 'build.json').read_text())
    assert baseline['saved_data_used'] is baseline['storage'] is baseline['network'] is False
    for key in ('port_sources', 'inputs'):
        for name, expected in baseline[key].items():
            assert sha(Path(name)) == expected, name
    for name, expected in baseline['ported_files'].items():
        assert sha(web / 'port' / name) == expected, name
    vm_port = ROOT / 'build/ladybird-native-vm/port'
    compared_headers = 0
    for directory in ('AK', 'Libraries/LibJS', 'Libraries/LibGC', 'Libraries/LibUnicode', 'Libraries/LibRegex'):
        for p in (STAGE / 'source' / directory).rglob('*.h'):
            borrowed = vm_port / p.relative_to(STAGE / 'source')
            if borrowed.is_file():
                assert p.read_bytes() == borrowed.read_bytes(), f'Borrowed VM header ABI changed: {p}'
                compared_headers += 1
    assert compared_headers >= 500

    generated = STAGE / 'generated/LibWeb/Bindings'
    # Select whole, unedited upstream specializations; do not synthesize metadata
    # or create placeholder constructors for interfaces outside this profile.
    all_metadata = (generated / 'IntrinsicDefinitions.cpp').read_text()
    blocks = []
    for name in INTERFACES:
        pattern = r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<' + name + r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}'
        matches = re.findall(pattern, all_metadata, re.M | re.S)
        assert len(matches) == 1, name
        blocks += matches
    profile = STAGE / 'profile'
    profile.mkdir(exist_ok=True)
    text = '#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n'
    text += ''.join(f'#include <LibWeb/Bindings/{name}.h>\n' for name in INTERFACES)
    (profile / 'Intrinsics.cpp').write_text(text + 'namespace Web::Bindings {\n' + '\n'.join(blocks) + '\n}\n')

    # Window named-property semantics require a browsing context. Keep the rest
    # of PlatformObject unmodified, and explicitly fail closed if that unsupported
    # branch is ever used. Indexed NodeList behavior is real upstream code.
    platform = (STAGE / 'source/Libraries/LibWeb/Bindings/PlatformObject.cpp').read_text()
    start = platform.index('JS::ThrowCompletionOr<bool> PlatformObject::is_named_property_exposed_on_object(')
    end = platform.index('// https://webidl.spec.whatwg.org/#LegacyPlatformObjectGetOwnProperty', start)
    platform = platform[:start] + '''JS::ThrowCompletionOr<bool> PlatformObject::is_named_property_exposed_on_object(JS::PropertyKey const&) const
{
    printf("LIBWEB|DENY|named-platform-properties\\n");
    VERIFY_NOT_REACHED();
}

''' + platform[end:]
    platform = '#include <stdio.h>\n' + platform
    platform = platform.replace('#include <LibWeb/Bindings/Window.h>\n', '').replace('#include <LibWeb/HTML/Window.h>\n', '')
    (profile / 'PlatformObject.cpp').write_text(platform)

    probe = (ROOT / 'experiments/ladybird-native-web/probe.cpp').read_text()
    start = probe.index('static JS::Value wrap(JS::Realm&,size_t);')
    end = probe.index('static void collect(', start)
    probe = probe[:start] + f'#include "{HERE / "bridge.cpp.inc"}"\n' + probe[end:]
    old = 'auto& realm=*execution->realm;'
    assert probe.count(old) == 1
    probe = probe.replace(old, old + '\n    bindings_init(realm);')
    old = 'printf("LIBWEB|CHECK|HTML-entities-and-inline-JavaScript-mutation\\n");'
    assert probe.count(old) == 1
    probe = probe.replace(old, old + '\n    bindings_check(*vm,realm);')
    old = 'printf("LIBWEB|CHECK|implied-elements-malformed-repair-and-stale-handle-denial\\n");'
    assert probe.count(old) == 1
    probe = probe.replace(old, old + '\n    bindings_stale_check(*vm,realm);')
    probe = probe.replace('experimental-tree-host\\n', 'generated-WebIDL-and-transitional-tree\\n')
    probe = probe.replace('// Real upstream LibWeb HTML tree builder -> bounded experimental tree host ->\n// real LibJS. This host is NOT Web::DOM, WebIDL bindings, layout or a browser.',
        '// Real HTML parser + generated WebIDL + upstream DOM NodeList.\n// Node/Document storage is still transitional, not upstream Web::DOM::Document.')
    if args.denial_test:
        probe = '#define NATIVE_WEB_TEST_DENIAL 1\n' + probe
    if args.named_property_denial_test:
        before = probe.index('#ifdef NATIVE_WEB_TEST_DENIAL')
        after = probe.index('#endif', before) + len('#endif')
        probe = probe[:before] + '''printf("LIBWEB|CHECK|testing-named-platform-property-denial\\n");
    (void)wrap_native(realm,1).is_named_property_exposed_on_object(key("unsupported"sv));
    VERIFY_NOT_REACHED();
''' + probe[after:]
    (profile / 'probe.cpp').write_text(probe)
    jobs = [('probe', profile / 'probe.cpp'), ('PlatformObject', profile / 'PlatformObject.cpp'),
            ('IntrinsicProfile', profile / 'Intrinsics.cpp')]
    for name in ('DOM/NodeList', 'DOM/StaticNodeList', 'Bindings/Intrinsics',
                 'Bindings/InterfaceObject', 'Bindings/HostDefined', 'WebIDL/Tracing', 'WebIDL/AbstractOperations'):
        jobs.append((name.replace('/', '_'), STAGE / f'source/Libraries/LibWeb/{name}.cpp'))
    for name in INTERFACES:
        jobs.append(('generated_' + name, generated / f'{name}.cpp'))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        objects = list(pool.map(compile_source, jobs))
    link = json.loads((web / 'link-command.json').read_text())
    link[link.index('-o') + 1] = str(STAGE / 'libweb_probe.elf')
    link = [str(objects[0]) if arg == str(web / 'probe.o') else arg for arg in link]
    link += [str(p) for p in objects[1:]]
    (STAGE / 'link-command.json').write_text(json.dumps(link, indent=2) + '\n')
    with (STAGE / 'link.log').open('w') as log:
        result = subprocess.run(link, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError((STAGE / 'link.log').read_text()[-7000:])
    (STAGE / 'profile.json').write_text(json.dumps(dict(
        denial_test=args.denial_test or args.named_property_denial_test,
        denial_kind='named-platform-properties' if args.named_property_denial_test else 'svg',
        base_manifest_sha256=sha(web / 'build.json'),
        interfaces=INTERFACES, upstream_document_backend=False,
        borrowed_vm_headers_identical=compared_headers,
        named_platform_properties='fail-stop', unresolved_symbol_fallback=False), indent=2) + '\n')
    print('PASS native upstream bindings and DOM collection fixture linked')

if __name__ == '__main__':
    main()
