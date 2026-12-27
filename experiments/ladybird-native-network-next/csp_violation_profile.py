"""Replace only upstream CSP's report-uri network transport."""
import re


_REPORT_BLOCK = re.compile(
    r"^[ \t]*// 3\. Let request be a new request, initialized as follows:\n"
    r".*?"
    r"^[ \t]*\(void\)Fetch::Fetching::fetch\(realm, request, Fetch::Infrastructure::FetchAlgorithms::create\(vm, \{\}\)\);",
    re.S | re.M,
)


def native_csp_report_profile(source: str) -> str:
    matches = list(_REPORT_BLOCK.finditer(source))
    assert len(matches) == 1, f"CSP report transport marker occurred {len(matches)} times"
    replacement = '''                        // Keep upstream CSP policy evaluation, endpoint parsing and report serialization. This
                        // profile sends the report through the isolated HTTPS worker without ambient credentials.
                        auto report = obtain_the_deprecated_serialization(realm);
                        (void)::NativeHTTPS::post_csp_report(endpoint.release_value(), report.bytes(), GC::create_function(vm.heap(), [](bool, URL::URL const&, HTTP::HeaderList const&, ReadonlyBytes, unsigned) {}));'''
    transformed = source[:matches[0].start()] + replacement + source[matches[0].end():]
    entry = "void Violation::report_a_violation(JS::Realm& realm)\n{"
    queue = "GC::create_function(realm.heap(), [this, global, target, &realm] {"
    assert transformed.count(entry) == 1, "CSP violation entry marker changed"
    assert transformed.count(queue) == 1, "CSP violation task marker changed"
    transformed = transformed.replace(entry, entry + '\n    printf("CSP|VIOLATION|entered\\n");')
    transformed = transformed.replace(queue, queue + '\n        printf("CSP|VIOLATION|task-ran\\n");')
    return '#include "broker.h"\n#include <stdio.h>\n' + transformed
