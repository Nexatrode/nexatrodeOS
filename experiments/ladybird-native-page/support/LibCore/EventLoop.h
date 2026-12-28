/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/Function.h>
#include <AK/Noncopyable.h>
#include <AK/Vector.h>
namespace Core {
// Native single-mutator backend. No fd, signal, process or thread dispatcher.
class EventLoop {
    AK_MAKE_NONCOPYABLE(EventLoop);
    AK_MAKE_NONMOVABLE(EventLoop);
public:
    enum class WaitMode { WaitForEvents, PollForEvents };
    EventLoop();
    ~EventLoop();
    int exec();
    size_t pump(WaitMode = WaitMode::WaitForEvents);
    void spin_until(Function<bool()>);
    void deferred_invoke(Function<void()>);
    void wake();
    void quit(int);
    bool has_pending_callbacks() const { return !m_deferred.is_empty(); }
    bool was_exit_requested() const { return m_exit; }
    static bool is_running();
    static EventLoop& current();
private:
    inline static EventLoop* s_current = nullptr;
    EventLoop* m_previous = nullptr;
    Vector<Function<void()>> m_deferred;
    bool m_exit = false;
    int m_result = 0;
    unsigned m_nesting = 0;
};
inline void deferred_invoke(Function<void()> function) { EventLoop::current().deferred_invoke(move(function)); }
}
