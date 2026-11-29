/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/HTML/PolicyContainers.h>
namespace NativeDocument {
class Settings final : public Web::HTML::EnvironmentSettingsObject {
    GC_CELL(Settings, Web::HTML::EnvironmentSettingsObject);
    GC_DECLARE_ALLOCATOR(Settings);
public:
    GC::Ptr<Web::DOM::Document> responsible_document() override { return document; }
    URL::URL api_base_url() const override { return URL::about_blank(); }
    URL::Origin origin() const override { return m_origin; }
    bool has_cross_site_ancestor() const override { return false; }
    GC::Ref<Web::HTML::PolicyContainer> policy_container() const override { return m_policy; }
    Web::HTML::CanUseCrossOriginIsolatedAPIs cross_origin_isolated_capability() const override { return Web::HTML::CanUseCrossOriginIsolatedAPIs::No; }
    double time_origin() const override { return m_time; }
    GC::Ptr<Web::DOM::Document> document;
private:
    Settings(NonnullOwnPtr<JS::ExecutionContext>);
    void visit_edges(Visitor&) override;
    URL::Origin m_origin;
    GC::Ref<Web::HTML::PolicyContainer> m_policy;
    double m_time;
};
void set_vm(JS::VM&);
}
