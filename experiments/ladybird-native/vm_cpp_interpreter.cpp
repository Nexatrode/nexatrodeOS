/* SPDX-License-Identifier: BSD-2-Clause */
#include <AK/Assertions.h>
#include <LibJS/Bytecode/AsmInterpreter/AsmInterpreter.h>
namespace JS::Bytecode {
bool AsmInterpreter::is_available(){return false;}
void AsmInterpreter::run(VM&,size_t){VERIFY_NOT_REACHED();}
}
