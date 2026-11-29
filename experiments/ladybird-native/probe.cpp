/* SPDX-License-Identifier: BSD-2-Clause */
#include <LibJS/Heap/Cell.h>
#include <LibGC/Heap.h>
#include <LibGC/Root.h>
#include <LibGC/Weak.h>
#include <LibGC/WeakInlines.h>
#include <LibCore/Timer.h>
#include <stdio.h>
#include <setjmp.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <errno.h>
extern "C" uint64_t native_us();
extern "C" void native_register_snapshot(jmp_buf);
extern "C" size_t native_gc_reserved();
class ProbeCell final : public JS::Cell {
    GC_CELL(ProbeCell,JS::Cell);
    GC_DECLARE_ALLOCATOR(ProbeCell);
public:
    explicit ProbeCell(unsigned n):value(n){++constructed;}
    ~ProbeCell() override {++destroyed;}
    unsigned value;
    GC::Ptr<ProbeCell> child;
    inline static unsigned constructed=0,destroyed=0;
private:
    void visit_edges(GC::Cell::Visitor&v)override{Base::visit_edges(v);v.visit(child);}
};
GC_DEFINE_ALLOCATOR(ProbeCell);
static void collect(GC::Heap&h){
    h.collect_garbage();auto end=native_us()+5000000;
    while(h.is_incremental_sweep_active()){VERIFY(native_us()<end);Core::Timer::pump();}
}
__attribute__((noinline)) static void garbage(GC::Heap&h,unsigned n){for(unsigned i=0;i<n;i++)h.allocate<ProbeCell>(i);}
static GC::Root<ProbeCell> explicit_root;
static GC::Weak<ProbeCell> weak_child;
__attribute__((noinline)) static void make_graph(GC::Heap&h){
    auto a=h.allocate<ProbeCell>(123);auto b=h.allocate<ProbeCell>(456);a->child=b;b->child=a;explicit_root=a;weak_child=b;
}
__attribute__((noinline)) static void scrub_stack(){volatile uintptr_t pad[4096];for(auto&v:pad)v=0;asm volatile(""::"r"(&pad):"memory");}
static GC::Weak<ProbeCell> weak_stack;
__attribute__((noinline)) static void stack_root(GC::Heap&h){
    ProbeCell* volatile p=h.allocate<ProbeCell>(789).ptr();weak_stack=p;
    garbage(h,2000);collect(h);VERIFY(weak_stack&&p->value==789);
    printf("LADYBIRD|CHECK|conservative-stack-root-survives\n");p=nullptr;
}
extern "C" void init(){
    printf("LADYBIRD|BOOT|LibJS-Cell+LibGC|native-aarch64|single-mutator\n");
    AK::StackInfo stack;printf("LADYBIRD|STACK|base=%lx|top=%lx|size=%lu\n",stack.base(),stack.top(),stack.size());
    jmp_buf saved={};native_register_snapshot(saved);
    for(unsigned i=0;i<10;i++)VERIFY(saved[i]==0x1919+i);
    VERIFY(saved[12]>=stack.base()&&saved[12]<stack.top());
    printf("LADYBIRD|CHECK|AAPCS64-register-snapshot\n");
    {
    GC::Heap h([](auto&){});
    make_graph(h);garbage(h,10000);collect(h);
    VERIFY(explicit_root->value==123&&explicit_root->child->value==456&&weak_child);
    VERIFY(ProbeCell::destroyed>=9900);
    printf("LADYBIRD|CHECK|explicit-root-and-cycle-survive|created=%u|destroyed=%u\n",ProbeCell::constructed,ProbeCell::destroyed);
    auto before=ProbeCell::destroyed;
    garbage(h,400000);VERIFY(ProbeCell::destroyed>before);collect(h);
    VERIFY(explicit_root->value==123&&explicit_root->child->value==456&&weak_child);
    printf("LADYBIRD|CHECK|allocation-pressure-automatic-GC|created=%u|destroyed=%u\n",ProbeCell::constructed,ProbeCell::destroyed);
    explicit_root=nullptr;scrub_stack();collect(h);scrub_stack();collect(h);
    VERIFY(!weak_child);printf("LADYBIRD|CHECK|unrooted-graph-reclaimed|destroyed=%u\n",ProbeCell::destroyed);
    stack_root(h);scrub_stack();collect(h);scrub_stack();collect(h);VERIFY(!weak_stack);
    printf("LADYBIRD|CHECK|stack-root-released-and-weak-cleared\n");
    auto reserved=native_gc_reserved();
    for(unsigned round=0;round<8;round++){garbage(h,12000);scrub_stack();collect(h);VERIFY(ProbeCell::constructed-ProbeCell::destroyed<100);VERIFY(native_gc_reserved()==reserved);}
    printf("LADYBIRD|CHECK|eight-reuse-rounds|reserved=%lu|live=%u\n",reserved,ProbeCell::constructed-ProbeCell::destroyed);
    }
    VERIFY(ProbeCell::constructed==ProbeCell::destroyed);
    errno=0;void*too_large=malloc(33*1024*1024);VERIFY(!too_large&&errno==ENOMEM);
    void*small=malloc(64);VERIFY(small);free(small);
    errno=0;VERIFY(mmap(nullptr,1,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0)==MAP_FAILED&&errno==ENOTSUP);
    printf("LADYBIRD|CHECK|allocation-quota-and-unsupported-mapping-denied\n");
    printf("LADYBIRD|PASS|created=%u|destroyed=%u|live=0\n",ProbeCell::constructed,ProbeCell::destroyed);
}
extern "C" void notified(unsigned){VERIFY_NOT_REACHED();}
