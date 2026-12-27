/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <stddef.h>

namespace NativeWeb {

enum class NavigationCookieSameSite {
    Default,
    None,
    Strict,
    Lax,
};

// Apply SameSite using the actual request context. Cross-site Lax/Default
// cookies follow the safe-method exception only for top-level navigations;
// Strict cookies remain restricted to same-site requests. The request loader
// separately enforces whether cross-origin credentials are permitted.
constexpr bool cookie_is_allowed_for_request(NavigationCookieSameSite policy, bool same_site, bool top_level, bool safe_method)
{
    if (same_site || policy == NavigationCookieSameSite::None)
        return true;
    if (!top_level)
        return false;
    if (policy == NavigationCookieSameSite::Lax || policy == NavigationCookieSameSite::Default)
        return safe_method;
    return false;
}

constexpr bool cookie_store_has_capacity(size_t current_count, size_t maximum_count, bool removes_existing_cookie)
{
    return current_count < maximum_count || removes_existing_cookie;
}

template<typename StringType>
constexpr bool cookie_has_same_storage_key(StringType const& existing_name, StringType const& candidate_name,
    StringType const& existing_domain, StringType const& candidate_domain,
    StringType const& existing_path, StringType const& candidate_path)
{
    return existing_name == candidate_name && existing_domain == candidate_domain && existing_path == candidate_path;
}

}
