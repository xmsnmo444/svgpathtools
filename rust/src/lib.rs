use std::os::raw::c_int;

/// Speed of a cubic Bezier at the integration point supplied by SciPy.
///
/// `xx` contains t, then the x and y components of each of the three
/// consecutive control-point differences, in order.
///
/// # Safety
/// When n is seven, a non-null pointer must address seven readable, aligned
/// doubles for the duration of the call. QUADPACK owns this argument buffer.
#[no_mangle]
pub unsafe extern "C" fn cubic_bezier_speed(n: c_int, xx: *mut f64) -> f64 {
    if n != 7 || xx.is_null() {
        return f64::NAN;
    }
    let [t, dx0, dy0, dx1, dy1, dx2, dy2] = unsafe { *xx.cast::<[f64; 7]>() };
    let u = 1.0 - t;
    let u2 = u * u;
    let t2 = t * t;
    let dx = 3.0 * dx0 * u2 + 6.0 * dx1 * u * t + 3.0 * dx2 * t2;
    let dy = 3.0 * dy0 * u2 + 6.0 * dy1 * u * t + 3.0 * dy2 * t2;
    dx.hypot(dy)
}
