/* Candidate bounded backing for microkit-region-system-candidate.rs.inc.
 *
 * Reservations are fully charged to the process heap because this Microkit
 * profile has no arbitrary virtual-memory mapping capability. The existing
 * runtime must keep malloc/sbrk bounded. Commit and decommit scrub memory but
 * do not change page permissions. The heap ABI below is Ladybird's
 * LibAllocator bridge. This file is not linked into production.
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

enum { NEXATRODE_REGION_PAGE_SIZE = 4096, NEXATRODE_REGION_SLOTS = 64 };
enum { NEXATRODE_HEAP_PARTITIONS = 14 };

struct allocation_header {
    void *base;
    size_t size;
    size_t alignment;
    uint8_t domain;
    uintptr_t magic;
};

#define NEXATRODE_ALLOCATION_MAGIC ((uintptr_t)0x4e58414c4c4f4341ULL)

void *ladybird_heap_alloc(uint8_t domain, size_t size, size_t alignment)
{
    if (domain >= NEXATRODE_HEAP_PARTITIONS)
        return NULL;
    if (alignment < _Alignof(max_align_t))
        alignment = _Alignof(max_align_t);
    if ((alignment & (alignment - 1)) != 0 ||
        size > SIZE_MAX - alignment - sizeof(struct allocation_header))
        return NULL;

    size_t actual_size = size ? size : 1;
    if (actual_size > SIZE_MAX - alignment - sizeof(struct allocation_header))
        return NULL;
    void *base = malloc(actual_size + alignment + sizeof(struct allocation_header));
    if (!base)
        return NULL;

    uintptr_t first = (uintptr_t)base + sizeof(struct allocation_header);
    uintptr_t aligned = (first + alignment - 1) & ~(uintptr_t)(alignment - 1);
    struct allocation_header *header = (struct allocation_header *)aligned - 1;
    *header = (struct allocation_header){
        .base = base,
        .size = actual_size,
        .alignment = alignment,
        .domain = domain,
        .magic = NEXATRODE_ALLOCATION_MAGIC,
    };
    return (void *)aligned;
}

void ladybird_heap_free(void *pointer)
{
    if (!pointer)
        return;
    struct allocation_header *header = (struct allocation_header *)pointer - 1;
    if (header->magic != NEXATRODE_ALLOCATION_MAGIC)
        abort();
    void *base = header->base;
    *header = (struct allocation_header){ 0 };
    free(base);
}

void *ladybird_heap_realloc(uint8_t domain, void *pointer, size_t size)
{
    if (!pointer)
        return ladybird_heap_alloc(domain, size, _Alignof(max_align_t));
    if (domain >= NEXATRODE_HEAP_PARTITIONS)
        return NULL;

    struct allocation_header *old_header = (struct allocation_header *)pointer - 1;
    if (old_header->magic != NEXATRODE_ALLOCATION_MAGIC)
        abort();
    size_t old_size = old_header->size;
    size_t alignment = old_header->alignment;
    if (old_header->domain != domain)
        abort();
    void *replacement = ladybird_heap_alloc(domain, size, alignment);
    if (!replacement)
        return NULL;
    memcpy(replacement, pointer, old_size < size ? old_size : size);
    ladybird_heap_free(pointer);
    return replacement;
}

struct region_record {
    uint8_t *base;
    size_t size;
    bool live;
};

static struct region_record s_regions[NEXATRODE_REGION_SLOTS];

static bool range_is_inside(uintptr_t base, size_t extent, uintptr_t address, size_t size)
{
    if (address < base || size > extent)
        return false;
    uintptr_t offset = address - base;
    return offset <= extent - size;
}

void *nexatrode_region_reserve(size_t size, const char *name)
{
    (void)name;
    if (!size || size % NEXATRODE_REGION_PAGE_SIZE != 0)
        return NULL;

    size_t slot = NEXATRODE_REGION_SLOTS;
    for (size_t i = 0; i < NEXATRODE_REGION_SLOTS; ++i) {
        if (!s_regions[i].live) {
            slot = i;
            break;
        }
    }
    if (slot == NEXATRODE_REGION_SLOTS)
        return NULL;

    void *base = ladybird_heap_alloc(0, size, NEXATRODE_REGION_PAGE_SIZE);
    if (!base)
        return NULL;
    s_regions[slot] = (struct region_record){ .base = base, .size = size, .live = true };
    return base;
}

bool nexatrode_region_try_commit(void *address, size_t size)
{
    uintptr_t start = (uintptr_t)address;
    if (!address || start % NEXATRODE_REGION_PAGE_SIZE || !size ||
        size % NEXATRODE_REGION_PAGE_SIZE != 0)
        return false;
    for (size_t i = 0; i < NEXATRODE_REGION_SLOTS; ++i) {
        struct region_record *record = &s_regions[i];
        if (record->live && range_is_inside((uintptr_t)record->base, record->size, start, size)) {
            memset(address, 0, size);
            return true;
        }
    }
    return false;
}

void nexatrode_region_decommit(void *address, size_t size)
{
    if (!nexatrode_region_try_commit(address, size))
        abort();
}

void nexatrode_region_release(void *address, size_t size)
{
    for (size_t i = 0; i < NEXATRODE_REGION_SLOTS; ++i) {
        struct region_record *record = &s_regions[i];
        if (record->live && record->base == address && record->size == size) {
            void *allocation = record->base;
            memset(record->base, 0, record->size);
            *record = (struct region_record){ 0 };
            ladybird_heap_free(allocation);
            return;
        }
    }
    abort();
}
