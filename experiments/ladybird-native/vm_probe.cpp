/* SPDX-License-Identifier: BSD-2-Clause */
#include <LibJS/Runtime/VM.h>
#include <LibJS/Runtime/Realm.h>
#include <LibJS/Runtime/ValueInlines.h>
#include <LibJS/Script.h>
#include <LibJS/NativeCases.h>
#include <LibGC/DeferGC.h>
#include <LibGC/Root.h>
#include <LibGC/Weak.h>
#include <LibGC/WeakInlines.h>
#include <LibCore/Timer.h>
#include <stdio.h>
#include <string.h>
#include <unicode/uclean.h>
#include <unicode/udata.h>
#include <unicode/uversion.h>
#include <unicode/uchar.h>
extern "C" unsigned char const icudt78_dat[];
extern "C" unsigned native_unicode_normalization_tests();
extern "C" unsigned long long native_unicode_property_signature();
extern "C" uint64_t native_us();
extern "C" size_t native_gc_reserved();
static thread_local uint64_t tls_test=0x123456789;
static unsigned collections;
static GC::Root<JS::Object> object_root;
static GC::Weak<JS::Object> object_weak;
static JS::Value run(JS::VM&vm,JS::Realm&realm,AK::StringView source){
    auto parsed=JS::Script::parse(source,realm,"native-test.js"sv);
    VERIFY(!parsed.is_error());auto script=parsed.release_value();
    auto value=vm.run(*script);VERIFY(!value.is_error());return value.release_value();
}
static void number(JS::VM&vm,JS::Realm&realm,AK::StringView source,double expected){
    auto value=run(vm,realm,source);VERIFY(value.is_number()&&value.as_double()==expected);
}
static void collect(GC::Heap&heap){
    auto before=collections;heap.collect_garbage();auto end=native_us()+5000000;
    while(heap.is_incremental_sweep_active()){VERIFY(native_us()<end);Core::Timer::pump();}
    VERIFY(collections>before);
}
__attribute__((noinline)) static void make_object(JS::VM&vm,JS::Realm&realm){
    auto value=run(vm,realm,"(()=>{let a={value:123};a.self=a;return a;})()"sv);
    VERIFY(value.is_object());object_root=&value.as_object();object_weak=&value.as_object();
}
__attribute__((noinline)) static void scrub_stack(){volatile uintptr_t pad[4096];for(auto&v:pad)v=0;asm volatile(""::"r"(&pad):"memory");}
extern "C" void init(){
    printf("LADYBIRD_VM|BOOT|native-LibJS|CPP-interpreter\n");
    VERIFY(tls_test==0x123456789);++tls_test;printf("LADYBIRD_VM|CHECK|native-TLS\n");
    UErrorCode icu_status=U_ZERO_ERROR;
    udata_setCommonData(icudt78_dat,&icu_status);VERIFY(U_SUCCESS(icu_status));
    udata_setFileAccess(UDATA_NO_FILES,&icu_status);VERIFY(U_SUCCESS(icu_status));
    u_init(&icu_status);VERIFY(U_SUCCESS(icu_status));
    UVersionInfo unicode_version;u_getUnicodeVersion(unicode_version);
    VERIFY(unicode_version[0]==17&&unicode_version[1]==0);
    printf("LADYBIRD_VM|CHECK|native-ICU|Unicode-17|in-image-data\n");
    printf("LADYBIRD_VM|CHECK|normalization-matrix|rows=%u\n",native_unicode_normalization_tests());
    printf("LADYBIRD_VM|CHECK|unicode-properties|signature=%016llx\n",native_unicode_property_signature());
    auto vm=JS::VM::create();printf("LADYBIRD_VM|CHECK|VM-created\n");
    auto context=JS::Realm::initialize_host_defined_realm(*vm,{},{});
    VERIFY(!context.is_error());auto execution=context.release_value();
    auto&realm=*execution->realm;printf("LADYBIRD_VM|CHECK|realm-created\n");
    vm->heap().register_sweep_callback([]{++collections;});
    number(*vm,realm,"let sum=0; for(let i=0;i<1000;i++){const o={value:i}; sum+=o.value;} sum;"sv,499500);
    printf("LADYBIRD_VM|CHECK|JavaScript-result|499500\n");
    number(*vm,realm,"(()=>{const π=7;return π*6;})()"sv,42);
    printf("LADYBIRD_VM|CHECK|Unicode-identifier|42\n");
    number(*vm,realm,"Number(12345678901234567890n * 3n % 97n) + JSON.parse('{\"x\":7}').x"sv,16);
    printf("LADYBIRD_VM|CHECK|BigInt-and-JSON\n");
    VERIFY(JS::Script::parse("const = ;"sv,realm,"invalid.js"sv).is_error());
    auto throwing=JS::Script::parse("throw new Error('expected');"sv,realm,"throw.js"sv);VERIFY(!throwing.is_error());
    VERIFY(vm->run(*throwing.release_value()).is_error());
    number(*vm,realm,"6*7"sv,42);
    printf("LADYBIRD_VM|CHECK|syntax-runtime-errors-and-recovery\n");
    for(auto const& test:native_cases){
        printf("LADYBIRD_VM|CASE-BEGIN|%s\n",test.name);
        auto result=run(*vm,realm,AK::StringView(test.source,strlen(test.source)));
        VERIFY(result.is_boolean()&&result.as_bool());
        if(test.after_jobs){
            collect(vm->heap());
            vm->run_queued_promise_jobs();
            auto after=run(*vm,realm,AK::StringView(test.after_jobs,strlen(test.after_jobs)));
            VERIFY(after.is_boolean()&&after.as_bool());
        }
        printf("LADYBIRD_VM|CASE-PASS|%s\n",test.name);
    }
    printf("LADYBIRD_VM|CHECK|broader-suite|cases=%lu\n",sizeof(native_cases)/sizeof(native_cases[0]));
    make_object(*vm,realm);collect(vm->heap());VERIFY(object_weak);
    auto kept=object_root->get(vm->names.value);VERIFY(!kept.is_error()&&kept.value().as_double()==123);
    printf("LADYBIRD_VM|CHECK|rooted-JS-cycle-survives\n");
    object_root=nullptr;
    for(unsigned i=0;i<3;++i){scrub_stack();collect(vm->heap());}
    VERIFY(!object_weak);printf("LADYBIRD_VM|CHECK|unrooted-JS-cycle-reclaimed\n");
    size_t previous=0;
    for(unsigned i=0;i<8;++i){
        number(*vm,realm,"(()=>{let s=0;for(let i=0;i<5000;++i){const a={n:i};s+=a.n;}return s;})()"sv,12497500);
        scrub_stack();collect(vm->heap());auto reserved=native_gc_reserved();
        auto unicode=run(*vm,realm,"'e\\u0301'.normalize()==='é' && 'Straße'.toUpperCase()==='STRASSE'"sv);
        VERIFY(unicode.is_boolean()&&unicode.as_bool());
        if(i>=4)VERIFY(reserved==previous);previous=reserved;
    }
    printf("LADYBIRD_VM|CHECK|eight-allocation-GC-rounds|collections=%u|gc-reserved=%lu\n",collections,previous);
    printf("LADYBIRD_VM|CHECK|Unicode-after-GC\n");
    VERIFY(tls_test==0x12345678a);
#ifdef NATIVE_VM_TEST_UNSUPPORTED
    printf("LADYBIRD_VM|CHECK|testing-unsupported-locale-formatting\n");
    run(*vm,realm,"new Intl.NumberFormat('en').format(42)"sv);
    VERIFY_NOT_REACHED();
#endif
    printf("LADYBIRD_VM|PASS|script-and-GC\n");
    // Keep the VM alive until this disposable process is destroyed.
    vm.leak_ref();execution.leak_ptr();
}
extern "C" void notified(unsigned){VERIFY_NOT_REACHED();}
