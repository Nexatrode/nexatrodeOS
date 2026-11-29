#!/usr/bin/env python3
"""Generate pinned upstream WebIDL/CSS headers in an isolated native DOM stage."""
import hashlib
import json
import re
import subprocess
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / 'build/ladybird-native-dom'

def run(args):
    subprocess.run([str(x) for x in args], check=True)

def main():
    assert (STAGE / '.disposable-build').is_file()
    source = STAGE / 'source'
    web = source / 'Libraries/LibWeb'
    gen = STAGE / 'generated/LibWeb'
    # Never mix old host-cache bindings with this revision's output.
    if gen.exists():
        shutil.rmtree(gen)
    generators = source / 'Meta/Generators'
    css = gen / 'CSS'
    css.mkdir(parents=True, exist_ok=True)
    items = [
        ('descriptors', 'Descriptors', 'DescriptorID'),
        ('enums', 'Enums', 'Enums'),
        ('environment_variables', 'EnvironmentVariables', 'EnvironmentVariable'),
        ('math_functions', 'MathFunctions', 'MathFunctions'),
        ('media_feature_id', 'MediaFeatures', 'MediaFeatureID'),
        ('property_id', 'Properties', 'PropertyID'),
        ('pseudo_class', 'PseudoClasses', 'PseudoClass'),
        ('pseudo_element', 'PseudoElements', 'PseudoElement'),
        ('transform_functions', 'TransformFunctions', 'TransformFunctions'),
        ('units', 'Units', 'Units'),
        ('keyword', 'Keywords', 'Keyword'),
        ('numeric_factory_methods', 'Units', 'GeneratedCSSNumericFactoryMethods'),
        ('style_properties', 'Properties', 'GeneratedCSSStyleProperties'),
    ]
    for name, data, output in items:
        args = ['python3', generators / f'generate_libweb_css_{name}.py',
                '-j', web / f'CSS/{data}.json', '-h', css / f'{output}.h', '-c', css / f'{output}.cpp']
        if name == 'property_id':
            args += ['-e', web / 'CSS/Enums.json', '-g', web / 'CSS/LogicalPropertyGroups.json']
        if name in ('numeric_factory_methods', 'style_properties'):
            args += ['-i', css / f'{output}.idl']
        run(args)
    parser = css / 'Parser'
    parser.mkdir(exist_ok=True)
    run(['python3', generators / 'generate_libweb_css_value_types_parsing.py',
         '-j', web / 'CSS/ValueTypes.json', '-u', web / 'CSS/Units.json',
         '-h', parser / 'GeneratedValueTypesParsing.h', '-c', parser / 'GeneratedValueTypesParsing.cpp'])
    html = gen / 'HTML'
    html.mkdir(exist_ok=True)
    run(['python3', generators / 'generate_dom_tree.py', '-i', web / 'HTML/MediaControls.html',
         '-s', 'MediaControlsDOM', '-n', 'Web::HTML',
         '--html-tags', web / 'HTML/TagNames.h', '--html-attributes', web / 'HTML/AttributeNames.h',
         '--svg-tags', web / 'SVG/TagNames.h', '--svg-attributes', web / 'SVG/AttributeNames.h',
         '-h', html / 'MediaControlsDOM.h', '-c', html / 'MediaControlsDOM.cpp'])
    aria = gen / 'ARIA'
    aria.mkdir(exist_ok=True)
    run(['python3', generators / 'generate_libweb_aria_roles.py', '-j', web / 'ARIA/AriaRoles.json',
         '-h', aria / 'AriaRoles.h', '-c', aria / 'AriaRoles.cpp'])
    names = re.findall(r'^libweb_js_bindings\(([^)]+)\)', (web / 'idl_files.cmake').read_text(), re.M)
    idls = [(gen if n.startswith('CSS/Generated') else web) / f'{n}.idl' for n in names]
    native = STAGE / 'overlay/LibWeb/DOM'
    native.mkdir(parents=True, exist_ok=True)
    for name in ('ExperimentalNode', 'ExperimentalDocument'):
        for extension in ('h', 'idl'):
            shutil.copyfile(Path(__file__).parent / f'{name}.{extension}', native / f'{name}.{extension}')
        idls.append(native / f'{name}.idl')
    assert all(p.is_file() for p in idls)
    bindings = gen / 'Bindings'
    bindings.mkdir(exist_ok=True)
    run([STAGE / 'host-tools/bin/BindingsGenerator', '-o', bindings,
         '--header-include-path', STAGE / 'overlay', '--header-include-path', source / 'Libraries', '--header-include-path', STAGE / 'generated', *idls])
    run(['python3', generators / 'generate_window_or_worker_interfaces.py', '-o', bindings, *idls])
    files = {str(p.relative_to(STAGE / 'generated')): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in gen.rglob('*') if p.is_file()}
    generator_hash = hashlib.sha256((STAGE / 'host-tools/bin/BindingsGenerator').read_bytes()).hexdigest()
    (STAGE / 'generation.json').write_text(json.dumps(dict(idl_count=len(idls),
        upstream_idl_count=len(names), custom_idl_count=2, generator_sha256=generator_hash,
        provisional_host_headers_used=False, files=files), indent=2) + '\n')
    print(f'Generated {len(idls)} pinned upstream IDL interfaces')

if __name__ == '__main__':
    main()
