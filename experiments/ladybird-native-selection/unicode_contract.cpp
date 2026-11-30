// SPDX-License-Identifier: BSD-2-Clause
#include "editing_unicode.h"
Optional<Vector<u32>> editing_boundary_contract(Utf16View const& value){return NativeEditing::boundaries(value);}
