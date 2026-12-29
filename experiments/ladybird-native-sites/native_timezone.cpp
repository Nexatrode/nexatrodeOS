/* SPDX-License-Identifier: BSD-2-Clause */

#include <AK/QuickSort.h>
#include <LibUnicode/TimeZone.h>

namespace Unicode {

struct Transition {
    i64 start;
    i32 offset;
    TimeZoneOffset::InDST daylight;
};

#include "native_timezone_data.h"

static bool is_utc(StringView zone)
{
    return zone.equals_ignoring_ascii_case("UTC"sv) || zone.equals_ignoring_ascii_case("Etc/UTC"sv)
        || zone.equals_ignoring_ascii_case("GMT"sv) || zone.equals_ignoring_ascii_case("Etc/GMT"sv);
}

static TimeZoneOffset offset_at(i64 seconds)
{
    size_t first = 0;
    size_t end = sizeof(transitions) / sizeof(transitions[0]);
    while (first + 1 < end) {
        auto middle = first + (end - first) / 2;
        if (transitions[middle].start <= seconds)
            first = middle;
        else
            end = middle;
    }
    auto const& transition = transitions[first];
    return { AK::Duration::from_seconds(transition.offset), transition.daylight };
}

String current_time_zone()
{
    return MUST(String::from_utf8(configured_zone));
}

Vector<String> const& available_time_zones()
{
    static auto names = [] {
        Vector<String> zones { "Etc/GMT"_string, "Etc/UTC"_string, "GMT"_string, "UTC"_string };
        if (!is_utc(configured_zone))
            zones.append(current_time_zone());
        quick_sort(zones);
        return zones;
    }();
    return names;
}

Optional<String> resolve_primary_time_zone(StringView zone)
{
    if (is_utc(zone))
        return "UTC"_string;
    if (zone.equals_ignoring_ascii_case(configured_zone))
        return current_time_zone();
    return {};
}

Optional<TimeZoneOffset> time_zone_offset(StringView zone, UnixDateTime time)
{
    if (is_utc(zone))
        return TimeZoneOffset {};
    if (zone.equals_ignoring_ascii_case(configured_zone))
        return offset_at(time.truncated_seconds_since_epoch());
    return {};
}

Vector<TimeZoneOffset> disambiguated_time_zone_offsets(StringView zone, UnixDateTime time)
{
    if (is_utc(zone))
        return { TimeZoneOffset {} };
    if (!zone.equals_ignoring_ascii_case(configured_zone))
        return {};

    // A local time can map to two UTC instants on a backward transition, or
    // none on a forward transition. Check the offset at the corresponding
    // UTC instant and return larger offsets first (earlier UTC instant).
    Vector<TimeZoneOffset> candidates;
    auto local_seconds = time.truncated_seconds_since_epoch();
    for (auto possible_offset : utc_offsets) {
        auto offset = offset_at(local_seconds - possible_offset);
        if (offset.offset.to_seconds() == possible_offset)
            candidates.append(offset);
    }
    return candidates;
}

Optional<TimeZoneTransition> get_time_zone_transition(StringView zone, UnixDateTime time, TimeZoneTransition::Options options)
{
    if (is_utc(zone) || !zone.equals_ignoring_ascii_case(configured_zone))
        return {};
    Optional<TimeZoneTransition> result;
    auto instant = time.milliseconds_since_epoch();
    for (size_t i = 1; i < sizeof(transitions) / sizeof(transitions[0]); ++i) {
        auto start = transitions[i].start * 1000;
        if (start == instant && options.include_given_time == TimeZoneTransition::Options::IncludeGivenTime::No)
            continue;
        if (options.direction == TimeZoneTransition::Options::Direction::Next) {
            if (start >= instant)
                return TimeZoneTransition { AK::Duration::from_milliseconds(start) };
        } else {
            if (start > instant)
                break;
            result = TimeZoneTransition { AK::Duration::from_milliseconds(start) };
        }
    }
    return result;
}

}
