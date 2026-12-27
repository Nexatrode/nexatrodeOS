#!/usr/bin/env python3
import pathlib
import struct
import subprocess
import tempfile
import zlib

HERE = pathlib.Path(__file__).resolve().parent


def be32(value):
    return struct.pack(">I", value)


def fixture():
    table = b"native woff test font table\0" * 2
    compressed = zlib.compress(table)
    offset = 64
    length = offset + len(compressed)
    sfnt_size = 28 + ((len(table) + 3) & ~3)
    header = b"wOFF" + be32(0x00010000) + be32(length)
    header += struct.pack(">HHIHH", 1, 0, sfnt_size, 1, 0)
    header += be32(0) + be32(0) + be32(0) + be32(0) + be32(0)
    record = be32(0x6E616D65) + be32(offset) + be32(len(compressed))
    record += be32(len(table)) + be32(0)
    return bytearray(header + record + bytes(offset - 64) + compressed), table


def to_woff(sfnt):
    flavor = sfnt[:4]
    count = struct.unpack_from(">H", sfnt, 4)[0]
    records = []
    for index in range(count):
        tag, checksum, offset, length = struct.unpack_from(">4sIII", sfnt, 12 + index * 16)
        table = sfnt[offset:offset + length]
        packed = zlib.compress(table)
        if len(packed) >= len(table):
            packed = table
        records.append((tag, checksum, table, packed))
    records.sort(key=lambda row: row[0])
    offset = 44 + count * 20
    body = bytearray()
    directory = bytearray()
    for tag, checksum, table, packed in records:
        offset = (offset + 3) & ~3
        while 44 + count * 20 + len(body) < offset:
            body.append(0)
        directory += tag + be32(offset) + be32(len(packed)) + be32(len(table)) + be32(checksum)
        body += packed
        padding = (-(offset + len(packed))) & 3
        body += bytes(padding)
        offset += len(packed) + padding
    sfnt_size = 12 + count * 16 + sum((len(row[2]) + 3) & ~3 for row in records)
    length = 44 + count * 20 + len(body)
    header = b"wOFF" + flavor + be32(length) + struct.pack(">HHIHH", count, 0, sfnt_size, 1, 0)
    header += be32(0) * 5
    woff = header + directory + body
    assert len(woff) == length
    expected = bytearray(sfnt[:12 + count * 16])
    expected[4:6] = struct.pack(">H", count)
    search = 16
    selector = 0
    while search * 2 <= count * 16:
        search *= 2
        selector += 1
    struct.pack_into(">HHH", expected, 6, search, selector, count * 16 - search)
    output_offset = 12 + count * 16
    tables = bytearray()
    for index, (tag, checksum, table, _) in enumerate(records):
        struct.pack_into(">4sIII", expected, 12 + index * 16, tag, checksum, output_offset, len(table))
        tables += table
        tables += bytes((-len(table)) & 3)
        output_offset += (len(table) + 3) & ~3
    return woff, bytes(expected + tables)


def main():
    source = r'''
#include "woff1_decode.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char** argv) {
    (void)argc;
    FILE* f = fopen(argv[1], "rb"); if (!f) return 2;
    fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f);
    uint8_t* input = malloc((size_t)n); fread(input, 1, (size_t)n, f); fclose(f);
    size_t size = 0, written = 0;
    if (!native_woff1_uncompressed_size(input, (size_t)n, &size)) return 3;
    uint8_t* output = malloc(size);
    if (!native_woff1_decode(input, (size_t)n, output, size, &written) || written != size) return 4;
    if (memcmp(output, "\0\1\0\0", 4) || size < 28) return 5;
    if (native_woff1_decode(input, (size_t)n, output, size - 1, &written)) return 6;
    FILE* out = fopen(argv[2], "wb"); if (!out) return 8;
    fwrite(output, 1, size, out); fclose(out);
    input[0] = 'x';
    if (native_woff1_uncompressed_size(input, (size_t)n, &size)) return 7;
    free(output); free(input); return 0;
}
'''
    with tempfile.TemporaryDirectory() as directory:
        directory = pathlib.Path(directory)
        harness = directory / "test.c"
        binary = directory / "test"
        data, _ = fixture()
        font = directory / "fixture.woff"
        font.write_bytes(data)
        harness.write_text(source)
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(HERE),
                        str(harness), str(HERE / "woff1_decode.c"), "-lz", "-o", str(binary)], check=True)
        output = directory / "decoded.ttf"
        subprocess.run([str(binary), str(font), str(output)], check=True)
        assert output.read_bytes()[:4] == b"\0\1\0\0"
        broken_stream = bytearray(data)
        broken_stream[64] ^= 0xFF
        font.write_bytes(broken_stream)
        assert subprocess.run([str(binary), str(font), str(output)]).returncode != 0
        # Reject a table record that overlaps the WOFF directory.
        bad = bytearray(data)
        struct.pack_into(">I", bad, 48, 60)
        font.write_bytes(bad)
        assert subprocess.run([str(binary), str(font), str(output)]).returncode != 0
        # Exercise a complete embedded TrueType font, including all table
        # records and the exact reconstructed SFNT byte stream.
        ttf = HERE.parent.parent / "slint-notes" / "assets" / "fonts" / "Roboto-Regular.ttf"
        if ttf.is_file():
            encoded, expected = to_woff(ttf.read_bytes())
            font.write_bytes(encoded)
            subprocess.run([str(binary), str(font), str(output)], check=True)
            assert output.read_bytes() == expected
    print("WOFF1 decoder checks passed")


if __name__ == "__main__":
    main()
