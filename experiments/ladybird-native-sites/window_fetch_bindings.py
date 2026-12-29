import importlib.util
import json
import os
import sys
from pathlib import Path


FETCH_DECLARATION = "[NewObject] Promise<Response> fetch(RequestInfo input, optional RequestInit init = {});"
COMPUTED_STYLE_DECLARATION = "[NewObject] CSSStyleProperties getComputedStyle(Element elt, optional CSSOMString? pseudoElt);"
TRUSTED_TYPES_DECLARATION = "readonly attribute TrustedTypePolicyFactory trustedTypes;"
NAVIGATOR_DECLARATIONS = (
    "readonly attribute Navigator navigator;",
    "[Replaceable, ImplementedAs=navigator] readonly attribute Navigator clientInformation;",
)
NAVIGATOR_PROFILE = "\n".join((
    "readonly attribute DOMString appCodeName;",
    "readonly attribute DOMString appName;",
    "readonly attribute DOMString appVersion;",
    "readonly attribute DOMString platform;",
    "readonly attribute DOMString product;",
    "readonly attribute DOMString productSub;",
    "readonly attribute DOMString userAgent;",
    "readonly attribute DOMString vendor;",
    "readonly attribute DOMString vendorSub;",
    "readonly attribute DOMString language;",
    "readonly attribute FrozenArray<DOMString> languages;",
    "readonly attribute boolean onLine;",
))


def extend_window_profile(interfaces, trusted_types=False):
    updated = dict(interfaces)
    if "HTML/Window" not in updated:
        raise ValueError("native Window binding profile is required")
    window = updated["HTML/Window"]
    if FETCH_DECLARATION not in window:
        updated["HTML/Window"] = window.rstrip() + "\n" + FETCH_DECLARATION
    if COMPUTED_STYLE_DECLARATION not in updated["HTML/Window"]:
        updated["HTML/Window"] = updated["HTML/Window"].rstrip() + "\n" + COMPUTED_STYLE_DECLARATION
    if trusted_types and TRUSTED_TYPES_DECLARATION not in updated["HTML/Window"]:
        updated["HTML/Window"] = updated["HTML/Window"].rstrip() + "\n" + TRUSTED_TYPES_DECLARATION
    for declaration in NAVIGATOR_DECLARATIONS:
        if declaration not in updated["HTML/Window"]:
            updated["HTML/Window"] += "\n" + declaration
    updated["HTML/Navigator"] = NAVIGATOR_PROFILE
    return updated


def prepare_window_fetch_bindings(root: Path, stage: Path) -> None:
    layout = root / "experiments/ladybird-native-layout"
    sys.path.insert(0, str(layout))
    generator_path = layout / "generate.py"
    spec = importlib.util.spec_from_file_location("ladybird_native_sites_window_bindings", generator_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load pinned Ladybird binding generator")
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)
    profile_path = stage / "binding-profile.json"
    profile = json.loads(profile_path.read_text())
    if "HTML/Window" not in profile["interfaces"]:
        window_profile = json.loads((root / "build/ladybird-native-window/binding-profile.json").read_text())
        profile["interfaces"]["HTML/Window"] = window_profile["interfaces"]["HTML/Window"]
    profile["interfaces"] = extend_window_profile(
        profile["interfaces"],
        trusted_types=os.getenv("LADYBIRD_NATIVE_INNER_HTML_CANDIDATE","1")!="0",
    )
    profile_path.write_text(json.dumps(profile, indent=2) + "\n")
    generator.PROFILES = profile["interfaces"]
    generator.STAGE = stage
    generator.HERE = Path(__file__).resolve().parent
    generator.main()


    from extend import function as extract_function
    source_path = stage / "source/Libraries/LibWeb/HTML/WindowOrWorkerGlobalScope.cpp"
    function = extract_function(source_path.read_text(), "GC::Ref<WebIDL::Promise> WindowOrWorkerGlobalScopeMixin::fetch(")
    fetch_method = stage / "profile/FetchWindow.cpp"
    fetch_method.parent.mkdir(parents=True, exist_ok=True)
    fetch_method.write_text(
        '#include <LibWeb/Fetch/FetchMethod.h>\n'
        '#include <LibWeb/HTML/WindowOrWorkerGlobalScope.h>\n'
        'namespace Web::HTML {\n' + function + '\n}\n'
    )

    response_source = stage / "source/Libraries/LibWeb/Fetch/Infrastructure/HTTP/Responses.cpp"
    response_method = extract_function(response_source.read_text(), "bool Response::is_network_error() const")
    native_response = stage / "profile/FetchResponseMethods.cpp"
    native_response.write_text(
        '#include <LibWeb/Fetch/Infrastructure/HTTP/Responses.h>\n'
        'namespace Web::Fetch::Infrastructure {\n' + response_method + '\n}\n'
    )
