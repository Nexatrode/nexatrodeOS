from frontend_profile import expose_window_history


def test_window_history_uses_the_document_owned_object():
    source = '''#include <LibWeb/DOM/Document.h>\nGC::Ref<History> Window::history() const\n{\n    printf("WINDOW|DENY|unprovided-window-service\\n");VERIFY_NOT_REACHED();\n}\n'''
    updated = expose_window_history(source)
    assert 'return associated_document().history();' in updated
    assert 'WINDOW|DENY|unprovided-window-service' not in updated
    assert updated.count('#include <LibWeb/HTML/History.h>') == 1


if __name__ == '__main__':
    test_window_history_uses_the_document_owned_object()
    print('PASS Window.history uses the genuine Document History object')
