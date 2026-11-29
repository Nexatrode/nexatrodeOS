/* SPDX-License-Identifier: BSD-2-Clause */
#include "headless_page.h"
#include <LibCore/EventLoop.h>
#include <LibWeb/Platform/EventLoopPlugin.h>
#include <LibWeb/Platform/Timer.h>
#include <LibGC/Function.h>
#include <LibGC/Weak.h>
#include <LibSync/Mutex.h>

static GC::Weak<Web::Page> retired_page;
static GC::Weak<NativeWeb::HeadlessPageClient> retired_client;

static void headless_checks(JS::VM& vm, JS::Realm& realm)
{
    using namespace Web;
    auto& loop=Core::EventLoop::current();
    auto client=GC::make_root(vm.heap().allocate<NativeWeb::HeadlessPageClient>());
    auto page=GC::make_root(Page::create(vm,*client));client->attach(*page);
    VERIFY(page->client().is_headless() && !page->has_compositor_host());
    page->ensure_compositor_host();VERIFY(!page->has_compositor_host());
    auto point=page->device_to_css_point({80,120});
    VERIFY(point.x()==40 && point.y()==60);
    auto back=page->css_to_device_point(point);VERIFY(back.x()==80 && back.y()==120);
    client->request_frame();VERIFY(client->frame_requests==1);
    bool denied=false;
    client->request_file(FileRequest("not-a-real-file",[&](ErrorOr<i32> result){VERIFY(result.is_error());denied=true;}));
    VERIFY(denied);
    printf("LIBWEB|CHECK|upstream-headless-Page-client-and-service-boundary\n");
    static Platform::EventLoopPlugin plugin;
    Platform::EventLoopPlugin::install(plugin);
    Vector<unsigned> order;
    plugin.deferred_invoke(GC::create_function(vm.heap(),[&]{order.append(1);plugin.deferred_invoke(GC::create_function(vm.heap(),[&]{order.append(3);}));}));
    plugin.deferred_invoke(GC::create_function(vm.heap(),[&]{order.append(2);}));
    collect(vm);
    VERIFY(loop.pump(Core::EventLoop::WaitMode::PollForEvents)==2);
    VERIFY(order.size()==2 && order[0]==1 && order[1]==2);
    plugin.spin_until(GC::create_function(vm.heap(),[&]{return order.size()==3;}));
    VERIFY(order[2]==3);
    printf("LIBWEB|CHECK|upstream-event-loop-plugin-FIFO-and-GC\n");
    unsigned fires=0;
    auto timer=GC::make_root(Platform::Timer::create_single_shot(vm.heap(),2,GC::create_function(vm.heap(),[&]{++fires;})));
    timer->start();collect(vm);
    plugin.spin_until(GC::create_function(vm.heap(),[&]{return fires==1;}));
    VERIFY(!timer->is_active() && timer->is_single_shot() && timer->interval()==2);
    timer->restart(1);plugin.spin_until(GC::create_function(vm.heap(),[&]{return fires==2;}));
    timer->set_single_shot(false);timer->start(1);
    plugin.spin_until(GC::create_function(vm.heap(),[&]{return fires>=5;}));
    timer->stop();auto stopped=fires;
    for(unsigned i=0;i<8;++i)loop.pump(Core::EventLoop::WaitMode::PollForEvents);
    VERIFY(fires==stopped && !timer->is_active());
    timer->set_active(true);VERIFY(timer->is_active());timer->set_active(false);VERIFY(!timer->is_active());
    unsigned orphan_fires=0;
    GC::Weak<Platform::Timer> orphan;
    {
        auto active=Platform::Timer::create_single_shot(vm.heap(),2,GC::create_function(vm.heap(),[&]{++orphan_fires;}));
        orphan=active.ptr();active->start();
    }
    collect(vm);VERIFY(orphan);
    plugin.spin_until(GC::create_function(vm.heap(),[&]{return orphan_fires==1;}));
    collect(vm);VERIFY(!orphan);
    bool fired_early=false;
    auto victim=Core::Timer::create_single_shot(0,[&]{fired_early=true;});
    auto rescheduler=Core::Timer::create_single_shot(0,[&]{victim->restart(50);});
    victim->start();victim->start(99);VERIFY(victim->interval()==0);
    rescheduler->start();loop.pump(Core::EventLoop::WaitMode::PollForEvents);
    VERIFY(!fired_early && victim->is_active());victim->stop();
    printf("LIBWEB|CHECK|upstream-platform-timers-repeat-restart-cancel-and-GC\n");
    {
        Core::EventLoop nested;
        bool ran=false,ran_after_quit=false;
        nested.deferred_invoke([&]{ran=true;nested.quit(7);});
        nested.deferred_invoke([&]{ran_after_quit=true;});
        VERIFY(nested.exec()==7 && ran && !ran_after_quit);
    }
    VERIFY(&Core::EventLoop::current()==&loop);
    collect(vm);
    VERIFY(page->client().id()==1 && client->page().client().id()==1);
    retired_page=page.ptr();retired_client=client.ptr();
    printf("LIBWEB|CHECK|nested-loop-quit-and-Page-GC-survival\n");
    Sync::Mutex mutex;
    VERIFY(mutex.try_lock());VERIFY(!mutex.try_lock());mutex.unlock();
    { Sync::MutexLocker locker(mutex);VERIFY(!mutex.try_lock()); }
    VERIFY(mutex.try_lock());mutex.unlock();
    Sync::RecursiveMutex recursive;
    recursive.lock();recursive.lock();recursive.unlock();recursive.unlock();
    static_assert(!__is_constructible(Sync::MutexLocker<Sync::Mutex>,Sync::MutexLocker<Sync::Mutex> const&));
    printf("LIBWEB|CHECK|checked-single-mutator-lock-policy\n");
    (void)realm;
}

static void headless_cleanup_checks(JS::VM& vm)
{
    collect(vm);
    VERIFY(!retired_page && !retired_client);
    printf("LIBWEB|CHECK|unrooted-Page-client-cycle-collected\n");
}
