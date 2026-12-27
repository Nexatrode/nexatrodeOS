// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <AK/FlyString.h>
#include <AK/String.h>
#include <LibGC/Root.h>
#include <LibJS/Heap/Cell.h>
#include <LibWeb/Forward.h>
namespace NativeParser {
class Scope {
 GC::Root<JS::Cell> m_owner;
 void* m_previous;
 bool m_temporary_owner { false };
public:
 explicit Scope(Web::HTML::HTMLParser&);
 ~Scope();
 Scope(Scope const&)=delete;
 Scope& operator=(Scope const&)=delete;
};
bool live(Web::HTML::HTMLParser&);
void retire_stale(Web::HTML::HTMLParser&);
void created();
void prepared();
void checkpoint();
void finish(Web::HTML::HTMLParser&);
AK::String string(u8 const*,size_t);
AK::FlyString identifier(u8 const*,size_t);
void headless(Web::DOM::Document&,Web::DOM::Element&);
}
