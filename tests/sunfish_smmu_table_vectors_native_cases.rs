/* TABLE_VECTORS_BEGIN */
use super::*;
#[test]fn table_vectors_native_alignment_and_all_word_corruption(){
 #[repr(C,align(16))]struct Page([u64;512]);
 for kind in 0..2{let words=core::array::from_fn(|i|if kind==0{0}else{(i as u64+1)*73});let mut page=Page(words);let expected=zero_table_groups::PreparedPage::new(words);
 assert_eq!(unsafe{verify_zero_table_groups(page.0.as_ptr(),&expected)},Ok(()));
 for at in 0..512{for bit in 0..64{page.0[at]^=1<<bit;assert_eq!(unsafe{verify_zero_table_groups(page.0.as_ptr(),&expected)},Err(Error::Tables),"kind{kind} word{at} bit{bit}");page.0[at]^=1<<bit;}}
 assert_eq!(unsafe{verify_zero_table_groups(core::ptr::null(),&expected)},Err(Error::Tables));assert_eq!(unsafe{verify_zero_table_groups(page.0.as_ptr().add(1),&expected)},Err(Error::Tables));}
}
/* TABLE_VECTORS_END */
