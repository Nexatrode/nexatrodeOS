/* SPDX-License-Identifier: BSD-2-Clause */
#include "woff1_decode.h"

#include <zlib.h>

#define WOFF1_HEADER_SIZE 44u
#define WOFF1_TABLE_SIZE 20u
#define WOFF1_MAX_TABLES 128u
#define WOFF1_SIGNATURE 0x774f4646u

typedef struct {
    uint32_t tag;
    uint32_t offset;
    uint32_t compressed_length;
    uint32_t original_length;
    uint32_t checksum;
} table_entry;

static void copy_bytes(uint8_t* destination, uint8_t const* source, size_t length)
{
    for (size_t i = 0; i < length; ++i)
        destination[i] = source[i];
}

static void zero_bytes(uint8_t* destination, size_t length)
{
    for (size_t i = 0; i < length; ++i)
        destination[i] = 0;
}

static uint16_t read_be16(uint8_t const* p)
{
    return (uint16_t)(((uint16_t)p[0] << 8) | p[1]);
}

static uint32_t read_be32(uint8_t const* p)
{
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) | ((uint32_t)p[2] << 8) | p[3];
}

static void write_be16(uint8_t* p, uint16_t value)
{
    p[0] = (uint8_t)(value >> 8);
    p[1] = (uint8_t)value;
}

static void write_be32(uint8_t* p, uint32_t value)
{
    p[0] = (uint8_t)(value >> 24);
    p[1] = (uint8_t)(value >> 16);
    p[2] = (uint8_t)(value >> 8);
    p[3] = (uint8_t)value;
}

static int add_size(size_t left, size_t right, size_t* result)
{
    if (right > SIZE_MAX - left)
        return 0;
    *result = left + right;
    return 1;
}

static int parse(uint8_t const* input, size_t input_size, table_entry* tables,
    uint16_t* table_count, uint32_t* flavor, size_t* output_size)
{
    if (!input || input_size < WOFF1_HEADER_SIZE || read_be32(input) != WOFF1_SIGNATURE)
        return 0;

    size_t declared_length = read_be32(input + 8);
    uint16_t count = read_be16(input + 12);
    uint16_t reserved = read_be16(input + 14);
    size_t declared_output = read_be32(input + 16);
    size_t directory_size;
    if (declared_length != input_size || declared_length < WOFF1_HEADER_SIZE || declared_length > NATIVE_WOFF1_MAX_SIZE || count == 0 || count > WOFF1_MAX_TABLES || reserved != 0)
        return 0;
    if (!add_size(WOFF1_HEADER_SIZE, (size_t)count * WOFF1_TABLE_SIZE, &directory_size) || directory_size > declared_length)
        return 0;
    if (declared_output < 12u + (size_t)count * 16u || declared_output > NATIVE_WOFF1_MAX_SIZE)
        return 0;

    size_t metadata_offset = read_be32(input + 24);
    size_t metadata_length = read_be32(input + 28);
    size_t private_offset = read_be32(input + 36);
    size_t private_length = read_be32(input + 40);
    size_t metadata_end = 0;
    size_t private_end = 0;
    if ((!metadata_length && metadata_offset) || (metadata_length &&
            (!metadata_offset || (metadata_offset & 3u) != 0 || metadata_offset < directory_size || !add_size(metadata_offset, metadata_length, &metadata_end) || metadata_end > declared_length)))
        return 0;
    if ((!private_length && private_offset) || (private_length &&
            (!private_offset || (private_offset & 3u) != 0 || private_offset < directory_size || !add_size(private_offset, private_length, &private_end) || private_end > declared_length)))
        return 0;
    if (metadata_length && private_length && metadata_offset < private_end && private_offset < metadata_end)
        return 0;

    size_t expected_output = 12u + (size_t)count * 16u;
    for (uint16_t i = 0; i < count; ++i) {
        uint8_t const* record = input + WOFF1_HEADER_SIZE + (size_t)i * WOFF1_TABLE_SIZE;
        table_entry* table = &tables[i];
        table->tag = read_be32(record);
        table->offset = read_be32(record + 4);
        table->compressed_length = read_be32(record + 8);
        table->original_length = read_be32(record + 12);
        table->checksum = read_be32(record + 16);

        size_t table_end;
        if (table->offset < directory_size || (table->offset & 3u) != 0 || table->original_length == 0 || table->compressed_length == 0 || table->compressed_length > table->original_length ||
            !add_size(table->offset, table->compressed_length, &table_end) || table_end > declared_length)
            return 0;
        if (i && table->tag <= tables[i - 1].tag)
            return 0;
        if (metadata_length && table->offset < metadata_offset + metadata_length && metadata_offset < table_end)
            return 0;
        if (private_length && table->offset < private_offset + private_length && private_offset < table_end)
            return 0;
        for (uint16_t j = 0; j < i; ++j) {
            size_t prior_end = (size_t)tables[j].offset + tables[j].compressed_length;
            if (table->offset < prior_end && tables[j].offset < table_end)
                return 0;
        }
        size_t padded_length = ((size_t)table->original_length + 3u) & ~(size_t)3u;
        if (!add_size(expected_output, padded_length, &expected_output) || expected_output > NATIVE_WOFF1_MAX_SIZE)
            return 0;
    }
    if (expected_output != declared_output)
        return 0;

    *table_count = count;
    *flavor = read_be32(input + 4);
    *output_size = expected_output;
    return 1;
}

int native_woff1_uncompressed_size(uint8_t const* input, size_t input_size, size_t* output_size)
{
    table_entry tables[WOFF1_MAX_TABLES];
    uint16_t table_count;
    uint32_t flavor;
    if (!output_size || !parse(input, input_size, tables, &table_count, &flavor, output_size))
        return 0;
    return 1;
}

int native_woff1_decode(uint8_t const* input, size_t input_size, uint8_t* output, size_t output_capacity, size_t* output_size)
{
    table_entry tables[WOFF1_MAX_TABLES];
    uint16_t count;
    uint32_t flavor;
    size_t total_size;
    if (!output || !output_size || !parse(input, input_size, tables, &count, &flavor, &total_size) || total_size > output_capacity)
        return 0;

    zero_bytes(output, total_size);
    write_be32(output, flavor);
    write_be16(output + 4, count);
    uint16_t search_range = 16;
    uint16_t entry_selector = 0;
    while ((size_t)search_range * 2u <= (size_t)count * 16u) {
        search_range = (uint16_t)(search_range * 2u);
        ++entry_selector;
    }
    write_be16(output + 6, search_range);
    write_be16(output + 8, entry_selector);
    write_be16(output + 10, (uint16_t)((size_t)count * 16u - search_range));

    size_t output_offset = 12u + (size_t)count * 16u;
    for (uint16_t i = 0; i < count; ++i) {
        table_entry const* table = &tables[i];
        uint8_t* record = output + 12u + (size_t)i * 16u;
        write_be32(record, table->tag);
        write_be32(record + 4, table->checksum);
        write_be32(record + 8, (uint32_t)output_offset);
        write_be32(record + 12, table->original_length);

        if (table->compressed_length == table->original_length) {
            if (table->original_length)
                copy_bytes(output + output_offset, input + table->offset, table->original_length);
        } else {
            uLongf decoded_length = table->original_length;
            int result = uncompress(output + output_offset, &decoded_length,
                input + table->offset, table->compressed_length);
            if (result != Z_OK || decoded_length != table->original_length)
                return 0;
        }
        output_offset += ((size_t)table->original_length + 3u) & ~(size_t)3u;
    }
    if (output_offset != total_size)
        return 0;
    *output_size = total_size;
    return 1;
}
