/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <LibWeb/Fetch/Infrastructure/FetchAlgorithms.h>
#include <LibWeb/Fetch/Infrastructure/HTTP/Requests.h>
#include <LibWeb/HTML/Scripting/WorkerEnvironmentSettingsObject.h>

namespace NativeWeb {

void reset_worker_module_budget(bool has_module_entry_point);
bool reserve_worker_module();

void native_worker_perform_fetch(
    GC::Ref<Web::HTML::WorkerEnvironmentSettingsObject>,
    GC::Ref<Web::Fetch::Infrastructure::Request>,
    bool is_dependency, bool is_module,
    Web::Fetch::Infrastructure::FetchAlgorithms::ProcessResponseConsumeBodyFunction);

}
