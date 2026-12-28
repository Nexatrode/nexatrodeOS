/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/Function.h>
#include <AK/Optional.h>
#include <AK/RefCounted.h>
#include <AK/RefPtr.h>
#include <AK/Vector.h>
#include <AK/QuickSort.h>
extern "C" uint64_t native_us();
namespace Core {
// Same instance fields as the prerequisite's timer; added API is layout-neutral.
class Timer : public RefCounted<Timer> {
public:
    static NonnullRefPtr<Timer> create() { return adopt_ref(*new Timer); }
    static NonnullRefPtr<Timer> create_repeating(int ms, Function<void()> callback) {
        auto t=create(); t->set_interval(ms); t->on_timeout=move(callback); return t;
    }
    static NonnullRefPtr<Timer> create_single_shot(int ms, Function<void()> callback) {
        auto t=create_repeating(ms,move(callback));t->set_single_shot(true);return t;
    }
    Timer() { m_next=s_head; s_head=this; }
    ~Timer() { for(size_t i=0;i<s_tickets.size();++i)if(s_tickets[i].timer==this){s_tickets.remove(i);break;} for(auto**p=&s_head;*p;p=&(*p)->m_next) if(*p==this){*p=m_next;break;} }
    void set_interval(int ms) { VERIFY(ms>=0); m_ms=ms; }
    int interval() const { return m_ms; }
    void set_single_shot(bool v) { m_single=v; }
    bool is_single_shot() const { return m_single; }
    bool is_active() const { return m_active; }
    void set_active(bool v) { if(v) start(); else stop(); }
    void start() { if(m_active)return; m_due=native_us()+uint64_t(m_ms)*1000; m_active=true;
        for(auto& ticket:s_tickets)if(ticket.timer==this){ticket.order=++s_order;return;}
        VERIFY(s_tickets.size()<256);s_tickets.append({this,++s_order});
    }
    void start(int ms) { if(m_active)return; set_interval(ms); start(); }
    void restart() { stop(); start(); }
    void restart(int ms) { stop(); start(ms); }
    void stop() { m_active=false; }
    static Optional<uint64_t> next_deadline_us()
    {
        Optional<uint64_t> deadline;
        for (auto* timer = s_head; timer; timer = timer->m_next) {
            if (timer->m_active && (!deadline.has_value() || timer->m_due < *deadline))
                deadline = timer->m_due;
        }
        return deadline;
    }
    static void pump() {
        Vector<NonnullRefPtr<Timer>> due;
        auto now=native_us();
        for(auto*t=s_head;t;t=t->m_next) if(t->m_active&&now>=t->m_due) due.append(*t);
        quick_sort(due,[](auto const& a,auto const& b){return a->m_due==b->m_due?order(a.ptr())<order(b.ptr()):a->m_due<b->m_due;});
        for(auto&t:due) if(t->m_active && now>=t->m_due){t->m_active=!t->m_single;t->m_due=now+uint64_t(t->m_ms)*1000;if(t->on_timeout)t->on_timeout();}
    }
    Function<void()> on_timeout;
private:
    struct Ticket {Timer* timer;uint64_t order;};
    inline static Vector<Ticket> s_tickets;
    inline static uint64_t s_order=0;
    static uint64_t order(Timer* timer){for(auto const& ticket:s_tickets)if(ticket.timer==timer)return ticket.order;VERIFY_NOT_REACHED();}
    inline static Timer* s_head=nullptr;
    Timer* m_next=nullptr;
    uint64_t m_due=0;
    int m_ms=0;
    bool m_active=false, m_single=false;
};
}
