"""Fail closed for unsupported pseudo-classes in the browser candidate."""


def adapt(source: str) -> str:
    before = 'default:printf("LIBWEB|DENY|CSS-pseudo-class-unprovided\\n");VERIFY_NOT_REACHED();'
    if source.count(before) != 1:
        raise ValueError("expected exactly one unsupported pseudo-class denial")
    return source.replace(before, 'default:return false;')
