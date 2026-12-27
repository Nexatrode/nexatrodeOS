#include "../experiments/ladybird-native-network-next/native_cancel_handle.h"

#include <cassert>

int main()
{
    unsigned canceled = 0;
    NativeFetch::CancelHandle handle([&] { ++canceled; });

    assert(handle.pending());
    NativeFetch::CancelHandle copy = handle;
    copy.cancel();
    assert(canceled == 0);
    assert(!copy.pending());
    handle.cancel();
    handle.cancel();
    assert(canceled == 1);
    assert(!handle.pending());

    handle.set([&] { ++canceled; });
    handle.clear();
    handle.cancel();
    assert(canceled == 1);
    assert(!handle.pending());
}
