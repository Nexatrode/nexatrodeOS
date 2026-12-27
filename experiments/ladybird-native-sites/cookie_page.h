/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <LibHTTP/Cookie/ParsedCookie.h>
#include <LibWeb/Page/Page.h>
#include <LibURL/Origin.h>

namespace NativeWeb {

String cookie_request_value(URL::URL const&, Optional<URL::Origin> const& initiator, StringView method, bool top_level_navigation);
void cookie_store_response(URL::URL const&, HTTP::HeaderList const&);

// The browser currently has one foreground top-level page. This client gives
// that page a bounded, session-only upstream cookie jar. It deliberately does
// not persist cookie state. The native top-level navigation path may use it;
// Fetch credentials remain disabled.
class CookiePageClient final : public Web::PageClient {
    GC_CELL(CookiePageClient, Web::PageClient);
    GC_DECLARE_ALLOCATOR(CookiePageClient);

public:
    using ActiveDocumentCallback = void (*)(Web::DOM::Document&);
    using NewDocumentCallback = void (*)(Web::DOM::Document&);
    explicit CookiePageClient() = default;
    virtual ~CookiePageClient() override = default;

    void set_active_document_callback(ActiveDocumentCallback callback) { m_active_document_callback = callback; }
    void set_new_document_callback(NewDocumentCallback callback) { m_new_document_callback = callback; }
    void attach(Web::Page& page) { VERIFY(!m_page); m_page = &page; }
    virtual u64 id() const override { return 1; }
    virtual Web::Page& page() override { VERIFY(m_page); return *m_page; }
    virtual Web::Page const& page() const override { VERIFY(m_page); return *m_page; }
    virtual bool is_connection_open() const override { return true; }
    virtual bool is_headless() const override { return true; }
    virtual Gfx::Palette palette() const override;
    virtual Web::DevicePixelRect screen_rect() const override { return { 0, 0, 1024, 768 }; }
    virtual double zoom_level() const override { return 1; }
    virtual double device_pixel_ratio() const override { return 2; }
    virtual double device_pixels_per_css_pixel() const override { return 2; }
    virtual Web::CSS::PreferredColorScheme preferred_color_scheme() const override { return Web::CSS::PreferredColorScheme::Dark; }
    virtual Web::CSS::PreferredContrast preferred_contrast() const override { return Web::CSS::PreferredContrast::NoPreference; }
    virtual Web::CSS::PreferredMotion preferred_motion() const override { return Web::CSS::PreferredMotion::Reduce; }
    virtual size_t screen_count() const override { return 1; }
    virtual Queue<Web::QueuedInputEvent>& input_event_queue() override { return m_input; }
    virtual void report_finished_handling_input_event(u64 id, Web::EventResult) override { VERIFY(id == 1); ++input_completions; }
    virtual void request_frame() override { ++frame_requests; }
    virtual Web::Compositor::CompositorContextId allocate_compositor_context_id(Web::Compositor::PagePresentationRegistration) override;
    virtual void request_file(Web::FileRequest request) override;
    virtual Web::DisplayListPlayerType display_list_player_type() const override;
    virtual void page_did_create_new_document(Web::DOM::Document& document) override { ++documents_created; if (m_new_document_callback) m_new_document_callback(document); }
    virtual void page_did_start_loading(URL::URL const& url, bool is_redirect) override;
    virtual void page_did_change_active_document_in_top_level_browsing_context(Web::DOM::Document& document) override { if (m_active_document_callback) m_active_document_callback(document); }
    virtual void page_did_change_title(Utf16String const& title) override { last_title = title; }
    virtual HTTP::Cookie::VersionedCookie page_did_request_cookie(URL::URL const&, HTTP::Cookie::Source) override;
    virtual void page_did_set_cookie(URL::URL const&, HTTP::Cookie::ParsedCookie const&, HTTP::Cookie::Source) override;

    unsigned frame_requests { 0 };
    unsigned documents_created { 0 };
    unsigned input_completions { 0 };
    Utf16String last_title;

private:
    [[noreturn]] static void deny(char const* reason);
    virtual void visit_edges(Visitor& visitor) override { Base::visit_edges(visitor); visitor.visit(m_page); }
    GC::Ptr<Web::Page> m_page;
    ActiveDocumentCallback m_active_document_callback { nullptr };
    NewDocumentCallback m_new_document_callback { nullptr };
    Queue<Web::QueuedInputEvent> m_input;
};

}
