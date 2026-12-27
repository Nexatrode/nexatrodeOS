/* SPDX-License-Identifier: BSD-2-Clause */
/* Scoped to the native SRI experiment; this is not Ladybird's full hash API. */
#pragma once

#include <AK/Array.h>
#include <AK/ByteBuffer.h>
#include <AK/Span.h>
#include <AK/Assertions.h>

extern "C" int mbedtls_sha256(unsigned char const*, size_t, unsigned char*, int);
extern "C" int mbedtls_sha512(unsigned char const*, size_t, unsigned char*, int);

namespace Crypto::Hash {
template<size_t Size> struct SRIDigest {
    AK::Array<u8, Size> value {};
    ReadonlyBytes bytes() const { return { value.data(), Size }; }
};
struct SHA256 {
    static SRIDigest<32> hash(ReadonlyBytes input)
    {
        SRIDigest<32> output;
        VERIFY(mbedtls_sha256(input.data(), input.size(), output.value.data(), 0) == 0);
        return output;
    }
    static SRIDigest<32> hash(AK::ByteBuffer const& input)
    {
        SRIDigest<32> output;
        VERIFY(mbedtls_sha256(input.data(), input.size(), output.value.data(), 0) == 0);
        return output;
    }
};
struct SHA384 {
    static SRIDigest<48> hash(ReadonlyBytes input)
    {
        AK::Array<u8, 64> full {};
        VERIFY(mbedtls_sha512(input.data(), input.size(), full.data(), 1) == 0);
        SRIDigest<48> output;
        for (size_t i = 0; i < 48; ++i) output.value[i] = full[i];
        return output;
    }
    static SRIDigest<48> hash(AK::ByteBuffer const& input)
    {
        AK::Array<u8, 64> full {};
        VERIFY(mbedtls_sha512(input.data(), input.size(), full.data(), 1) == 0);
        SRIDigest<48> output;
        for (size_t i = 0; i < 48; ++i) output.value[i] = full[i];
        return output;
    }
};
struct SHA512 {
    static SRIDigest<64> hash(ReadonlyBytes input)
    {
        SRIDigest<64> output;
        VERIFY(mbedtls_sha512(input.data(), input.size(), output.value.data(), 0) == 0);
        return output;
    }
    static SRIDigest<64> hash(AK::ByteBuffer const& input)
    {
        SRIDigest<64> output;
        VERIFY(mbedtls_sha512(input.data(), input.size(), output.value.data(), 0) == 0);
        return output;
    }
};
}
