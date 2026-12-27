// SPDX-License-Identifier: BSD-2-Clause
#![no_std]

use lyon_geom::{euclid::{point2, vec2, Angle}, ArcFlags, SvgArc};

/// A cubic segment; its start is the endpoint of the previous segment.
#[derive(Clone, Copy, Debug, Default)]
#[repr(C)]
pub struct Cubic { pub x1:f32, pub y1:f32, pub x2:f32, pub y2:f32, pub x:f32, pub y:f32 }

/// Convert one SVG endpoint arc to at most four cubic segments. Inputs are
/// bounded before reaching the geometry library. A zero count is a no-op for
/// coincident endpoints. A zero radius becomes a straight cubic segment.
pub fn convert(from:(f32,f32), to:(f32,f32), radii:(f32,f32), rotation:f32, large:bool, sweep:bool, out:&mut [Cubic;4]) -> Option<usize> {
    let values=[from.0,from.1,to.0,to.1,radii.0,radii.1,rotation];
    if !values.iter().all(|v|v.is_finite() && v.abs()<=4096.0) { return None; }
    if from==to { return Some(0); }
    let arc=SvgArc { from:point2(from.0,from.1), to:point2(to.0,to.1), radii:vec2(radii.0.abs(),radii.1.abs()), x_rotation:Angle::radians(rotation), flags:ArcFlags{large_arc:large,sweep} };
    let mut count=0;
    let mut valid=true;
    arc.for_each_cubic_bezier(&mut |s| {
        let coordinates=[s.ctrl1.x,s.ctrl1.y,s.ctrl2.x,s.ctrl2.y,s.to.x,s.to.y];
        if count>=4 || !coordinates.iter().all(|v|v.is_finite() && v.abs()<=32768.0) { valid=false; return; }
        out[count]=Cubic{x1:s.ctrl1.x,y1:s.ctrl1.y,x2:s.ctrl2.x,y2:s.ctrl2.y,x:s.to.x,y:s.to.y};count+=1;
    });
    if valid && count>0 { Some(count) } else { None }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn close(a:f32,b:f32)->bool {(a-b).abs()<0.01}
    #[test] fn quarter_arc_and_reverse() {
        let mut out=[Cubic::default();4];
        let n=convert((10.,0.),(0.,10.),(10.,10.),0.,false,true,&mut out).unwrap();
        assert_eq!(n,1); assert!(close(out[0].x,0.) && close(out[0].y,10.));
        assert!(close(out[0].x1,10.) && out[0].y1>5. && out[0].y1<6.);
        let n=convert((0.,10.),(10.,0.),(10.,10.),0.,false,false,&mut out).unwrap();
        assert_eq!(n,1);assert!(close(out[0].x,10.) && close(out[0].y,0.));
    }
    #[test] fn large_rotated_and_degenerate() {
        let mut out=[Cubic::default();4];
        let n=convert((2.,3.),(12.,9.),(9.,3.),0.5,true,true,&mut out).unwrap();
        assert!((2..=4).contains(&n));assert!(close(out[n-1].x,12.) && close(out[n-1].y,9.));
        assert_eq!(convert((1.,2.),(1.,2.),(9.,3.),0.,false,false,&mut out),Some(0));
        assert_eq!(convert((1.,2.),(4.,5.),(0.,3.),0.,false,false,&mut out),Some(1));
        assert!(close(out[0].x,4.) && close(out[0].y,5.));
    }
    #[test] fn rejects_unbounded_and_nonfinite() {
        let mut out=[Cubic::default();4];
        assert!(convert((f32::NAN,0.),(1.,1.),(2.,2.),0.,false,false,&mut out).is_none());
        assert!(convert((0.,0.),(1.,1.),(4097.,2.),0.,false,false,&mut out).is_none());
    }
}
