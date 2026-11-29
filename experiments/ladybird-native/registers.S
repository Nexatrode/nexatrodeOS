/* SPDX-License-Identifier: BSD-2-Clause
 * AAPCS64 nonvolatile register snapshot used by the upstream conservative GC.
 */
.global setjmp
.global longjmp
.type setjmp, %function
.type longjmp, %function
setjmp:
    stp x19,x20,[x0,#0]
    stp x21,x22,[x0,#16]
    stp x23,x24,[x0,#32]
    stp x25,x26,[x0,#48]
    stp x27,x28,[x0,#64]
    stp x29,x30,[x0,#80]
    mov x1,sp
    str x1,[x0,#96]
    stp d8,d9,[x0,#104]
    stp d10,d11,[x0,#120]
    stp d12,d13,[x0,#136]
    stp d14,d15,[x0,#152]
    mov w0,#0
    ret
longjmp:
    ldp x19,x20,[x0,#0]
    ldp x21,x22,[x0,#16]
    ldp x23,x24,[x0,#32]
    ldp x25,x26,[x0,#48]
    ldp x27,x28,[x0,#64]
    ldp x29,x30,[x0,#80]
    ldr x2,[x0,#96]
    mov sp,x2
    ldp d8,d9,[x0,#104]
    ldp d10,d11,[x0,#120]
    ldp d12,d13,[x0,#136]
    ldp d14,d15,[x0,#152]
    cmp w1,#0
    csinc w0,w1,wzr,ne
    ret
.global native_register_snapshot
.type native_register_snapshot, %function
native_register_snapshot:
    stp x19,x20,[sp,#-96]!
    stp x21,x22,[sp,#16]
    stp x23,x24,[sp,#32]
    stp x25,x26,[sp,#48]
    stp x27,x28,[sp,#64]
    stp x29,x30,[sp,#80]
    mov x19,#0x1919
    mov x20,#0x191a
    mov x21,#0x191b
    mov x22,#0x191c
    mov x23,#0x191d
    mov x24,#0x191e
    mov x25,#0x191f
    mov x26,#0x1920
    mov x27,#0x1921
    mov x28,#0x1922
    bl setjmp
    ldp x21,x22,[sp,#16]
    ldp x23,x24,[sp,#32]
    ldp x25,x26,[sp,#48]
    ldp x27,x28,[sp,#64]
    ldp x29,x30,[sp,#80]
    ldp x19,x20,[sp],#96
    ret
