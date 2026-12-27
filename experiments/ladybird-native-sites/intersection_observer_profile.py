# SPDX-License-Identifier: BSD-2-Clause
"""Apply explicit resource limits to the upstream IntersectionObserver."""

from pathlib import Path

MAX_OBSERVERS = 256
MAX_TARGETS_PER_OBSERVER = 4096
MAX_THRESHOLDS = 64
MAX_QUEUED_ENTRIES = 4096


def adapt(source: str) -> str:
    anchors = {
        "include": '#include <LibWeb/Bindings/IntersectionObserver.h>',
        "namespace": 'namespace Web::IntersectionObserver {',
        "thresholds": '    // 5. Let thresholds be a list equal to options.threshold.\n    Vector<double> thresholds;',
        "register": '    m_document->register_intersection_observer({}, *this);',
        "finalize": '    if (m_document)\n        m_document->unregister_intersection_observer({}, *this);',
        "target": '    if (!observed_target.is_end())\n        return;',
        "queue": '    m_queued_entries.append(entry);',
    }
    for name, anchor in anchors.items():
        if source.count(anchor) != 1:
            raise ValueError(f"upstream IntersectionObserver {name} anchor changed")

    source = source.replace(anchors["include"], anchors["include"] + '\n#include <LibWeb/WebIDL/QuotaExceededError.h>', 1)
    source = source.replace(anchors["namespace"], anchors["namespace"] + f'\nstatic unsigned native_active_observer_count;\nstatic constexpr unsigned native_max_observers = {MAX_OBSERVERS};', 1)
    source = source.replace(
        anchors["thresholds"],
        '    // 5. Let thresholds be a list equal to options.threshold.\n'
        f'    if (options.threshold.has<Vector<double>>() && options.threshold.get<Vector<double>>().size() > {MAX_THRESHOLDS})\n'
        '        return WebIDL::QuotaExceededError::create(realm, "IntersectionObserver threshold limit exceeded"_utf16);\n'
        '    Vector<double> thresholds;',
        1,
    )
    ctor = 'WebIDL::ExceptionOr<GC::Ref<IntersectionObserver>> IntersectionObserver::construct_impl(JS::Realm& realm, GC::Ptr<WebIDL::CallbackType> callback, Bindings::IntersectionObserverInit const& options)\n{'
    if source.count(ctor) != 1:
        raise ValueError("upstream IntersectionObserver constructor anchor changed")
    source = source.replace(ctor, ctor + '\n    if (native_active_observer_count >= native_max_observers)\n        return WebIDL::QuotaExceededError::create(realm, "IntersectionObserver instance limit exceeded"_utf16);', 1)
    source = source.replace(anchors["register"], anchors["register"] + '\n    ++native_active_observer_count;', 1)
    source = source.replace(anchors["finalize"], anchors["finalize"] + '\n    VERIFY(native_active_observer_count);\n    --native_active_observer_count;', 1)
    source = source.replace(anchors["target"], anchors["target"] + f'\n    if (m_observation_targets.size() >= {MAX_TARGETS_PER_OBSERVER})\n        return;', 1)
    source = source.replace(anchors["queue"], f'    if (m_queued_entries.size() >= {MAX_QUEUED_ENTRIES}) {{\n        printf("INTERSECTION_OBSERVER|LIMIT|queued-entries\\n");\n        return;\n    }}\n' + anchors["queue"], 1)
    # This native one-tab browser evaluates the incoming document before its
    # history commit. During that interval the top-level navigable still points
    # at the previous Document, while the callback's Window already belongs to
    # the incoming one. Keep implicit-root observers with their own realm's
    # Document so their registrations survive the commit boundary.
    old_implicit_root = '    return *as<HTML::Window>(HTML::relevant_global_object(*this)).page().top_level_browsing_context().active_document();'
    if source.count(old_implicit_root) != 1:
        raise ValueError("upstream IntersectionObserver implicit-root anchor changed")
    source = source.replace(old_implicit_root, '    return as<HTML::Window>(HTML::relevant_global_object(*this)).associated_document();', 1)
    # One declaration, one constructor check, one registration increment,
    # one finalizer assertion, and one decrement must all remain paired.
    if source.count("native_active_observer_count") != 5:
        raise ValueError("native observer count guard was not applied consistently")
    return source


def prepare(source_path: Path, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(adapt(source_path.read_text()))
    return output_path
