"""Embed the guest's configured timezone without giving the browser file access."""

import datetime
import importlib.util
from pathlib import Path
import re
import struct
from zoneinfo import ZoneInfo


PROVIDED = {
    '_ZN7Unicode17current_time_zoneEv',
    '_ZN7Unicode20available_time_zonesEv',
    '_ZN7Unicode25resolve_primary_time_zoneEN2AK10StringViewE',
    '_ZN7Unicode16time_zone_offsetEN2AK10StringViewENS0_12UnixDateTimeE',
    '_ZN7Unicode31disambiguated_time_zone_offsetsEN2AK10StringViewENS0_12UnixDateTimeE',
    '_ZN7Unicode24get_time_zone_transitionEN2AK10StringViewENS0_12UnixDateTimeENS_18TimeZoneTransition7OptionsE',
}


def filter_denials(assembly):
    for symbol in sorted(PROVIDED):
        start = assembly.index(f'.global {symbol}\n')
        end = assembly.index('b native_vm_unsupported\n', start) + len('b native_vm_unsupported\n')
        assembly = assembly[:start] + assembly[end:]
    return assembly


def date_prototype(source):
    display_name = re.compile(
        r'    // Most implementations seem to prefer the long-form display name[^\n]+\n'
        r'    if \(auto name = Unicode::time_zone_display_name\([^\n]+\)\n'
        r'        tz_name = name->to_utf8_but_should_be_ported_to_utf16\(\);\n'
    )
    source, count = display_name.subn('', source)
    if count != 1:
        raise RuntimeError('upstream Date timezone label changed')
    return source


def prepare(stage, clock_table):
    spec = importlib.util.spec_from_file_location('clock_timezone_table', clock_table)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    zone_name, zone = configured_timezone()
    table = module.make_table(zone)
    base_offset, = struct.unpack('<i', table[:4])
    transitions = [(0, base_offset), *struct.iter_unpack('<Ii', table[4:])]
    lines = [f'static constexpr StringView configured_zone = "{zone_name}"sv;',
             'static constexpr Transition transitions[] = {']
    for epoch, offset in transitions:
        date = datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).astimezone(zone)
        daylight = 'Yes' if date.dst() else 'No'
        lines.append(f'    {{ {epoch}, {offset}, TimeZoneOffset::InDST::{daylight} }},')
    lines.append('};')
    offsets = sorted({offset for _, offset in transitions}, reverse=True)
    lines.append('static constexpr i32 utc_offsets[] = { ' + ', '.join(map(str, offsets)) + ' };')
    header = stage / 'native_timezone_data.h'
    header.write_text('\n'.join(lines) + '\n')
    return header


def configured_timezone(localtime=Path('/etc/localtime')):
    _, separator, zone_name = str(localtime.resolve()).rpartition('/zoneinfo/')
    if not separator or not re.fullmatch(r'[A-Za-z0-9_+\-]+(?:/[A-Za-z0-9_+\-]+)*', zone_name):
        return 'UTC', datetime.timezone.utc
    if zone_name in ('Etc/UTC', 'Etc/GMT', 'GMT'):
        return 'UTC', datetime.timezone.utc
    with localtime.open('rb') as tzfile:
        return zone_name, ZoneInfo.from_file(tzfile)
