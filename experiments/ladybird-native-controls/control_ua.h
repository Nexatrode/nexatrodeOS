// SPDX-License-Identifier: BSD-2-Clause
#pragma once
namespace NativeControls {
inline constexpr char ua_css[]=R"CSS(
input,button{display:inline-block;line-height:normal;}
input{box-sizing:content-box;border-width:1px;border-style:solid;border-color:#8d9ca8;min-height:16px;background-color:#ffffff;color:#23374f;}
button{box-sizing:border-box;padding:1px 4px;border-width:1px;border-style:solid;border-color:#8d9ca8;background-color:#e8eef6;color:#23374f;}
input[disabled],button[disabled]{background-color:#e0e6ed;color:#778491;}
)CSS";
}
