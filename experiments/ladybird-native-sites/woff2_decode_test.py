#!/usr/bin/env python3
"""Exercise the pinned WOFF2 decoder against a real, generated font."""
import pathlib
import subprocess
import tempfile
import os
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WOFF2 = HERE / "third_party/woff2"
BROTLI = HERE / "third_party/brotli/c"
FONTTOOLS = ROOT / "build/ladybird-font-tools"
FONT = ROOT / "experiments/slint-notes/assets/fonts/Roboto-Regular.ttf"


def main():
    sys.path.insert(0, str(FONTTOOLS))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        woff2 = HERE / "fixtures/Roboto-Regular.woff2"
        input_ttf = tmp / "source.ttf"
        output_ttf = tmp / "decoded.ttf"
        input_ttf.write_bytes(FONT.read_bytes())
        source = tmp / "decode.cpp"
        source.write_text(r'''#include <woff2/decode.h>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
class BoundedOut final : public woff2::WOFF2Out {
public:
  explicit BoundedOut(size_t cap) : bytes(cap), cap(cap) {}
  bool Write(const void* p, size_t n) override { return Write(p, used, n); }
  bool Write(const void* p, size_t off, size_t n) override {
    if (off > cap || n > cap - off) return false;
    std::memcpy(bytes.data() + off, p, n); used = std::max(used, off + n); return true;
  }
  size_t Size() override { return used; }
  std::vector<uint8_t> bytes; size_t cap; size_t used = 0;
};
int main(int argc, char** argv) {
  if (argc != 3) return 2;
  FILE* f = std::fopen(argv[1], "rb"); if (!f) return 3;
  std::fseek(f, 0, SEEK_END); long n = std::ftell(f); std::rewind(f);
  if (n <= 0 || n > 1024 * 1024) return 4;
  std::vector<uint8_t> input(static_cast<size_t>(n));
  if (std::fread(input.data(), 1, input.size(), f) != input.size()) return 5;
  std::fclose(f);
  size_t expected = woff2::ComputeWOFF2FinalSize(input.data(), input.size());
  if (expected == 0 || expected > 1024 * 1024) return 6;
  BoundedOut output(expected);
  bool decoded = woff2::ConvertWOFF2ToTTF(input.data(), input.size(), &output);
  if (!decoded || output.Size() != expected) {
    std::fprintf(stderr, "decode=%d output=%zu expected=%zu input=%zu\\n", decoded, output.Size(), expected, input.size());
    return 7;
  }
  if (output.bytes.size() < 12 || std::memcmp(output.bytes.data(), "\0\1\0\0", 4) != 0) return 8;
  FILE* out = std::fopen(argv[2], "wb"); if (!out) return 9;
  if (std::fwrite(output.bytes.data(), 1, expected, out) != expected) return 10;
  std::fclose(out);
  BoundedOut too_small(expected - 1);
  if (woff2::ConvertWOFF2ToTTF(input.data(), input.size(), &too_small)) return 11;
  input.resize(input.size() - 1);
  size_t truncated_size = woff2::ComputeWOFF2FinalSize(input.data(), input.size());
  if (truncated_size && truncated_size <= 1024 * 1024) {
    BoundedOut truncated_output(truncated_size);
    if (woff2::ConvertWOFF2ToTTF(input.data(), input.size(), &truncated_output)) return 12;
  }
  return 0;
}
''')
        cxx = os.environ.get("CXX", "clang++")
        binary = tmp / "decode"
        cpp_sources = [
            WOFF2 / "src/woff2_common.cc", WOFF2 / "src/table_tags.cc",
            WOFF2 / "src/variable_length.cc", WOFF2 / "src/woff2_dec.cc",
            WOFF2 / "src/woff2_out.cc",
        ]
        c_sources = [
            BROTLI / "common/dictionary.c", BROTLI / "common/transform.c",
            BROTLI / "dec/bit_reader.c", BROTLI / "dec/decode.c",
            BROTLI / "dec/huffman.c", BROTLI / "dec/state.c",
        ]
        objects = []
        for index, path in enumerate(c_sources):
            obj = tmp / f"brotli-{index}.o"
            subprocess.run(["clang", "-O2", "-DBROTLI_BUILD_PORTABLE",
                            "-I", str(BROTLI / "include"), "-I", str(BROTLI / "common"),
                            "-I", str(BROTLI / "dec"), "-c", str(path), "-o", str(obj)], check=True)
            objects.append(str(obj))
        subprocess.run([cxx, "-std=c++20", "-O2", "-DBROTLI_BUILD_PORTABLE",
                        "-I", str(WOFF2 / "include"), "-I", str(WOFF2 / "src"),
                        "-I", str(BROTLI / "include"), "-I", str(BROTLI / "common"),
                        "-I", str(BROTLI / "dec"), str(source), *map(str, cpp_sources), *objects,
                        "-o", str(binary)], check=True)
        subprocess.run([str(binary), str(woff2), str(output_ttf)], check=True)
        from fontTools.ttLib import TTFont, newTable
        oversized_sfnt = TTFont(str(input_ttf))
        large_table = newTable("TEST")
        large_table.data = b"X" * (600 * 1024)
        oversized_sfnt["TEST"] = large_table
        oversized_sfnt.flavor = "woff2"
        oversized_woff2 = tmp / "oversized-output.woff2"
        oversized_sfnt.save(str(oversized_woff2))
        assert oversized_woff2.stat().st_size < 1024 * 1024
        assert subprocess.run([str(binary), str(oversized_woff2), str(output_ttf)]).returncode == 6
        invalid = tmp / "invalid.woff2"
        bad_signature = bytearray(woff2.read_bytes())
        bad_signature[:4] = b"xxxx"
        invalid.write_bytes(bad_signature)
        assert subprocess.run([str(binary), str(invalid), str(output_ttf)]).returncode != 0
        too_large_input = tmp / "oversized-input.woff2"
        too_large_input.write_bytes(woff2.read_bytes() + b"X" * (1024 * 1024))
        assert subprocess.run([str(binary), str(too_large_input), str(output_ttf)]).returncode == 4
        original = TTFont(str(input_ttf))
        decoded = TTFont(str(output_ttf))
        assert original["maxp"].numGlyphs == decoded["maxp"].numGlyphs
        assert set(original.keys()) == set(decoded.keys())
        assert original["name"].getDebugName(1) == decoded["name"].getDebugName(1)
        print(f"WOFF2 valid/signature/input/output-size/truncation/output-buffer checks passed ({woff2.stat().st_size} -> {output_ttf.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
