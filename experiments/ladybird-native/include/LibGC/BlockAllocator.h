/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/Vector.h>
#include <LibGC/Forward.h>
namespace GC {
enum class DeferDecommit { No, Yes };
// Single-mutator platform backend. Slots remain type-isolated for process life.
class GC_API BlockAllocator {
public:
    BlockAllocator() = default;
    ~BlockAllocator() = default;
    void* allocate_block(char const*);
    void deallocate_block(void*, DeferDecommit = DeferDecommit::Yes);
    size_t block_count() { return m_free.size(); }
    static void wake_decommit_worker_async() { } // No decommit worker in this backend.
private:
    Vector<void*> m_free;
    Vector<void*> m_chunks;
};
}
