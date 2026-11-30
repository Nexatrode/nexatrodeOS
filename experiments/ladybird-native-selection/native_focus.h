// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <LibWeb/DOM/Element.h>
namespace NativeFocus {
// Native single-document backend: only admitted, boxed inputs/buttons. This is
// intentionally not the upstream nested-frame/shadow focus-chain service.
void request(Web::DOM::Element&,bool blur);
}
