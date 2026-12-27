#!/usr/bin/env python3
"""Route upstream LibHTTP cache keys and SRI digests through the native Rust bridge."""

from pathlib import Path


def replace_once(source: str, before: str, after: str) -> str:
    count = source.count(before)
    assert count == 1, (before[:120], count)
    return source.replace(before, after)


def adapt_http_cache(source: str) -> str:
    source = replace_once(source, "#include <LibHTTP/Cache/Utilities.h>", '#include <LibHTTP/Cache/Utilities.h>\n#include "native_hash.h"')
    start = source.index("static u64 serialize_hash(")
    end = source.index("LexicalPath path_for_cache_entry(", start)
    replacement = """static u64 serialize_hash(uint8_t const* digest)
{
    u64 result = 0;
    for (size_t i = 0; i < sizeof(u64); ++i)
        result = (result << 8) | digest[i];
    return result;
}

u64 create_cache_key(StringView url, StringView method, Optional<String const&> extra_cache_key)
{
    auto extra_view = extra_cache_key.has_value() ? extra_cache_key->bytes_as_string_view() : StringView {};
    NativeByteSpan segments[] = {
        { reinterpret_cast<uint8_t const*>(url.characters_without_null_termination()), url.length() },
        { reinterpret_cast<uint8_t const*>(method.characters_without_null_termination()), method.length() },
        { reinterpret_cast<uint8_t const*>(extra_view.characters_without_null_termination()), extra_view.length() },
    };
    uint8_t digest[64] {};
    auto length = nexatrode_ladybird_hash_segments(1, segments, 3, digest, sizeof(digest));
    VERIFY(length == 20);
    return serialize_hash(digest);
}

u64 create_vary_key(HeaderList const& request_headers, HeaderList const& response_headers)
{
    Vector<ByteString> values;
    response_headers.for_each_vary_header([&](StringView header) {
        // If we start caching Vary: * responses, this needs to be updated.
        VERIFY(header != "*"sv);
        auto value = normalize_request_vary_header_values(header, request_headers);
        values.append(move(value));
        return IterationDecision::Continue;
    });

    if (values.is_empty())
        return 0;

    Vector<NativeByteSpan> segments;
    for (auto const& value : values)
        segments.append(NativeByteSpan { reinterpret_cast<uint8_t const*>(value.characters()), value.length() });

    uint8_t digest[64] {};
    auto length = nexatrode_ladybird_hash_segments(1, segments.data(), segments.size(), digest, sizeof(digest));
    VERIFY(length == 20);
    return serialize_hash(digest);
}

"""
    return source[:start] + replacement + source[end:]


def adapt_sri(source: str) -> str:
    source = replace_once(source, "#include <LibWeb/SRI/SRI.h>", '#include <LibWeb/SRI/SRI.h>\n#include "native_hash.h"')
    for algorithm, identifier, digest_length in (("sha256", 256, 32), ("sha384", 384, 48), ("sha512", 512, 64)):
        before = f"""    if (algorithm == "{algorithm}"sv) {{
        // 1. Let result be the result of applying algorithm to bytes.
        auto result = Crypto::Hash::{ {'sha256':'SHA256','sha384':'SHA384','sha512':'SHA512'}[algorithm] }::hash(bytes);

        // 2. Return the result of base64 encoding result.
        return encode_base64(result.bytes());
    }}"""
        after = f"""    if (algorithm == "{algorithm}"sv) {{
        uint8_t digest[{digest_length}] {{}};
        NativeByteSpan segment {{ bytes.data(), bytes.size() }};
        auto length = nexatrode_ladybird_hash_segments({identifier}, &segment, 1, digest, sizeof(digest));
        VERIFY(length == sizeof(digest));
        return encode_base64(ReadonlyBytes {{ digest, sizeof(digest) }});
    }}"""
        source = replace_once(source, before, after)
    source = source.replace("#include <LibCrypto/Hash/SHA2.h>\n", "")
    return source


def adapt_csp_hashes(source: str) -> str:
    source = replace_once(source, '#include <LibWeb/ContentSecurityPolicy/Directives/DirectiveOperations.h>', '#include <LibWeb/ContentSecurityPolicy/Directives/DirectiveOperations.h>\n#include "native_hash.h"')
    for algorithm, identifier, digest_length in (("SHA-256", 256, 32), ("SHA-384", 384, 48), ("SHA-512", 512, 64)):
        name = algorithm.replace('-', '')
        before = f'''                            auto result = ::Crypto::Hash::{name}::hash(converted_source_bytes);
                            return MUST(encode_base64(result.bytes()));'''
        after = f'''                            uint8_t digest[{digest_length}] {{}};
                            NativeByteSpan segment {{ converted_source_bytes.data(), converted_source_bytes.size() }};
                            auto length = nexatrode_ladybird_hash_segments({identifier}, &segment, 1, digest, sizeof(digest));
                            VERIFY(length == sizeof(digest));
                            return MUST(encode_base64(ReadonlyBytes {{ digest, sizeof(digest) }}));'''
        source = replace_once(source, before, after)
    source = source.replace('#include <LibCrypto/Hash/SHA2.h>\n', '')
    return source


def write_adapter_header(output: Path, source_header: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(source_header.read_text())

