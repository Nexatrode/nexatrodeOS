#![no_std]
// SPDX-License-Identifier: BSD-2-Clause
use core::slice;

#[repr(C)]
pub struct Metrics {
    pub units: u32,
    pub glyphs: u32,
    pub ascent: i32,
    pub descent: i32,
    pub x_height: i32,
    pub zero_advance: u32,
    pub weight: u32,
    pub width: u32,
    pub italic: u32,
}

#[no_mangle]
pub unsafe extern "C" fn native_font_metrics(data: *const u8, len: usize, out: *mut Metrics) -> bool {
    if data.is_null() || out.is_null() || len > 4 * 1024 * 1024 { return false; }
    let Ok(face) = ttf_parser::Face::parse(slice::from_raw_parts(data, len), 0) else { return false; };
    let Some(zero) = face.glyph_index('0') else { return false; };
    let Some(advance) = face.glyph_hor_advance(zero) else { return false; };
    let Some(x_height) = face.x_height().or_else(|| face.glyph_index('x').and_then(|g| face.glyph_bounding_box(g).map(|b| b.y_max))) else { return false; };
    out.write(Metrics { units: face.units_per_em() as u32, glyphs: face.number_of_glyphs() as u32,
        ascent: face.ascender() as i32, descent: face.descender() as i32,
        x_height: x_height as i32, zero_advance: advance as u32,
        weight: face.weight().to_number() as u32, width: face.width().to_number() as u32,
        italic: face.is_italic() as u32 });
    true
}

#[no_mangle]
pub unsafe extern "C" fn native_font_family(data: *const u8, len: usize, out: *mut u8, cap: usize) -> usize {
    if data.is_null() || out.is_null() || cap > 1024 || len > 4 * 1024 * 1024 { return 0; }
    let Ok(face) = ttf_parser::Face::parse(slice::from_raw_parts(data, len), 0) else { return 0; };
    for id in [16, 1] {
        for name in face.names() {
            if name.name_id != id || !name.is_unicode() || name.name.len() % 2 != 0 { continue; }
            let units = name.name.chunks_exact(2).map(|p| u16::from_be_bytes([p[0],p[1]]));
            let mut used = 0;
            for ch in char::decode_utf16(units) {
                let Ok(ch) = ch else { return 0; };
                let mut tmp = [0u8;4];
                let bytes = ch.encode_utf8(&mut tmp).as_bytes();
                if used + bytes.len() > cap { return 0; }
                core::ptr::copy_nonoverlapping(bytes.as_ptr(),out.add(used),bytes.len());
                used += bytes.len();
            }
            return used;
        }
    }
    0
}

#[no_mangle]
pub unsafe extern "C" fn native_font_glyph(data: *const u8, len: usize, scalar: u32, advance: *mut u32) -> u32 {
    if data.is_null() || advance.is_null() || len > 4 * 1024 * 1024 { return 0; }
    let Ok(face) = ttf_parser::Face::parse(slice::from_raw_parts(data, len), 0) else { return 0; };
    let Some(ch) = char::from_u32(scalar) else { return 0; };
    let Some(glyph) = face.glyph_index(ch) else { return 0; };
    advance.write(face.glyph_hor_advance(glyph).unwrap_or(0) as u32);
    glyph.0 as u32
}

#[cfg(test)]
mod tests {
    use super::*;
    static FONT: &[u8] = include_bytes!(env!("NATIVE_TEST_FONT"));
    #[test]
    fn real_roboto_metrics_glyphs_and_family() {
        let mut m=Metrics{units:0,glyphs:0,ascent:0,descent:0,x_height:0,zero_advance:0,weight:0,width:0,italic:0};
        unsafe {
            assert!(native_font_metrics(FONT.as_ptr(),FONT.len(),&mut m));
            assert_eq!((m.units,m.glyphs,m.ascent,m.descent,m.x_height,m.weight,m.width,m.italic),(2048,3387,2146,-555,1082,400,5,0));
            let mut advance=0;assert_ne!(native_font_glyph(FONT.as_ptr(),FONT.len(),'0' as u32,&mut advance),0);assert_eq!(advance,m.zero_advance);assert!(advance>0);
            assert_ne!(native_font_glyph(FONT.as_ptr(),FONT.len(),'é' as u32,&mut advance),0);
            let mut name=[0u8;128];let n=native_font_family(FONT.as_ptr(),FONT.len(),name.as_mut_ptr(),name.len());assert_eq!(&name[..n],b"Roboto");
        }
    }
    #[test]
    fn malformed_and_bounded_inputs_fail() {
        unsafe {
            assert!(!native_font_metrics(core::ptr::null(),0,core::ptr::null_mut()));
            assert!(!native_font_metrics(FONT.as_ptr(),FONT.len(),core::ptr::null_mut()));
            let mut advance=999;assert_eq!(native_font_glyph(FONT.as_ptr(),FONT.len(),0x110000,&mut advance),0);
            let mut name=[0u8;2];assert_eq!(native_font_family(FONT.as_ptr(),FONT.len(),name.as_mut_ptr(),name.len()),0);
            assert_eq!(native_font_family(FONT.as_ptr(),12,name.as_mut_ptr(),name.len()),0);
            assert_eq!(native_font_family(FONT.as_ptr(),FONT.len(),name.as_mut_ptr(),1025),0);
        }
    }

    #[test]
    fn embedded_roboto_italic_faces_report_real_slant_and_weight() {
        static ITALIC: &[u8] = include_bytes!(env!("NATIVE_TEST_ITALIC"));
        static BOLD_ITALIC: &[u8] = include_bytes!(env!("NATIVE_TEST_BOLD_ITALIC"));
        for (font, expected_weight) in [(ITALIC, 400), (BOLD_ITALIC, 700)] {
            let mut metrics=Metrics{units:0,glyphs:0,ascent:0,descent:0,x_height:0,zero_advance:0,weight:0,width:0,italic:0};
            unsafe {
                assert!(native_font_metrics(font.as_ptr(),font.len(),&mut metrics));
                assert_eq!(metrics.units,2048);
                assert_eq!(metrics.weight,expected_weight);
                assert_eq!(metrics.italic,1);
                assert!(metrics.glyphs>1000 && metrics.zero_advance>0);
                let mut advance=0;
                assert_ne!(native_font_glyph(font.as_ptr(),font.len(),'W' as u32,&mut advance),0);
                assert!(advance>0);
            }
        }
    }
}
