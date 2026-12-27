"""Rebase inherited browser link manifests onto the active native platform profile."""
from pathlib import Path


def missing_upstream_support_sources(layout_port):
    """Sources required by native sites but absent from its inherited link."""
    port = Path(layout_port)
    root = port / "Libraries/LibWeb"
    return [
        str(root / "CSS/BooleanExpression.cpp"),
        str(root / "CSS/FeatureQuery.cpp"),
        str(root / "CSS/Sizing.cpp"),
        str(root / "HTML/CORSSettingAttribute.cpp"),
        str(root / "HTML/SupportedImageTypes.cpp"),
    ]


def extract_template_specialization(source, signature):
    """Return exactly one C++ function-template specialization by signature."""
    if source.count(signature) != 1:
        raise ValueError(f"expected one specialization for {signature!r}")
    start = source.index(signature)
    opening = source.find("{", start)
    if opening < 0:
        raise ValueError(f"specialization has no body: {signature!r}")
    depth = 0
    for end in range(opening, len(source)):
        if source[end] == "{":
            depth += 1
        elif source[end] == "}":
            depth -= 1
            if depth == 0:
                return source[start:end + 1]
    raise ValueError(f"unterminated specialization: {signature!r}")


def replace_native_event_handler(command, root):
    objects = Path(root) / "build/ladybird-native-layout/objects"
    upstream = str(objects / "LibWeb_Page_EventHandler.cpp.o")
    native = str(objects / "profile_EventHandler.cpp.o")
    if upstream not in command:
        return list(command)
    if command.count(upstream) != 1:
        raise ValueError("inherited link command contains duplicate upstream EventHandler objects")
    if native in command:
        raise ValueError("inherited link command already contains the native EventHandler adapter")
    if not Path(native).is_file():
        raise FileNotFoundError(f"native EventHandler adapter is missing: {native}")
    return [native if item == upstream else item for item in command]


def strip_duplicate_picture_source_intrinsics(inherited_command, extra_objects):
    """Keep the existing LinkIntrinsics definitions instead of linking copies."""
    if not any(Path(item).name == "LinkIntrinsics.o" for item in inherited_command):
        return list(extra_objects)
    duplicates = {
        "tag_HTMLPictureElementIntrinsic.o",
        "tag_HTMLSourceElementIntrinsic.o",
    }
    return [item for item in extra_objects if Path(item).name not in duplicates]
