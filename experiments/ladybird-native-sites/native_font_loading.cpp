/* SPDX-License-Identifier: BSD-2-Clause */

#include <LibWeb/CSS/FontLoading.h>
#include <LibGfx/Font/Typeface.h>
#include <woff2/decode.h>
#include "woff1_decode.h"

namespace Web::CSS {

static constexpr size_t native_web_font_max_size = 1024u * 1024u;

class BoundedWOFF2Out final : public woff2::WOFF2Out {
public:
    BoundedWOFF2Out(u8* data, size_t capacity)
        : m_data(data)
        , m_capacity(capacity)
    {
    }

    bool Write(void const* data, size_t size) override
    {
        return Write(data, m_offset, size);
    }

    bool Write(void const* data, size_t offset, size_t size) override
    {
        if (offset > m_capacity || size > m_capacity - offset)
            return false;
        if (size)
            memcpy(m_data + offset, data, size);
        m_offset = max(m_offset, offset + size);
        return true;
    }

    size_t Size() override { return m_offset; }

private:
    u8* m_data;
    size_t m_capacity;
    size_t m_offset { 0 };
};

bool requires_off_thread_vector_font_preparation(ByteBuffer const&, Optional<ByteString> const&)
{
    return false;
}

static ErrorOr<NonnullRefPtr<Gfx::Typeface const>> try_load_bounded_vector_font(ByteBuffer const& data, Optional<ByteString> const& mime_type_essence);

ErrorOr<NonnullRefPtr<Gfx::Typeface const>> try_load_vector_font(ByteBuffer const& data, Optional<ByteString> const& mime_type_essence)
{
    auto result = try_load_bounded_vector_font(data, mime_type_essence);
    auto mime = mime_type_essence.has_value() ? mime_type_essence->characters() : "none";
    if (result.is_error()) {
        auto message = result.error().string_literal();
        printf("WEBFONT|REJECT|mime=%s|bytes=%zu|reason=%.*s\n", mime, data.size(), static_cast<int>(message.length()), message.characters_without_null_termination());
    } else {
        printf("WEBFONT|ACCEPT|mime=%s|bytes=%zu|glyphs=%u\n", mime, data.size(), result.value()->glyph_count());
    }
    return result;
}

static ErrorOr<NonnullRefPtr<Gfx::Typeface const>> try_load_bounded_vector_font(ByteBuffer const& data, Optional<ByteString> const& mime_type_essence)
{
    if (mime_type_essence.has_value()
        && (*mime_type_essence == "font/woff"sv || *mime_type_essence == "application/font-woff"sv
            || *mime_type_essence == "application/x-font-woff"sv)) {
        size_t decoded_size = 0;
        if (!native_woff1_uncompressed_size(data.data(), data.size(), &decoded_size))
            return Error::from_string_literal("Invalid or oversized WOFF 1 web font");
        auto decoded = TRY(ByteBuffer::create_uninitialized(decoded_size));
        size_t written = 0;
        if (!native_woff1_decode(data.data(), data.size(), decoded.data(), decoded.size(), &written) || written != decoded_size)
            return Error::from_string_literal("Unable to decode WOFF 1 web font");
        auto typeface = Gfx::Typeface::try_load_from_temporary_memory(decoded.bytes());
        if (typeface.is_error())
            return typeface.release_error();
        return NonnullRefPtr<Gfx::Typeface const> { typeface.release_value() };
    }
    if (mime_type_essence.has_value()
        && (*mime_type_essence == "font/woff2"sv || *mime_type_essence == "application/font-woff2"sv)) {
        if (data.size() > native_web_font_max_size)
            return Error::from_string_literal("Oversized WOFF 2 web font");
        auto const decoded_size = woff2::ComputeWOFF2FinalSize(data.data(), data.size());
        if (!decoded_size || decoded_size > native_web_font_max_size)
            return Error::from_string_literal("Invalid or oversized WOFF 2 web font");
        auto decoded = TRY(ByteBuffer::create_uninitialized(decoded_size));
        auto output = BoundedWOFF2Out(decoded.data(), decoded.size());
        if (!woff2::ConvertWOFF2ToTTF(data.data(), data.size(), &output) || output.Size() != decoded_size)
            return Error::from_string_literal("Unable to decode WOFF 2 web font");
        auto typeface = Gfx::Typeface::try_load_from_temporary_memory(decoded.bytes());
        if (typeface.is_error())
            return typeface.release_error();
        return NonnullRefPtr<Gfx::Typeface const> { typeface.release_value() };
    }
    if (mime_type_essence.has_value()
        && *mime_type_essence != "font/ttf"sv
        && *mime_type_essence != "application/x-font-ttf"sv
        && *mime_type_essence != "font/otf"sv)
        return Error::from_string_literal("Native profile supports TrueType, WOFF 1, and WOFF 2 web fonts");
    auto typeface = Gfx::Typeface::try_load_from_temporary_memory(data.bytes());
    if (typeface.is_error())
        return typeface.release_error();
    return NonnullRefPtr<Gfx::Typeface const> { typeface.release_value() };
}

void prepare_vector_font_data_off_thread(ByteBuffer, Function<void(ErrorOr<Core::AnonymousBuffer>)>&& on_complete)
{
    on_complete(Error::from_string_literal("Off-thread web-font preparation is unavailable in the native profile"));
}

}
