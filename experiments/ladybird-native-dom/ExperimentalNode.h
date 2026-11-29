/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <LibWeb/Bindings/PlatformObject.h>
#include <LibWeb/Bindings/ExperimentalNode.h>
#include <LibWeb/Bindings/ExperimentalDocument.h>

namespace Web::DOM {
// Explicitly transitional backend. Real upstream bindings and PlatformObject;
// this is NOT Web::DOM::Node, and the bounded parser test-tree still owns data.
class ExperimentalNode : public Bindings::PlatformObject {
    WEB_PLATFORM_OBJECT(ExperimentalNode, Bindings::PlatformObject);
    GC_DECLARE_ALLOCATOR(ExperimentalNode);
public:
    ExperimentalNode(JS::Realm&, size_t id, size_t epoch);
    virtual ~ExperimentalNode() override = default;
    JS::ThrowCompletionOr<String> text_content() const;
    JS::ThrowCompletionOr<void> set_text_content(String const&);
    JS::ThrowCompletionOr<String> id() const;
    JS::ThrowCompletionOr<void> set_id(String const&);
    JS::ThrowCompletionOr<GC::Ref<ExperimentalNode>> append_child(ExperimentalNode&);
protected:
    virtual void initialize(JS::Realm&) override;
    JS::ThrowCompletionOr<void> validate() const;
    size_t m_id;
    size_t m_epoch;
};

class ExperimentalDocument final : public ExperimentalNode {
    WEB_PLATFORM_OBJECT(ExperimentalDocument, ExperimentalNode);
    GC_DECLARE_ALLOCATOR(ExperimentalDocument);
public:
    ExperimentalDocument(JS::Realm&, size_t id, size_t epoch);
    JS::ThrowCompletionOr<ExperimentalNode*> get_element_by_id(String const&);
    JS::ThrowCompletionOr<GC::Ref<ExperimentalNode>> create_element(String const&);
    JS::ThrowCompletionOr<ExperimentalNode*> body();
private:
    virtual void initialize(JS::Realm&) override;
};
}
