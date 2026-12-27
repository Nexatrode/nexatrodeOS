// SPDX-License-Identifier: BSD-2-Clause
// Experimental fixed-budget software raster boundary. Not connected to page SVG.
#[repr(C)]
pub struct SvgRasterCommand {
    kind: u32,
    x: f32, y: f32, c1x: f32, c1y: f32, c2x: f32, c2y: f32,
}

/// Caller provides disjoint readable commands and writable RGBA storage.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn native_svg_raster(
    commands: *const SvgRasterCommand, count: usize,
    output: *mut u8, output_len: usize, width: u32, height: u32, color: u32, winding: u32,
) -> bool {
    if commands.is_null() || output.is_null() || count == 0 || count > 256 || width == 0 || height == 0 || width > 128 || height > 128 {
        return false;
    }
    let expected = (width as usize) * (height as usize) * 4;
    if output_len != expected || winding > 1 { return false; }
    let commands = unsafe { core::slice::from_raw_parts(commands, count) };
    let mut builder = tiny_skia::PathBuilder::new();
    for command in commands {
        if ![command.x,command.y,command.c1x,command.c1y,command.c2x,command.c2y].iter().all(|v| v.is_finite() && v.abs() <= 4096.0) { return false; }
        match command.kind {
            1 => builder.move_to(command.x,command.y),
            2 => builder.line_to(command.x,command.y),
            3 => builder.quad_to(command.c1x,command.c1y,command.x,command.y),
            4 => builder.cubic_to(command.c1x,command.c1y,command.c2x,command.c2y,command.x,command.y),
            5 => builder.close(),
            _ => return false,
        }
    }
    let Some(path) = builder.finish() else { return false; };
    let output=unsafe { core::slice::from_raw_parts_mut(output,output_len) };
    let Some(mut image)=tiny_skia::PixmapMut::from_bytes(output,width,height) else { return false; };
    let mut paint=tiny_skia::Paint::default();
    paint.set_color_rgba8((color>>16) as u8,(color>>8) as u8,color as u8,(color>>24) as u8);
    paint.anti_alias=true;
    let rule=if winding==0 { tiny_skia::FillRule::Winding } else { tiny_skia::FillRule::EvenOdd };
    image.fill_path(&path,&paint,rule,tiny_skia::Transform::identity(),None);
    true
}

/// Strokes one bounded SVG path into caller-owned RGBA storage.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn native_svg_raster_stroke(
    commands: *const SvgRasterCommand, count: usize,
    output: *mut u8, output_len: usize, width: u32, height: u32, color: u32, stroke_width: f32,
) -> bool {
    if commands.is_null() || output.is_null() || count == 0 || count > 256 || width == 0 || height == 0 || width > 128 || height > 128 {
        return false;
    }
    let expected = (width as usize) * (height as usize) * 4;
    if output_len != expected || !stroke_width.is_finite() || stroke_width <= 0.0 || stroke_width > 64.0 { return false; }
    let commands = unsafe { core::slice::from_raw_parts(commands, count) };
    let mut builder = tiny_skia::PathBuilder::new();
    for command in commands {
        if ![command.x,command.y,command.c1x,command.c1y,command.c2x,command.c2y].iter().all(|v| v.is_finite() && v.abs() <= 4096.0) { return false; }
        match command.kind {
            1 => builder.move_to(command.x,command.y),
            2 => builder.line_to(command.x,command.y),
            3 => builder.quad_to(command.c1x,command.c1y,command.x,command.y),
            4 => builder.cubic_to(command.c1x,command.c1y,command.c2x,command.c2y,command.x,command.y),
            5 => builder.close(),
            _ => return false,
        }
    }
    let Some(path) = builder.finish() else { return false; };
    let output=unsafe { core::slice::from_raw_parts_mut(output,output_len) };
    let Some(mut image)=tiny_skia::PixmapMut::from_bytes(output,width,height) else { return false; };
    let mut paint=tiny_skia::Paint::default();
    paint.set_color_rgba8((color>>16) as u8,(color>>8) as u8,color as u8,(color>>24) as u8);
    paint.anti_alias=true;
    let stroke=tiny_skia::Stroke { width: stroke_width, ..tiny_skia::Stroke::default() };
    image.stroke_path(&path,&paint,&stroke,tiny_skia::Transform::identity(),None);
    true
}
