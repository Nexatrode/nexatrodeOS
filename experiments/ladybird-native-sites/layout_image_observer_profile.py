"""Keep the owner alive while a CSS image observer repaints its layout."""


SIGNATURE = "void NodeWithStyle::ImageObserver::image_style_value_did_update(CSS::ImageStyleValue&)"


def adapt_image_observer_method(method: str) -> str:
    """Promote the weak layout owner to a strong GC root for callback duration."""
    marker = "    VERIFY(m_owner);"
    assert method.count(marker) == 1, "upstream image observer guard changed"
    assert method.count("m_owner->") >= 2, "expected owner accesses in observer callback"
    method = method.replace(marker, "    if (!m_owner)\n        return;\n    GC::Ref<NodeWithStyle> owner { *m_owner };", 1)
    return method.replace("m_owner->", "owner->")
