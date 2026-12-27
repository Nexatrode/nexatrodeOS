//! Experimental C ABI for using upstream TreeConstruction with a native DOM host.
//!
//! The host table is owned by the C++ application and must have static lifetime.
//! The parser and tokenizer pointers are owned by the caller and must remain live
//! during each call. This wrapper intentionally exposes the upstream tree-builder
//! run boundaries without importing upstream LibWeb's Rust DOM/controller crate.

use alloc::boxed::Box;
use core::ffi::c_void;

use crate::parser::{
    RustFfiHtmlNamespace, RustFfiHtmlParserContextAttribute, RustFfiHtmlQuirksMode,
    TreeConstruction, TreeHost,
};
use crate::RustFfiTokenizerHandle;

pub struct RustFfiHtmlParserHandle {
    tree: TreeConstruction,
}

/// Stop reasons expected by the native HTMLParser controller.
#[repr(C)]
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RustFfiHtmlParserRunResult {
    Ok = 0,
    ExecuteScript = 1,
    ExecuteSvgScript = 2,
    ProcessMetaElement = 3,
    InvalidHandle = 255,
}

/// Creates an empty tree-construction state.
#[unsafe(no_mangle)]
pub extern "C" fn rust_native_tree_parser_create() -> *mut RustFfiHtmlParserHandle {
    Box::into_raw(Box::new(RustFfiHtmlParserHandle { tree: TreeConstruction::default() }))
}

/// # Safety
/// `parser` must be null or a still-owned pointer returned by `rust_native_tree_parser_create`.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_native_tree_parser_destroy(parser: *mut RustFfiHtmlParserHandle) {
    if !parser.is_null() {
        drop(unsafe { Box::from_raw(parser) });
    }
}

/// Runs upstream tree construction until input ends or a script/meta/insertion-point boundary.
/// Return values match `RunResult`: 0=Ok, 1=ExecuteScript, 2=ExecuteSvgScript, 3=ProcessMetaElement.
///
/// # Safety
/// `parser`, `dom`, `tokenizer`, and `host` must be live. `dom` must point to a static C-compatible
/// `TreeHost` table; the two handles must not be mutably accessed concurrently.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_native_tree_parser_run(
    parser: *mut RustFfiHtmlParserHandle,
    dom: *const TreeHost,
    tokenizer: *mut RustFfiTokenizerHandle,
    host: *mut c_void,
    scripting_enabled: bool,
    allow_declarative_shadow_roots: bool,
    stop_at_insertion_point: bool,
) -> u8 {
    if parser.is_null() || dom.is_null() || tokenizer.is_null() {
        return u8::MAX;
    }
    // Keep the parser and tokenizer as raw pointers across tree construction. Upstream explicitly
    // allows TreeHost callbacks to run script and reenter the parser, so holding `&mut` references
    // to either handle across `TreeConstruction::run` would violate Rust's aliasing rules.
    let tree = unsafe { core::ptr::addr_of_mut!((*parser).tree) };
    let tokenizer = unsafe { core::ptr::addr_of_mut!((*tokenizer).tokenizer) };
    // SAFETY: The caller promises `dom` points to a static table, and holds exclusive parser and
    // tokenizer access for this call. TreeConstruction::run uses raw pointers to support reentry.
    let result = unsafe {
        TreeConstruction::run(
            tree,
            &*dom,
            tokenizer,
            host,
            scripting_enabled,
            allow_declarative_shadow_roots,
            stop_at_insertion_point,
        )
    };
    match result {
        crate::parser::RunResult::Ok => 0,
        crate::parser::RunResult::ExecuteScript => 1,
        crate::parser::RunResult::ExecuteSvgScript => 2,
        crate::parser::RunResult::ProcessMetaElement => 3,
    }
}

