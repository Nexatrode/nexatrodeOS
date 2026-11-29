/* SPDX-License-Identifier: BSD-2-Clause */
#include <LibCore/EventLoop.h>
#include <LibCore/Timer.h>
#include <stdio.h>
extern "C" uint64_t native_us();
namespace Core {
EventLoop::EventLoop() : m_previous(s_current) { s_current = this; }
EventLoop::~EventLoop() { VERIFY(s_current == this); s_current = m_previous; }
EventLoop& EventLoop::current() { VERIFY(s_current); return *s_current; }
bool EventLoop::is_running() { return s_current; }
void EventLoop::wake() { /* Cooperative pump observes all queued work directly. */ }
void EventLoop::quit(int code) { m_exit = true; m_result = code; }
void EventLoop::deferred_invoke(Function<void()> function)
{
    if (m_deferred.size() >= 256) {
        printf("LIBWEB|DENY|headless-event-queue-limit\n");
        VERIFY_NOT_REACHED();
    }
    m_deferred.append(move(function));
}
size_t EventLoop::pump(WaitMode)
{
    auto ready = move(m_deferred);
    size_t count = 0;
    for (auto& function : ready) {
        if (m_exit)
            break;
        function();
        ++count;
    }
    if (!m_exit)
        Timer::pump();
    return count;
}
void EventLoop::spin_until(Function<bool()> goal)
{
    VERIFY(++m_nesting <= 16);
    auto deadline = native_us() + 5000000;
    while (!m_exit && !goal()) {
        if (native_us() >= deadline) {
            printf("LIBWEB|DENY|headless-event-loop-deadline\n");
            VERIFY_NOT_REACHED();
        }
        pump(WaitMode::PollForEvents);
        asm volatile("yield");
    }
    --m_nesting;
}
int EventLoop::exec() { spin_until([this] { return m_exit; }); return m_result; }
}
