//! Memory-only source compatibility for the single-mutator LibJS experiment.
//! This is not Rust std: no files, sockets, threads, clock or OS API is exposed.
#![no_std]
extern crate alloc;
pub use core::{cell,cmp,error,ffi,fmt,iter,mem,ops,ptr,slice,str};
pub use alloc::{borrow,boxed,rc,string,vec};
pub mod prelude {
    pub use alloc::{borrow::ToOwned,boxed::Box,string::{String,ToString},vec::Vec};
    pub use core_maths::CoreFloat;
}
pub mod collections {
    pub use alloc::collections::*;
    pub use hashbrown::{HashMap,HashSet};
}
pub mod sync {pub use alloc::sync::*;pub use core::sync::atomic;}
pub mod os {pub mod raw {pub use core::ffi::*;}}
pub mod panic {
    pub use core::panic::AssertUnwindSafe;
    // The root crate's panic handler aborts. No unwind can cross an FFI call.
    pub fn catch_unwind<F:FnOnce()->R,R>(f:F)->Result<R,alloc::boxed::Box<dyn core::any::Any+Send>>{Ok(f())}
}
pub mod process {
    pub fn abort()->! {unsafe extern "C"{fn abort()->!;}unsafe{abort()}}
}
pub fn log(args:core::fmt::Arguments<'_>){
    struct Writer;
    impl core::fmt::Write for Writer {
        fn write_str(&mut self,s:&str)->core::fmt::Result {
            unsafe extern "C"{fn native_vm_log(p:*const u8,n:usize);}
            unsafe{native_vm_log(s.as_ptr(),s.len());}Ok(())
        }
    }
    let _=core::fmt::write(&mut Writer,args);
}
#[macro_export]
macro_rules! eprintln {()=>{{$crate::log(format_args!("\n"));}};($($arg:tt)*)=>{{$crate::log(format_args!($($arg)*));$crate::log(format_args!("\n"));}};}
#[macro_export]
macro_rules! println {($($arg:tt)*)=>{{$crate::eprintln!($($arg)*);}};}