/// C++ parser-controller entry point. Its DOM callback table is passed per run,
/// keeping the table lifetime and parser lifetime explicit at the ABI boundary.
///
/// # Safety
/// Same pointer and reentrancy requirements as `rust_native_tree_parser_run`.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_html_parser_run_document(
    parser: *mut RustFfiHtmlParserHandle,
    dom: *const TreeHost,
    tokenizer: *mut RustFfiTokenizerHandle,
    host: *mut c_void,
    scripting_enabled: bool,
    allow_declarative_shadow_roots: bool,
    stop_at_insertion_point: bool,
) -> RustFfiHtmlParserRunResult {
    match unsafe {
        rust_native_tree_parser_run(
            parser,
            dom,
            tokenizer,
            host,
            scripting_enabled,
            allow_declarative_shadow_roots,
            stop_at_insertion_point,
        )
    } {
        0 => RustFfiHtmlParserRunResult::Ok,
        1 => RustFfiHtmlParserRunResult::ExecuteScript,
        2 => RustFfiHtmlParserRunResult::ExecuteSvgScript,
        3 => RustFfiHtmlParserRunResult::ProcessMetaElement,
        _ => RustFfiHtmlParserRunResult::InvalidHandle,
    }
}

/// Creates tree-construction state for an HTMLParser instance.
#[unsafe(no_mangle)]
pub extern "C" fn rust_html_parser_create() -> *mut RustFfiHtmlParserHandle {
    rust_native_tree_parser_create()
}

/// Releases state created by `rust_html_parser_create`.
///
/// # Safety
/// `parser` must be null or an owned pointer returned by `rust_html_parser_create`.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_html_parser_destroy(parser: *mut RustFfiHtmlParserHandle) {
    unsafe { rust_native_tree_parser_destroy(parser) };
}

/// Takes the script that caused the last run to stop.
///
/// # Safety
/// `parser` must be null or an owned parser handle.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_html_parser_take_pending_script(
    parser: *mut RustFfiHtmlParserHandle,
) -> usize {
    unsafe { rust_native_tree_parser_take_pending_script(parser) }
}

/// Takes the SVG script that caused the last run to stop.
///
/// # Safety
/// `parser` must be null or an owned parser handle.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_html_parser_take_pending_svg_script(
    parser: *mut RustFfiHtmlParserHandle,
) -> usize {
    unsafe { rust_native_tree_parser_take_pending_svg_script(parser) }
}

/// Takes the meta element that caused the last run to stop for encoding handling.
///
/// # Safety
/// `parser` must be null or an owned parser handle.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_html_parser_take_pending_meta_element(
    parser: *mut RustFfiHtmlParserHandle,
) -> usize {
    unsafe { rust_native_tree_parser_take_pending_meta_element(parser) }
}

/// Returns and clears the parser's stop-parsing request.
///
/// # Safety
/// `parser` must be null or an owned parser handle.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_html_parser_take_stop_parsing_request(
    parser: *mut RustFfiHtmlParserHandle,
) -> bool {
    unsafe { rust_native_tree_parser_take_stop_parsing_request(parser) }
}

/// Removes all open elements from parser state while notifying the DOM host.
///
/// # Safety
/// Same requirements as `rust_native_tree_parser_pop_all_open_elements`.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_html_parser_pop_all_open_elements(
    parser: *mut RustFfiHtmlParserHandle,
    dom: *const TreeHost,
) {
    unsafe { rust_native_tree_parser_pop_all_open_elements(parser, dom) };
}

/// Traces nodes retained by tree-construction state.
///
/// # Safety
/// Same requirements as `rust_native_tree_parser_visit_edges`.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_html_parser_visit_edges(
    parser: *const RustFfiHtmlParserHandle,
    dom: *const TreeHost,
    visitor: *mut c_void,
) {
    unsafe { rust_native_tree_parser_visit_edges(parser, dom, visitor) };
}

/// Initializes upstream fragment tree-construction state.
///
/// # Safety
/// All handles and borrowed input pointers must satisfy `TreeConstruction::begin_fragment`'s contract.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_native_tree_parser_begin_fragment(
    parser: *mut RustFfiHtmlParserHandle,
    tokenizer: *mut RustFfiTokenizerHandle,
    scripting_mode_is_disabled: bool,
    root: usize,
    root_insertion_target: usize,
    context_element: usize,
    context_namespace: RustFfiHtmlNamespace,
    context_namespace_uri_ptr: *const u16,
    context_namespace_uri_len: usize,
    context_local_name: usize,
    context_attributes: *const RustFfiHtmlParserContextAttribute,
    context_attribute_count: usize,
    document_quirks_mode: RustFfiHtmlQuirksMode,
    allow_declarative_shadow_roots: bool,
    form_element: usize,
) {
    let Some(parser) = (unsafe { parser.as_mut() }) else { return };
    let Some(tokenizer) = (unsafe { tokenizer.as_mut() }) else { return };
    // SAFETY: Forwarded from the caller to the upstream fragment algorithm.
    unsafe {
        parser.tree.begin_fragment(
            &mut tokenizer.tokenizer,
            scripting_mode_is_disabled,
            root,
            root_insertion_target,
            context_element,
            context_namespace,
            context_namespace_uri_ptr,
            context_namespace_uri_len,
            context_local_name,
            context_attributes,
            context_attribute_count,
            document_quirks_mode,
            allow_declarative_shadow_roots,
            form_element,
        );
    }
}

