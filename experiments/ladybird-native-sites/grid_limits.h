#pragma once
#include <stddef.h>
#include <stdint.h>

namespace NativeGrid {
inline constexpr unsigned max_depth = 8;
inline constexpr size_t max_tracks_per_axis = 256;
inline constexpr size_t max_occupied_cells_per_item = 4096;
inline constexpr size_t max_grid_cells = max_tracks_per_axis * max_tracks_per_axis;
inline constexpr int max_line_number = 256;
inline constexpr int max_span = 64;

inline bool admit(unsigned depth)
{
    return depth > 0 && depth <= max_depth;
}

inline bool admit_track_count(size_t count)
{
    return count <= max_tracks_per_axis;
}

inline bool admit_placement(size_t columns, size_t rows)
{
    return columns > 0 && rows > 0 && columns <= max_occupied_cells_per_item / rows;
}

// The upstream occupation grid stores one hash entry per occupied cell. Bound
// the complete implicit grid (including negative-index tracks), not only each
// individual item, before allowing the upstream algorithm to grow it.
inline bool admit_grid_extent(int current_min_column, int current_max_column, int current_min_row, int current_max_row, int column_start, int row_start, size_t columns, size_t rows)
{
    if (!admit_placement(columns, rows) || columns > max_tracks_per_axis || rows > max_tracks_per_axis)
        return false;

    auto column_end = static_cast<int64_t>(column_start) + static_cast<int64_t>(columns) - 1;
    auto row_end = static_cast<int64_t>(row_start) + static_cast<int64_t>(rows) - 1;
    auto min_column = current_min_column < column_start ? static_cast<int64_t>(current_min_column) : static_cast<int64_t>(column_start);
    auto min_row = current_min_row < row_start ? static_cast<int64_t>(current_min_row) : static_cast<int64_t>(row_start);
    auto max_column = current_max_column > column_end ? static_cast<int64_t>(current_max_column) : column_end;
    auto max_row = current_max_row > row_end ? static_cast<int64_t>(current_max_row) : row_end;
    auto column_extent = max_column - min_column + 1;
    auto row_extent = max_row - min_row + 1;

    if (column_start < -max_line_number || row_start < -max_line_number)
        return false;
    if (column_end >= max_line_number || row_end >= max_line_number)
        return false;
    if (column_extent <= 0 || row_extent <= 0 ||
        column_extent > static_cast<int64_t>(max_tracks_per_axis) ||
        row_extent > static_cast<int64_t>(max_tracks_per_axis))
        return false;
    return static_cast<size_t>(column_extent) <= max_grid_cells / static_cast<size_t>(row_extent);
}

inline bool is_identifier_character(char ch)
{
    return (ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9') || ch == '-' || ch == '_';
}

inline char ascii_lower(char ch)
{
    return ch >= 'A' && ch <= 'Z' ? static_cast<char>(ch + ('a' - 'A')) : ch;
}

// Reject dangerous fixed repeat() counts before CSS parsing or style
// computation can allocate track structures. Ignore comments and strings so
// content text such as `content: "repeat(999999, x)"` remains harmless.
inline bool contains_oversized_repeat(char const* input, size_t length)
{
    if (!input)
        return false;
    char quote = 0;
    for (size_t i = 0; i < length;) {
        if (quote) {
            if (input[i] == '\\' && i + 1 < length) {
                i += 2;
                continue;
            }
            if (input[i] == quote)
                quote = 0;
            ++i;
            continue;
        }
        if (input[i] == '/' && i + 1 < length && input[i + 1] == '*') {
            i += 2;
            while (i + 1 < length && !(input[i] == '*' && input[i + 1] == '/'))
                ++i;
            i = i + 1 < length ? i + 2 : length;
            continue;
        }
        if (input[i] == '\'' || input[i] == '"') {
            quote = input[i++];
            continue;
        }
        if (i + 6 < length && (i == 0 || !is_identifier_character(input[i - 1]))) {
            constexpr char function_name[] = "repeat(";
            bool matches = true;
            for (size_t j = 0; j < sizeof(function_name) - 1; ++j) {
                if (ascii_lower(input[i + j]) != function_name[j]) {
                    matches = false;
                    break;
                }
            }
            if (matches) {
                size_t cursor = i + sizeof(function_name) - 1;
                while (cursor < length && (input[cursor] == ' ' || input[cursor] == '\t' || input[cursor] == '\r' || input[cursor] == '\n' || input[cursor] == '\f'))
                    ++cursor;
                size_t count = 0;
                bool has_digits = false;
                while (cursor < length && input[cursor] >= '0' && input[cursor] <= '9') {
                    has_digits = true;
                    auto digit = static_cast<size_t>(input[cursor] - '0');
                    if (count > max_tracks_per_axis / 10 || count * 10 + digit > max_tracks_per_axis)
                        return true;
                    count = count * 10 + digit;
                    ++cursor;
                }
                if (has_digits && count > max_tracks_per_axis)
                    return true;
            }
        }
        ++i;
    }
    return false;
}
}
