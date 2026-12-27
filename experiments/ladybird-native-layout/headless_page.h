/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <LibWeb/Page/Page.h>
#include <LibWeb/HTML/WorkerAgentParent.h>
#include <stdio.h>
namespace NativeWeb {
class HeadlessPageClient final : public Web::PageClient {
    GC_CELL(HeadlessPageClient, Web::PageClient);
    GC_DECLARE_ALLOCATOR(HeadlessPageClient);
public:
    explicit HeadlessPageClient() = default;
    virtual ~HeadlessPageClient() override = default;
    void attach(Web::Page& page) { VERIFY(!m_page);m_page=&page; }
    virtual u64 id() const override { return 1; }
    virtual Web::Page& page() override { VERIFY(m_page);return *m_page; }
    virtual Web::Page const& page() const override { VERIFY(m_page);return *m_page; }
    virtual bool is_connection_open() const override { return true; }
    virtual bool is_headless() const override { return true; }
#ifdef NATIVE_LAYOUT_PAINTABLE_CANDIDATE
    virtual Gfx::Palette palette() const override;
#else
    virtual Gfx::Palette palette() const override { deny("headless-palette"); }
#endif
    virtual Web::DevicePixelRect screen_rect() const override { return {0,0,1024,768}; }
    virtual double zoom_level() const override { return 1; }
    virtual double device_pixel_ratio() const override { return 2; }
    virtual double device_pixels_per_css_pixel() const override { return 2; }
    virtual Web::CSS::PreferredColorScheme preferred_color_scheme() const override { return Web::CSS::PreferredColorScheme::Dark; }
    virtual Web::CSS::PreferredContrast preferred_contrast() const override { return Web::CSS::PreferredContrast::NoPreference; }
    virtual Web::CSS::PreferredMotion preferred_motion() const override { return Web::CSS::PreferredMotion::Reduce; }
    virtual size_t screen_count() const override { return 1; }
    virtual Queue<Web::QueuedInputEvent>& input_event_queue() override { return m_input; }
    virtual void report_finished_handling_input_event(u64 id, Web::EventResult) override { VERIFY(id==1);++input_completions; }
    virtual void request_frame() override { ++frame_requests; }
    virtual Web::Compositor::CompositorContextId allocate_compositor_context_id(Web::Compositor::PagePresentationRegistration) override { deny("headless-compositor-context"); }
    virtual void request_file(Web::FileRequest request) override;
    virtual Web::DisplayListPlayerType display_list_player_type() const override { deny("headless-display-list"); }
    virtual Web::HTML::WorkerAgentId start_worker_agent(Web::HTML::WorkerAgentStartRequest&& request) override
    {
        // The Microkit worker protection domain is not composed yet. Fail
        // through Ladybird's normal queued worker error path rather than
        // returning the default null ID and leaving the Worker pending forever.
        Web::HTML::WorkerAgentParent::did_fail_loading_worker_script(request.owner_token);
        return {};
    }
    virtual void close_worker_agent(Web::HTML::WorkerAgentId, Web::HTML::WorkerAgentOwnerToken) override { }
    virtual void page_did_create_new_document(Web::DOM::Document&) override { ++documents_created; }
    virtual void page_did_change_title(Utf16String const& title) override { last_title=title; }
    unsigned frame_requests=0,documents_created=0,input_completions=0;
    Utf16String last_title;
private:
    [[noreturn]] static void deny(char const* reason) { printf("LIBWEB|DENY|%s\n",reason);VERIFY_NOT_REACHED(); }
    virtual void visit_edges(Visitor& visitor) override { Base::visit_edges(visitor);visitor.visit(m_page); }
    GC::Ptr<Web::Page> m_page;
    Queue<Web::QueuedInputEvent> m_input;
};
}
