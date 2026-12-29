/* SPDX-License-Identifier: BSD-2-Clause */
#include "css_limits.h"
#include <cassert>

int main()
{
    using NativeCSSLimits::admits_rules;
    using NativeCSSLimits::author_rule_visits;
    assert(author_rule_visits == 512);
    assert(admits_rules(0, 0));
    assert(admits_rules(0, 64));
    assert(admits_rules(0, 301));
    assert(admits_rules(256, 256));
    assert(!admits_rules(0, 513));
    assert(!admits_rules(512, 1));
    assert(!admits_rules(513, 0));
    assert(!admits_rules(1, static_cast<size_t>(-1)));
    assert(admits_rules(0, 1133, NativeCSSLimits::html_document_rule_visits));
    assert(!admits_rules(NativeCSSLimits::html_document_rule_visits, 1, NativeCSSLimits::html_document_rule_visits));
    assert(admits_rules(0, 2598, NativeCSSLimits::https_stylesheet_rule_visits));
    assert(!admits_rules(NativeCSSLimits::https_stylesheet_rule_visits, 1, NativeCSSLimits::https_stylesheet_rule_visits));
}
