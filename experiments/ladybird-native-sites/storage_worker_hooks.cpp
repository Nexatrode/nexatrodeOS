/* SPDX-License-Identifier: BSD-2-Clause */
#include <cookie_page.h>

#if defined(LADYBIRD_STORAGE_WORKERS)
#    include "native_worker_browser_lifecycle.h"
#else
#    include <LibWeb/HTML/WorkerAgentParent.h>
#    include <LibWeb/HTML/WorkerAgentTypes.h>
#endif

namespace NativeWeb {

Web::HTML::WorkerAgentId CookiePageClient::start_worker_agent(Web::HTML::WorkerAgentStartRequest&& request)
{
#if defined(LADYBIRD_STORAGE_WORKERS)
    return native_worker_browser_start(move(request));
#else
    Web::HTML::WorkerAgentParent::did_fail_loading_worker_script(request.owner_token);
    return {};
#endif
}

void CookiePageClient::close_worker_agent(Web::HTML::WorkerAgentId agent_id, Web::HTML::WorkerAgentOwnerToken owner_token)
{
#if defined(LADYBIRD_STORAGE_WORKERS)
    native_worker_browser_terminate_worker(agent_id, owner_token);
#else
    (void)agent_id;
    (void)owner_token;
#endif
}

}
