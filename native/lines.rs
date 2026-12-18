//! ASCII/UTF-8 LF and CRLF line filter. No allocator, filesystem or networking.
#![no_std]
use core::{panic::PanicInfo, slice};

#[panic_handler]
fn abort(_: &PanicInfo) -> ! { loop { core::hint::spin_loop() } }

/// The caller owns both byte slices and an output buffer of 4 * limit usize.
/// Each result is one-based line number, byte start, length, first match offset.
/// All input bytes are read-only and the buffers must be disjoint.
#[no_mangle]
pub unsafe extern "C" fn ar_select_v1(
    data: *const u8, size: usize, query: *const u8, len: usize,
    skip: usize, rows: *mut usize, limit: usize
) -> usize {
    if data.is_null() || query.is_null() || rows.is_null() || limit > 30 ||
       len == 0 || len > size || size > isize::MAX as usize { return 0; }
    let bytes = slice::from_raw_parts(data,size);
    let needle = slice::from_raw_parts(query,len);
    let mut at = 0;
    let mut number = 0;
    let mut total = 0;
    while at < size {
        number += 1;
        let start = at;
        let mut hit = usize::MAX;
        while at < size && bytes[at] != b'\n' {
            if hit == usize::MAX && bytes[at] == needle[0] && size-at >= len {
                let mut j=1;
                while j < len && bytes[at+j] == needle[j] { j+=1; }
                if j==len { hit=at-start; }
            }
            at+=1;
        }
        let end=if at>start && bytes[at-1]==b'\r' {at-1} else {at};
        if hit != usize::MAX {
            if total >= skip && total-skip < limit {
                let ptr=rows.add((total-skip)*4);
                ptr.write(number); ptr.add(1).write(start); ptr.add(2).write(end-start); ptr.add(3).write(hit);
            }
            total+=1;
        }
        at+=1;
    }
    total
}
