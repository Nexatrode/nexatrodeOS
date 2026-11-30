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

// Editing uses a separately bounded service; the layout ABI stays at4096 units.
// Replacement characters preserve the UTF-16 index of every subsequent scalar.
#[no_mangle]
pub unsafe extern "C" fn native_edit_boundaries_utf16(
    text: *const u16, len: usize, out: *mut u32, capacity: usize,
) -> i32 {
    use alloc::{string::String, vec::Vec};
    use unicode_segmentation::UnicodeSegmentation;
    if text.is_null() || out.is_null() || len > 65_536 || capacity > 65_537 { return -1; }
    let value: String = decode_utf16(slice::from_raw_parts(text,len).iter().copied())
        .map(|item|item.unwrap_or(char::REPLACEMENT_CHARACTER)).collect();
    let mut utf16_offsets=alloc::vec![0u32;value.len()+1];
    let mut offset=0;
    for (byte,ch) in value.char_indices() { utf16_offsets[byte]=offset;offset+=ch.len_utf16() as u32; }
    utf16_offsets[value.len()]=offset;
    let mut boundaries: Vec<usize> = value.grapheme_indices(true).map(|(byte,_)|byte).collect();
    if boundaries.is_empty() { boundaries.push(0); }
    if *boundaries.last().unwrap()!=value.len() { boundaries.push(value.len()); }
    if boundaries.len()>capacity { return -3; }
    for (index,byte) in boundaries.iter().enumerate() { out.add(index).write(utf16_offsets[*byte]); }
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
        // DOM strings may contain isolated surrogates. Paint a replacement
        // without rewriting their UTF-16 values or shifting following clusters.
        let ch = item.unwrap_or(char::REPLACEMENT_CHARACTER);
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

#[cfg(test)]
mod editing_tests {
    extern crate std;
    use super::*;
    use std::{env,fs,vec::Vec};
    #[test]
    fn editing_boundaries_keep_utf16_offsets_for_real_graphemes_and_replacements() {
        let text=[0x65u16,0x301,13,10,0xd83e,0xddd1,0x200d,0xd83d,0xdd2c,0xd800,0x41];
        let mut out=[0u32;32];
        let count=unsafe { native_edit_boundaries_utf16(text.as_ptr(),text.len(),out.as_mut_ptr(),out.len()) };
        assert_eq!(count,6);assert_eq!(&out[..6],&[0,2,4,9,10,11]);
    }
    #[test]
    fn editing_supports_long_values_without_widening_layout_segmentation() {
        let text=std::vec![0x61u16;4097];let mut out=std::vec![0u32;4098];
        assert_eq!(unsafe{native_segment_utf16(text.as_ptr(),text.len(),0,out.as_mut_ptr(),out.len())},-1);
        let count=unsafe{native_edit_boundaries_utf16(text.as_ptr(),text.len(),out.as_mut_ptr(),out.len())};
        assert_eq!(count,4098);assert_eq!(out[0],0);assert_eq!(out[4097],4097);
        assert!(out.windows(2).all(|p|p[1]==p[0]+1));
    }
    #[test]
    fn editing_rejects_oversized_requests_and_short_output_without_writing() {
        let text=[0x61u16;4];let mut out=[0xfeedbeefu32;4];
        assert_eq!(unsafe{native_edit_boundaries_utf16(core::ptr::null(),0,out.as_mut_ptr(),4)},-1);
        assert_eq!(unsafe{native_edit_boundaries_utf16(text.as_ptr(),65537,out.as_mut_ptr(),4)},-1);
        assert_eq!(unsafe{native_edit_boundaries_utf16(text.as_ptr(),4,out.as_mut_ptr(),65538)},-1);
        assert_eq!(unsafe{native_edit_boundaries_utf16(text.as_ptr(),4,out.as_mut_ptr(),4)},-3);
        assert_eq!(out,[0xfeedbeef;4]);
    }
    #[test]
    fn editing_accepts_exact_maximum_and_empty_values() {
        let text=std::vec![0x61u16;65536];let mut out=std::vec![0u32;65537];
        assert_eq!(unsafe{native_edit_boundaries_utf16(text.as_ptr(),text.len(),out.as_mut_ptr(),out.len())},65537);
        assert_eq!(out[65536],65536);
        let mut empty=[99u32;1];let text=[0u16;0];
        assert_eq!(unsafe{native_edit_boundaries_utf16(text.as_ptr(),0,empty.as_mut_ptr(),1)},1);assert_eq!(empty,[0]);
    }
    #[test]
    fn isolated_surrogates_shape_replacement_without_changing_code_unit_clusters() {
        let font=fs::read(env::var("NATIVE_TEST_FONT").unwrap()).unwrap();
        let text=[0x41u16,0xd800,0x42,0xdc00,0x43];let mut glyphs=[Glyph::default();32];
        let count=unsafe { native_shape_utf16(font.as_ptr(),font.len(),text.as_ptr(),text.len(),false,glyphs.as_mut_ptr(),glyphs.len()) };
        assert_eq!(count,5,"JavaScript UTF-16 strings must not trap native painting");
        assert_eq!(glyphs[..5].iter().map(|g|g.cluster).collect::<Vec<_>>(),[0,1,2,3,4]);
        let face=rustybuzz::Face::from_slice(&font,0).unwrap();
        let replacement=face.glyph_index('\u{fffd}').unwrap().0 as u32;
        assert_eq!(glyphs[1].id,replacement);assert_eq!(glyphs[3].id,replacement);
        assert_eq!(text,[0x41,0xd800,0x42,0xdc00,0x43]);
    }
}
