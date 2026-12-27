/* Minimal libc++ exception ABI glue for this -fno-exceptions guest. */
.section .text.native_exception_abi,"ax"
.align 2
.global _ZNSt9exceptionD2Ev
.type _ZNSt9exceptionD2Ev, %function
_ZNSt9exceptionD2Ev:
    ret
.global _ZNSt9exceptionD1Ev
.set _ZNSt9exceptionD1Ev, _ZNSt9exceptionD2Ev
.global _ZNSt9exceptionD0Ev
.set _ZNSt9exceptionD0Ev, _ZNSt9exceptionD2Ev

.global _ZSt19uncaught_exceptionsv
.type _ZSt19uncaught_exceptionsv, %function
_ZSt19uncaught_exceptionsv:
    mov w0, #0
    ret
