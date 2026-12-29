/* Actual TCP lifecycle across every private desktop endpoint, including ahead RX. */
#include <stdio.h>
#define DESKTOP_BROWSER_NETWORK 1
#define DESKTOP_PRIVATE_TCP 1
#define LADYBIRD_WORKER_TCP 1
#define SIMPLEX_LOCK_LIFECYCLE 1
#define DESKTOP_LOCK_NETWORK 1
#define NEXAWAL_UTM_WIDE_RX 1
#define NEXAWAL_UTM_RX_NOTIFY 1
#define NEXAWAL_UTM_RX_AHEAD 1
#define main unused_receive_tests
#include "haskell_tcp_receive_test.c"
#undef main
static void zero(const void *p,size_t n) {const uint8_t *b=p;for(size_t i=0;i<n;++i)assert(!b[i]);}
int main(void)
{
    static uint64_t agent[512],wallet[512],browser[512],worker[512],second_worker[512];
    haskell_tcp_page=(uintptr_t)agent;wallet_tcp_page=(uintptr_t)wallet;browser_tcp_page=(uintptr_t)browser;
    browser_worker_tcp_page=(uintptr_t)worker;
    browser_worker_tcp_page_2=(uintptr_t)second_worker;
    unsigned channels[]={HASKELL_TCP_CHANNEL,WALLET_TCP_CHANNEL,SHELL_TCP_CHANNEL,WORKER_TCP_CHANNEL,BROWSER_TCP_CHANNEL,BROWSER_WORKER_TCP_CHANNEL,BROWSER_WORKER_TCP_CHANNEL_2};
    for(unsigned i=0;i<sizeof(channels)/sizeof(channels[0]);++i){assert(!desktop_tcp_permitted(channels[i],false));assert(desktop_tcp_permitted(channels[i],true));}
    assert(desktop_tcp_permitted(SIMPLEX_NET_MANAGER_CHANNEL,false));
    assert(!haskell_simplex_network_transition(true,1));
    for(unsigned round=1;round<=4;++round){
        for(unsigned slot=0;slot<HASKELL_TCP_SESSIONS;++slot){
            sessions[slot].pcb=&pcb;sessions[slot].state=CONNECTED;sessions[slot].rx_length=42;sessions[slot].rx_head=123;sessions[slot].rx_waiting=true;
            memset(rx_buffer(&sessions[slot]),0x73,RX_CAPACITY+ahead_limit(&sessions[slot]));
            memset(&dns_slots.slots[slot],0x64,sizeof(dns_slots.slots[slot]));
        }
        memset(agent,0x62,sizeof(agent));memset(wallet,0x63,sizeof(wallet));memset(browser,0x64,sizeof(browser));memset(worker,0x65,sizeof(worker));
        memset(second_worker,0x66,sizeof(second_worker));
        assert(haskell_simplex_network_transition(false,round));
        assert(haskell_simplex_network_cleared()&&!haskell_simplex_network_active());
        zero(agent,sizeof(agent));zero(wallet,sizeof(wallet));zero(browser,sizeof(browser));zero(worker,sizeof(worker));
        zero(second_worker,sizeof(second_worker));
        for(unsigned slot=0;slot<HASKELL_TCP_SESSIONS;++slot)zero(&sessions[slot],sizeof(sessions[slot]));
        assert(!haskell_simplex_network_transition(true,round+1));
        assert(haskell_simplex_network_transition(true,round));
        assert(haskell_simplex_network_active());
        assert(!haskell_simplex_network_transition(true,round));
    }
    const unsigned page_slot = HASKELL_TCP_BROWSER_SLOT;
    const unsigned worker_slot = HASKELL_TCP_BROWSER_WORKER_SLOT;
    const unsigned second_slot = HASKELL_TCP_BROWSER_WORKER_SLOT_2;
    assert(desktop_tcp_slot(BROWSER_WORKER_TCP_CHANNEL, page_slot) == (int)worker_slot);
    assert(desktop_tcp_slot(BROWSER_TCP_CHANNEL, worker_slot) == (int)page_slot);
    assert(desktop_tcp_slot(HASKELL_TCP_CHANNEL, worker_slot) == -1);
    assert(desktop_tcp_slot(BROWSER_WORKER_TCP_CHANNEL_2, worker_slot) == (int)second_slot);
    haskell_tcp_select(second_slot, true);
    assert((uintptr_t)page() == browser_worker_tcp_page_2);
    haskell_tcp_select(worker_slot, true);
    assert((uintptr_t)page() == browser_worker_tcp_page);

    sessions[page_slot].rx_length = 1;
    sessions[worker_slot].rx_length = 1;
    sessions[second_slot].rx_length = 1;
    dns_slots.slots[worker_slot].state = DNS_SLOT_PENDING;
    assert(haskell_tcp_cancel() == HASKELL_TCP_CLOSED);
    assert(dns_slots.slots[worker_slot].state == DNS_SLOT_IDLE);
    assert(sessions[worker_slot].rx_length == 0);
    assert(sessions[page_slot].rx_length == 1);
    assert(sessions[second_slot].rx_length == 1);

    /* A late callback for a canceled worker must not fill a later lookup. */
    assert(dns_slot_begin(&dns_slots, worker_slot));
    uintptr_t old = (dns_generations[worker_slot] << 3) | (worker_slot + 1);
    ++dns_generations[worker_slot];
    dns_found("old.example", NULL, (void *)old);
    assert(dns_slots.slots[worker_slot].state == DNS_SLOT_PENDING);
    uintptr_t current = (dns_generations[worker_slot] << 3) | (worker_slot + 1);
    dns_found("new.example", NULL, (void *)current);
    assert(dns_slots.slots[worker_slot].state == DNS_SLOT_FAILED);

    memset(browser, 0x64, sizeof(browser));
    memset(worker, 0x65, sizeof(worker));
    memset(second_worker, 0x66, sizeof(second_worker));
    memset(rx_buffer(&sessions[page_slot]), 0x66, RX_CAPACITY);
    memset(rx_buffer(&sessions[worker_slot]), 0x67, RX_CAPACITY);
    memset(rx_buffer(&sessions[second_slot]), 0x68, RX_CAPACITY);
    wallet[0] = 0x68;
    haskell_browser_tcp_reset();
    zero(browser, sizeof(browser));
    zero(worker, sizeof(worker));
    zero(second_worker, sizeof(second_worker));
    zero(rx_buffer(&sessions[page_slot]), RX_CAPACITY);
    zero(rx_buffer(&sessions[worker_slot]), RX_CAPACITY);
    zero(rx_buffer(&sessions[second_slot]), RX_CAPACITY);
    assert(wallet[0] == 0x68);
    puts("PASS seven TCP slots, independent browser cancel, stale DNS fencing and browser-only reset");
}
