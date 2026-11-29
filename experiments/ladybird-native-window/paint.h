/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
namespace Web { class Page; namespace DOM { class Document; } namespace Layout { class LayoutState; class Viewport; } }
namespace NativePaint {
void capture(Web::Layout::LayoutState const&,Web::Layout::Viewport const&);
void demo(Web::DOM::Document&,Web::Page&);
}
