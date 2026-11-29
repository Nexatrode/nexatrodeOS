/* SPDX-License-Identifier: BSD-2-Clause */
.section .text.native_vm_start,"ax"
.global native_vm_start
.type native_vm_start,%function
native_vm_start:
    bl native_vm_tls_setup
    b _start
