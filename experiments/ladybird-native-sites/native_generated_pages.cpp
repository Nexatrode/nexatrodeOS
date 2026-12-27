// SPDX-License-Identifier: BSD-2-Clause

#include <AK/StringBuilder.h>
#include <LibURL/URL.h>
#include <LibWeb/Loader/GeneratedPagesLoader.h>

namespace Web {

static void append_html_escaped(StringBuilder& builder, StringView text)
{
    for (auto character : text) {
        switch (character) {
        case '&':
            builder.append("&amp;"sv);
            break;
        case '<':
            builder.append("&lt;"sv);
            break;
        case '>':
            builder.append("&gt;"sv);
            break;
        case '"':
            builder.append("&quot;"sv);
            break;
        case '\'':
            builder.append("&#39;"sv);
            break;
        default:
            builder.append(character);
            break;
        }
    }
}

ErrorOr<String> load_error_page(URL::URL const& url, StringView error_message)
{
    StringBuilder builder;
    builder.append("<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Page could not be loaded</title><style>body{font:16px system-ui,sans-serif;max-width:48rem;margin:10vh auto;padding:0 1.5rem;color:#e7f4ff;background:#07111b}h1{font-size:1.6rem}code{overflow-wrap:anywhere;color:#72e5f2}.message{padding:1rem;background:#102533;border-radius:.75rem}</style></head><body><h1>Page could not be loaded</h1><p class=message>"sv);
    append_html_escaped(builder, error_message);
    builder.append("</p><p>Address: <code>"sv);
    auto serialized_url = url.to_byte_string();
    append_html_escaped(builder, serialized_url);
    builder.append("</code></p></body></html>"sv);
    return builder.to_string();
}

}