/// Starts fragment tree construction using the upstream parser's native context ABI.
///
/// # Safety
/// `parser`, `tokenizer`, the context attribute slice, and any string buffers must remain live
/// for this call. The parser and tokenizer must be exclusively owned by the caller.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_html_parser_begin_fragment(
    parser: *mut RustFfiHtmlParserHandle,
    tokenizer: *mut RustFfiTokenizerHandle,
    scripting_mode_is_disabled: bool,
    root: usize,
    root_insertion_target: usize,
    context_element: usize,
    context_namespace: RustFfiHtmlNamespace,
    context_namespace_uri_ptr: *const u16,
    context_namespace_uri_len: usize,
    context_local_name: usize,
    context_attributes: *const RustFfiHtmlParserContextAttribute,
    context_attribute_count: usize,
    document_quirks_mode: RustFfiHtmlQuirksMode,
    allow_declarative_shadow_roots: bool,
    form_element: usize,
) {
    unsafe {
        rust_native_tree_parser_begin_fragment(
            parser,
            tokenizer,
            scripting_mode_is_disabled,
            root,
            root_insertion_target,
            context_element,
            context_namespace,
            context_namespace_uri_ptr,
            context_namespace_uri_len,
            context_local_name,
            context_attributes,
            context_attribute_count,
            document_quirks_mode,
            allow_declarative_shadow_roots,
            form_element,
        )
    }
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_native_tree_parser_set_sanitizer(
    parser: *mut RustFfiHtmlParserHandle,
    sanitizing: bool,
    allows_comments: bool,
) {
    if let Some(parser) = unsafe { parser.as_mut() } {
        parser.tree.set_sanitizer(sanitizing, allows_comments);
    }
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_native_tree_parser_take_pending_script(
    parser: *mut RustFfiHtmlParserHandle,
) -> usize {
    unsafe { parser.as_mut() }.and_then(|parser| parser.tree.take_pending_script()).unwrap_or(0)
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_native_tree_parser_take_pending_svg_script(
    parser: *mut RustFfiHtmlParserHandle,
) -> usize {
    unsafe { parser.as_mut() }.and_then(|parser| parser.tree.take_pending_svg_script()).unwrap_or(0)
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_native_tree_parser_take_pending_meta_element(
    parser: *mut RustFfiHtmlParserHandle,
) -> usize {
    unsafe { parser.as_mut() }.and_then(|parser| parser.tree.take_pending_meta_element()).unwrap_or(0)
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_native_tree_parser_take_stop_parsing_request(
    parser: *mut RustFfiHtmlParserHandle,
) -> bool {
    unsafe { parser.as_mut() }.is_some_and(|parser| parser.tree.take_stop_parsing_request())
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_native_tree_parser_pop_all_open_elements(
    parser: *mut RustFfiHtmlParserHandle,
    dom: *const TreeHost,
) {
    if parser.is_null() || dom.is_null() {
        return;
    }
    let tree = unsafe { core::ptr::addr_of_mut!((*parser).tree) };
    // SAFETY: The C++ caller holds the parser and `dom` has static lifetime. The upstream method
    // uses a raw pointer because its pop callback can reenter parser code.
    unsafe { TreeConstruction::pop_all_open_elements(tree, &*dom) };
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn rust_native_tree_parser_visit_edges(
    parser: *const RustFfiHtmlParserHandle,
    dom: *const TreeHost,
    visitor: *mut c_void,
) {
    let (Some(parser), Some(dom)) = (unsafe { parser.as_ref() }, unsafe { dom.as_ref() }) else { return };
    parser.tree.visit_edges(dom, visitor);
}

