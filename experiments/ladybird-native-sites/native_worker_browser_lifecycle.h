/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <LibWeb/HTML/WorkerAgentForward.h>

namespace NativeWeb {

Web::HTML::WorkerAgentId native_worker_browser_start(Web::HTML::WorkerAgentStartRequest&&);
void native_worker_browser_terminate_worker(Web::HTML::WorkerAgentId, Web::HTML::WorkerAgentOwnerToken);
extern "C" void native_worker_browser_navigation_started();

}
