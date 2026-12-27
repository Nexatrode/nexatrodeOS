// SPDX-License-Identifier: BSD-2-Clause
/// Convert one bounded SVG arc into at most four cubic segments.
/// The caller provides space for four segments. Negative return means invalid.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn native_svg_arc(
    from_x:f32,from_y:f32,to_x:f32,to_y:f32,rx:f32,ry:f32,rotation:f32,
    large:u32,sweep:u32,out:*mut nexatrode_svg_arc::Cubic,
)->i32 {
    if out.is_null() || large>1 || sweep>1 { return -1; }
    let mut segments=[nexatrode_svg_arc::Cubic::default();4];
    let Some(count)=nexatrode_svg_arc::convert((from_x,from_y),(to_x,to_y),(rx,ry),rotation,large!=0,sweep!=0,&mut segments) else { return -1; };
    unsafe { core::ptr::copy_nonoverlapping(segments.as_ptr(),out,count); }
    count as i32
}
