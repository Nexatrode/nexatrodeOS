#![no_std]
extern crate alloc;
use core::{char::decode_utf16, slice};

#[repr(C)]
#[derive(Clone, Copy, Debug, Default)]
pub struct Glyph {
    pub id: u32,
    pub cluster: u32,
    pub x_advance: i32,
    pub y_advance: i32,
    pub x_offset: i32,
    pub y_offset: i32,
}

// UAX #29 grapheme and UAX #14 line boundaries, returned in UTF-16 units.
// Kind 0 is grapheme, kind 1 line. Other segmenter services are not exposed.
#[no_mangle]
pub unsafe extern "C" fn native_segment_utf16(
    text: *const u16, len: usize, kind: u8, out: *mut u32, capacity: usize,
) -> i32 {
    use alloc::{string::String, vec::Vec};
    use unicode_segmentation::UnicodeSegmentation;
    if text.is_null() || out.is_null() || len > 4096 || capacity > 4097 || kind > 1 { return -1; }
    let Ok(s)=String::from_utf16(slice::from_raw_parts(text,len)) else { return -2; };
    let mut units=alloc::vec![0u32;s.len()+1];
    let mut unit=0;
    for (byte,ch) in s.char_indices() { units[byte]=unit;unit+=ch.len_utf16() as u32; }
    units[s.len()]=unit;
    let mut boundaries: Vec<usize>=alloc::vec![0];
    if kind==0 { boundaries.extend(s.grapheme_indices(true).map(|(offset,_)|offset));boundaries.push(s.len()); }
    else { boundaries.extend(unicode_linebreak::linebreaks(&s).map(|(offset,_)|offset)); }
    boundaries.dedup();
    if boundaries.len()>capacity { return -3; }
    for (i,byte) in boundaries.iter().enumerate() { out.add(i).write(units[*byte]); }
    boundaries.len() as i32
}

// The caller owns both buffers. Clusters are UTF-16 offsets, not UTF-8 bytes.
// This bounded, memory-only service does not read files or discover host fonts.
#[no_mangle]
pub unsafe extern "C" fn native_shape_utf16(
    font: *const u8, font_len: usize,
    text: *const u16, text_len: usize,
    rtl: bool, out: *mut Glyph, capacity: usize,
) -> i32 {
    if font.is_null() || text.is_null() || out.is_null() || font_len == 0
        || font_len > 16 * 1024 * 1024 || text_len > 4096 || capacity > 16384 {
        return -1;
    }
    let Some(face) = rustybuzz::Face::from_slice(slice::from_raw_parts(font, font_len), 0) else { return -2; };
    let mut buffer = rustybuzz::UnicodeBuffer::new();
    let mut cluster = 0;
    for item in decode_utf16(slice::from_raw_parts(text, text_len).iter().copied()) {
        let Ok(ch) = item else { return -3; };
        buffer.add(ch, cluster);
        cluster += ch.len_utf16() as u32;
    }
    buffer.set_direction(if rtl { rustybuzz::Direction::RightToLeft } else { rustybuzz::Direction::LeftToRight });
    buffer.guess_segment_properties();
    let shaped = rustybuzz::shape(&face, &[], buffer);
    let info = shaped.glyph_infos();
    if info.len() > capacity { return -4; }
    for (i, (g, p)) in info.iter().zip(shaped.glyph_positions()).enumerate() {
        out.add(i).write(Glyph { id: g.glyph_id, cluster: g.cluster,
            x_advance: p.x_advance, y_advance: p.y_advance,
            x_offset: p.x_offset, y_offset: p.y_offset });
    }
    info.len() as i32
}

#[cfg(test)]
mod tests {
    extern crate std;
    use super::*;
    use std::{env, fs, vec::Vec};
    fn font() -> Vec<u8> { fs::read(env::var("NATIVE_TEST_FONT").unwrap()).unwrap() }
    fn shape(font: &[u8], text: &[u16]) -> Vec<Glyph> {
        let mut result = std::vec![Glyph::default(); 256];
        let n = unsafe { native_shape_utf16(font.as_ptr(), font.len(), text.as_ptr(), text.len(), false, result.as_mut_ptr(), result.len()) };
        assert!(n >= 0);result.truncate(n as usize);result
    }
    #[test]
    fn real_opentype_ligatures_and_utf16_clusters() {
        let f = font();let text: Vec<u16> = "ffi".encode_utf16().collect();
        let g = shape(&f, &text);assert!(g.len() < 3);assert!(g.iter().all(|g|g.id != 0 && g.x_advance > 0));
        let g = shape(&f, &"éA".encode_utf16().collect::<Vec<_>>());
        assert_eq!(g.iter().map(|g|g.cluster).collect::<Vec<_>>(), [0, 1]);
        let g = shape(&f, &"e\u{301}".encode_utf16().collect::<Vec<_>>());assert_eq!(g.len(), 1);assert_eq!(g[0].cluster, 0);
    }
    #[test]
    fn invalid_inputs_and_output_bounds() {
        let f=font();let mut out=[Glyph::default(); 1];let text=[65u16,66];
        assert_eq!(unsafe { native_shape_utf16(f.as_ptr(),f.len(),text.as_ptr(),2,false,out.as_mut_ptr(),0) },-4);
        assert_eq!(unsafe { native_shape_utf16(f.as_ptr(),f.len(),[0xd800u16].as_ptr(),1,false,out.as_mut_ptr(),1) },-3);
        assert_eq!(unsafe { native_shape_utf16(f.as_ptr(),1,text.as_ptr(),2,false,out.as_mut_ptr(),1) },-2);
        assert_eq!(unsafe { native_shape_utf16(core::ptr::null(),0,text.as_ptr(),2,false,out.as_mut_ptr(),1) },-1);
        assert_eq!(out[0].id,0);
    }
    #[test]
    fn unicode_breaks_use_utf16_offsets_and_boundaries() {
        let t:Vec<u16>="e\u{301}😀 a".encode_utf16().collect();let mut result=[0u32;32];
        let n=unsafe{native_segment_utf16(t.as_ptr(),t.len(),0,result.as_mut_ptr(),result.len())};
        assert_eq!(&result[..n as usize], &[0,2,4,5,6]);
        let t:Vec<u16>="café world".encode_utf16().collect();
        let n=unsafe{native_segment_utf16(t.as_ptr(),t.len(),1,result.as_mut_ptr(),result.len())};
        assert_eq!(&result[..n as usize], &[0,5,10]);
        assert_eq!(unsafe{native_segment_utf16(t.as_ptr(),t.len(),2,result.as_mut_ptr(),32)},-1);
        assert_eq!(unsafe{native_segment_utf16(t.as_ptr(),t.len(),0,result.as_mut_ptr(),0)},-3);
        assert_eq!(unsafe{native_segment_utf16([0xd800].as_ptr(),1,0,result.as_mut_ptr(),32)},-2);
    }
}
