#pragma once

namespace Web::DOM {
class Element;
}

namespace NativeInput {
bool set_pointer_capture(Web::DOM::Element&, long pointer_id);
void release_pointer_capture(Web::DOM::Element&, long pointer_id);
bool has_pointer_capture(Web::DOM::Element const&, long pointer_id);
}
