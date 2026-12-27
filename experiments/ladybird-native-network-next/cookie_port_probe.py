#!/usr/bin/env python3
"""Inventory upstream cookie components without enabling cookies in the browser."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / 'build/ladybird-tokenizer-candidate/cookie-inventory'
SOURCE = ROOT / 'build/ladybird-native-network-next/source/Libraries'
UNITS = ('LibHTTP/Cookie/ParsedCookie', 'LibHTTP/Cookie/Cookie', 'LibWebView/CookieJar')


def main():
    STAGE.mkdir(parents=True, exist_ok=True)
    base = json.loads((ROOT / 'build/ladybird-native-fragments/HTMLParser.command.json').read_text())
    nm = '/opt/homebrew/opt/llvm/bin/llvm-nm'
    elf = STAGE.parent / 'libweb_probe.elf'
    provided = {line.split()[-1] for line in subprocess.run(
        [nm, '--defined-only', '--extern-only', str(elf)], check=True,
        text=True, capture_output=True).stdout.splitlines() if len(line.split()) >= 2}
    result = {}
    for unit in UNITS:
        name = unit.rsplit('/', 1)[-1]
        source = SOURCE / (unit + '.cpp')
        if name == 'ParsedCookie':
            text = source.read_text()
            marker = 'Optional<ParsedCookie> parse_cookie(URL::URL const& url, StringView cookie_string)\n{'
            assert text.count(marker) == 1
            text = text.replace(marker, marker + '''
    // Bound both total parsing work and parse_attributes' recursive depth.
    if (cookie_string.length() > 8192)
        return {};
    size_t attributes = 0;
    for (auto ch : cookie_string.bytes()) {
        if (ch == ';' && ++attributes > 64)
            return {};
    }
''')
            source = STAGE / 'ParsedCookieBounded.cpp'
            source.write_text(text)
        if name == 'CookieJar':
            # Inventory the transient jar independently of the upstream view/IPC
            # service. This copy is not linked into any browser or security path.
            text = source.read_text()
            include = '#include <LibWebView/ViewImplementation.h>'
            assert text.count(include) == 1
            text = text.replace(include, '#include <AK/NonnullOwnPtr.h>')
            start = text.index('void CookieJar::TransientStorage::send_cookie_changed_notifications(')
            end = text.index('\nvoid CookieJar::PersistedStorage::insert_cookie(', start)
            text = text[:start] + '''void CookieJar::TransientStorage::send_cookie_changed_notifications(ReadonlySpan<CookieEntry>, bool)
{
    // Inventory only: a real port must notify all affected views.
}
''' + text[end:]
            # The experiment supports session memory only. Remove database
            # initialization and writes rather than substituting fake database
            # implementations or accidentally claiming persistent cookies.
            start = text.index('ErrorOr<NonnullOwnPtr<CookieJar>> CookieJar::create(Database::Database& database)')
            end = text.index('NonnullOwnPtr<CookieJar> CookieJar::create()', start)
            text = text[:start] + text[end:]
            start = text.index('CookieJar::CookieJar(Optional<PersistedStorage> persisted_storage)')
            end = text.index('// https://datatracker.ietf.org/doc/html/draft-ietf-httpbis-rfc6265bis-22#section-5.8.3', start)
            text = text[:start] + '''CookieJar::CookieJar(Optional<PersistedStorage> persisted_storage)
    : m_persisted_storage(move(persisted_storage))
{
    VERIFY(!m_persisted_storage.has_value());
}

CookieJar::~CookieJar() = default;

''' + text[end:]
            start = text.index('void CookieJar::PersistedStorage::insert_cookie(')
            text = text[:start] + '}\n'
            before = 'void CookieJar::TransientStorage::set_cookie(CookieStorageKey key, HTTP::Cookie::Cookie cookie)\n{\n    auto now = UnixDateTime::now();'
            after = '''void CookieJar::TransientStorage::set_cookie(CookieStorageKey key, HTTP::Cookie::Cookie cookie)
{
    purge_expired_cookies();
    if (m_cookies.size() >= 64 && !m_cookies.contains(key))
        return;
    auto now = UnixDateTime::now();'''
            assert text.count(before) == 1
            text = text.replace(before, after)
            dirty = '    m_dirty_cookies.set(move(key), move(cookie));'
            assert text.count(dirty) == 1
            text = text.replace(dirty, '    // No persistent database exists in this session-only candidate.')
            source = STAGE / 'CookieJarInventory.cpp'
            source.write_text(text)
        cmd = base.copy()
        for flag, value in (('-MF', STAGE / (name + '.d')),
                            ('-c', source),
                            ('-o', STAGE / (name + '.o'))):
            cmd[cmd.index(flag) + 1] = str(value)
        with (STAGE / (name + '.log')).open('w') as log:
            run = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
        result[unit] = {'compiled': run.returncode == 0}
        if run.returncode:
            result[unit]['errors'] = [line for line in (STAGE / (name + '.log')).read_text().splitlines() if 'error:' in line][:5]
            continue
        raw = subprocess.run([nm, '--undefined-only', str(STAGE / (name + '.o'))],
                             check=True, text=True, capture_output=True).stdout.splitlines()
        missing = [line.split()[-1] for line in raw if line.split() and line.split()[-1] not in provided]
        decoded = subprocess.run(['/opt/homebrew/opt/llvm/bin/llvm-cxxfilt'], input='\n'.join(missing) + '\n',
                                 check=True, text=True, capture_output=True).stdout
        (STAGE / (name + '.missing.txt')).write_text(decoded)
        result[unit]['missing_from_current_elf'] = len(missing)
    (STAGE / 'inventory.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
    if not all(unit['compiled'] for unit in result.values()):
        raise SystemExit('Cookie component compilation failed')
    # The generated suffix trie stores reversed labels. Its direct lookup
    # accepts that internal form, whereas callers provide ordinary hostnames.
    source = (SOURCE / 'LibURL/URL.cpp').read_text()
    before = '    return PublicSuffixData::the()->is_public_suffix(host);'
    after = '''    if (host.is_empty()) return false;
    if (host.starts_with('.') || host.ends_with('.') || host.contains(".."sv)) return false;
    for (auto ch : host.bytes())
        if (!((ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9') || ch == '-' || ch == '.')) return false;
    auto labels = host.split_view('.');
    if (labels.is_empty()) return false;
    for (auto label : labels) if (label.is_empty()) return false;
    // The PSL's implicit wildcard makes every one-label name a suffix.
    if (labels.size() == 1) return true;
    StringBuilder prefix;
    for (size_t i = labels.size(); i > 1; --i) {
        prefix.append(labels[i - 1]);
        prefix.append('.');
    }
    auto* data = PublicSuffixData::the();
    StringBuilder exception;
    exception.append(prefix.string_view()); exception.append('!'); exception.append(labels[0]);
    if (data->is_public_suffix(exception.string_view())) return false;
    StringBuilder exact;
    exact.append(prefix.string_view()); exact.append(labels[0]);
    if (data->is_public_suffix(exact.string_view())) return true;
    StringBuilder wildcard;
    wildcard.append(prefix.string_view()); wildcard.append('*');
    return data->is_public_suffix(wildcard.string_view());'''
    assert source.count(before) == 1
    (STAGE / 'URL.cpp').write_text(source.replace(before, after))
    url_cmd = json.loads((ROOT / 'build/ladybird-native-layout/objects/LibURL_URL.cpp.command.json').read_text())
    if '-MF' in url_cmd: url_cmd[url_cmd.index('-MF') + 1] = str(STAGE / 'URL.d')
    url_cmd[url_cmd.index('-c') + 1] = str(STAGE / 'URL.cpp')
    url_cmd[url_cmd.index('-o') + 1] = str(STAGE / 'URL.o')
    with (STAGE / 'URL.log').open('w') as log:
        subprocess.run(url_cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
    # The pinned list contains Unicode rules. This particular snapshot's 459
    # non-ASCII rules were cross-checked against UTS #46; refuse a new list
    # until its mapping is independently revalidated.
    psl = ROOT / 'build/ladybird-native-dom/caches/PublicSuffix/public_suffix_list.dat'
    assert hashlib.sha256(psl.read_bytes()).hexdigest() == '92bb44fa2f00c134a669a60afaaace0ba2a60910e961192674baee810a3dd464', 'revalidate PSL IDNA conversion before updating the snapshot'
    entries = []
    cases = []
    for line in psl.read_text().splitlines():
        rule = line.strip()
        if not rule or rule.startswith('//'): continue
        labels = []
        for label in rule.split('.'):
            prefix = '!' if label.startswith('!') else ''
            label = label[len(prefix):]
            labels.append(prefix + ('*' if label == '*' else label.encode('idna').decode('ascii').lower()))
        entries.append('.'.join(reversed(labels)))
        if labels[0].startswith('!'):
            cases.append(('.'.join([labels[0][1:], *labels[1:]]), False))
        elif labels[0] == '*':
            cases.append(('.'.join(['nexatrode-psl-probe', *labels[1:]]), True))
        else:
            cases.append(('.'.join(labels), True))
    case_text = 'struct SuffixCase { char const* host; bool suffix; };\nstatic constexpr SuffixCase suffix_cases[] = {\n'
    case_text += ''.join('    {"' + name + '", ' + ('true' if expected else 'false') + '},\n' for name, expected in cases)
    (STAGE / 'psl_cases.inc').write_text(case_text + '};\n')
    generated = (ROOT / 'build/ladybird-native-window/generated/LibURL/PublicSuffixData.cpp').read_text()
    start = generated.index('static constexpr auto s_public_suffixes = Array {')
    end = generated.index('\n};', start)
    table = 'static constexpr auto s_public_suffixes = Array {' + ''.join('\n    "' + entry + '"sv,' for entry in sorted(entries))
    generated = generated[:start] + table + generated[end:]
    generated = generated.replace('#include <LibURL/PublicSuffixData.h>', '#include <LibURL/PublicSuffixData.h>\n#include <LibURL/URL.h>')
    start = generated.index('Optional<String> PublicSuffixData::get_public_suffix(StringView string)')
    end = generated.index('\n}\n\n}', start) + 2
    implementation = '''Optional<String> PublicSuffixData::get_public_suffix(StringView string)
{
    // URL hosts are canonical ASCII. Retain the upstream behavior of
    // ignoring surrounding dots, but reject empty internal labels.
    auto host = string.trim("."sv);
    if (host.is_empty() || host.contains(".."sv)) return {};
    auto labels = host.split_view('.');
    for (auto label : labels) if (label.is_empty()) return {};
    for (size_t i = 0; i < labels.size(); ++i) {
        StringBuilder candidate;
        for (size_t j = i; j < labels.size(); ++j) {
            if (j != i) candidate.append('.');
            candidate.append(labels[j]);
        }
        if (::URL::is_public_suffix(candidate.string_view())) return MUST(candidate.to_string());
    }
    return {};
}'''
    (STAGE / 'PublicSuffix.cpp').write_text(generated[:start] + implementation + generated[end:])
    suffix_cmd = base.copy()
    if '-MF' in suffix_cmd: suffix_cmd[suffix_cmd.index('-MF') + 1] = str(STAGE / 'PublicSuffix.d')
    suffix_cmd[suffix_cmd.index('-c') + 1] = str(STAGE / 'PublicSuffix.cpp')
    suffix_cmd[suffix_cmd.index('-o') + 1] = str(STAGE / 'PublicSuffix.o')
    with (STAGE / 'PublicSuffix.log').open('w') as log:
        subprocess.run(suffix_cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
    # Force a real parser/jar use through the linker, but write only to the
    # inventory directory: this ELF is neither composed nor run as a browser.
    cmd = base.copy()
    for flag, value in (('-MF', STAGE / 'LinkProbe.d'),
                        ('-c', ROOT / 'experiments/ladybird-native-network-next/cookie_link_probe.cpp'),
                        ('-o', STAGE / 'LinkProbe.o')):
        cmd[cmd.index(flag) + 1] = str(value)
    with (STAGE / 'LinkProbe.log').open('w') as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
    link = json.loads((STAGE.parent / 'link-command.json').read_text())
    old_url = str(ROOT / 'build/ladybird-native-layout/objects/LibURL_URL.cpp.o')
    assert link.count(old_url) == 1
    link = [str(STAGE / 'URL.o') if arg == old_url else arg for arg in link]
    old_suffix = str(ROOT / 'build/ladybird-native-window/PublicSuffix.o')
    assert link.count(old_suffix) == 1
    link = [str(STAGE / 'PublicSuffix.o') if arg == old_suffix else arg for arg in link]
    link[link.index('-o') + 1] = str(STAGE / 'cookie-link-probe.elf')
    link.extend(['-u', 'native_cookie_link_probe'])
    # Cookie.cpp is already present in the browser link, although its unused
    # functions are absent from the final ELF due to section garbage collection.
    assert sum(p.endswith('/LibHTTP_Cookie_Cookie.cpp.o') for p in link) == 1
    link.extend(str(STAGE / (name + '.o')) for name in ('LinkProbe', 'ParsedCookie', 'CookieJar'))
    with (STAGE / 'link.log').open('w') as log:
        linked = subprocess.run(link, stdout=log, stderr=subprocess.STDOUT)
    print('cookie link probe:', 'linked' if linked.returncode == 0 else 'unresolved dependencies; see link.log')


if __name__ == '__main__':
    main()
