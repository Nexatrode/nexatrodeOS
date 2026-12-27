#!/usr/bin/env python3
import tempfile
from pathlib import Path

try:
    import native_link_profile
except ModuleNotFoundError:
    native_link_profile = None


def test_replaces_removed_sdl_object_with_native_input_adapter():
    replace_native_event_handler = getattr(native_link_profile, "replace_native_event_handler", None)
    assert callable(replace_native_event_handler), "native event-handler link adapter is missing"
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        objects = root / "build/ladybird-native-layout/objects"
        old = objects / "LibWeb_Page_EventHandler.cpp.o"
        native = objects / "profile_EventHandler.cpp.o"
        native.parent.mkdir(parents=True)
        native.write_bytes(b"native input adapter object")

        command = ["ld.lld", str(old), "unrelated.o"]
        updated = replace_native_event_handler(command, root)

        assert updated == ["ld.lld", str(native), "unrelated.o"]


def test_omits_tag_intrinsics_already_provided_by_native_sites():
    strip = getattr(native_link_profile, "strip_duplicate_picture_source_intrinsics", None)
    assert callable(strip), "duplicate picture/source intrinsic filter is missing"

    inherited = ["build/ladybird-native-sites/LinkIntrinsics.o"]
    extras = [
        "build/ladybird-native-network-next/tag_HTMLPictureElementIntrinsic.o",
        "build/ladybird-native-network-next/tag_HTMLSourceElementIntrinsic.o",
        "build/ladybird-native-network-next/tag_NavigatorIntrinsic.o",
    ]

    assert strip(inherited, extras) == [extras[2]]


def test_restores_upstream_support_objects_missing_from_inherited_link_profile():
    sources = getattr(native_link_profile, "missing_upstream_support_sources", None)
    assert callable(sources), "native-profile support source list is missing"
    assert sources("/tree/build/ladybird-native-layout/port") == [
        "/tree/build/ladybird-native-layout/port/Libraries/LibWeb/CSS/BooleanExpression.cpp",
        "/tree/build/ladybird-native-layout/port/Libraries/LibWeb/CSS/FeatureQuery.cpp",
        "/tree/build/ladybird-native-layout/port/Libraries/LibWeb/CSS/Sizing.cpp",
        "/tree/build/ladybird-native-layout/port/Libraries/LibWeb/HTML/CORSSettingAttribute.cpp",
        "/tree/build/ladybird-native-layout/port/Libraries/LibWeb/HTML/SupportedImageTypes.cpp",
    ]


def test_extracts_only_the_requested_intrinsic_specialization():
    extract = getattr(native_link_profile, "extract_template_specialization", None)
    assert callable(extract), "specialization extractor is missing"
    source = "prefix\ntemplate<>\nvoid create<A>() { if (true) { work(); } }\ntemplate<>\nvoid create<B>() {}\nsuffix"
    assert extract(source, "template<>\nvoid create<A>()") == "template<>\nvoid create<A>() { if (true) { work(); } }"


if __name__ == "__main__":
    test_replaces_removed_sdl_object_with_native_input_adapter()
    test_omits_tag_intrinsics_already_provided_by_native_sites()
    test_restores_upstream_support_objects_missing_from_inherited_link_profile()
    test_extracts_only_the_requested_intrinsic_specialization()
    print("PASS candidate link selects native input and unique WebIDL intrinsics")
