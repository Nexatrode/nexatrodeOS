/* RECEIPT_OPERATIONS_BEGIN */
use super::operations::reconcile;
fn good()->Option<[u32;9]>{reconcile(Some([132,132,66,309]),Some([0,15,15,14,250,15,250,250]),[( [132,132,132],132,0,0)],132,true)}
#[test]fn actual_639(){assert_eq!(good(),Some([639,396,66,118,59,132,132,132,132]));}
#[test]fn measured_not_assumed(){assert_eq!(reconcile(Some([3,4,2,9]),Some([0,1,1,1,5,1,5,5]),[([3,4,2],2,0,0)],2,true),Some([18,9,2,3,4,2,3,4,2]));}
#[test]fn other_is_included(){assert_eq!(reconcile(Some([132,132,66,309]),Some([0,15,15,14,250,15,250,250]),[([100,100,100],100,0,0),([32,32,32],32,0,0)],132,true),good());}
#[test]fn nested_counts_not_extra(){assert_eq!(reconcile(Some([132,132,66,309]),Some([0,15,15,14,250,15,0,999]),[([132,132,132],132,0,0)],132,true),good());}
#[test]fn unfinished_rejected(){assert_eq!(reconcile(Some([0;4]),Some([0;8]),[],0,false),None);}
#[test]fn missing_rejected(){assert_eq!(reconcile(None,Some([0;8]),[],0,true),None);assert_eq!(reconcile(Some([0;4]),None,[],0,true),None);}
#[test]fn failures_rejected(){assert_eq!(reconcile(Some([1,1,0,1]),Some([0,0,0,0,1,0,0,0]),[([1;3],1,1,0)],1,true),None);}
#[test]fn bad_flags_rejected(){for flag in [8,16,32,64,128,256]{assert_eq!(reconcile(Some([1,1,0,1]),Some([0,0,0,0,1,0,0,0]),[([1;3],1,0,flag)],1,true),None);}}
#[test]fn clock_unknown_counts_still_valid(){assert_eq!(reconcile(Some([1,1,0,1]),Some([0,0,0,0,1,0,0,0]),[([1;3],1,0,7)],1,true),Some([3,3,0,0,0,1,1,1,1]));}
#[test]fn mismatched_scope_rejected(){assert_eq!(reconcile(Some([2,1,0,1]),Some([0,0,0,0,1,0,0,0]),[([1,2,1],1,0,0)],1,true),None);assert_eq!(reconcile(Some([1,2,0,2]),Some([0,0,0,0,2,0,0,0]),[([1;3],1,0,0)],1,true),None);assert_eq!(reconcile(Some([1,1,0,1]),Some([0,0,0,0,1,0,0,0]),[([1;3],1,0,0)],2,true),None);}
#[test]fn detail_mismatch_rejected(){assert_eq!(reconcile(Some([1,1,0,2]),Some([0,0,0,0,1,0,0,0]),[([1;3],1,0,0)],1,true),None);}
#[test]fn saturation_rejected(){assert_eq!(reconcile(Some([u32::MAX,0,0,0]),Some([0;8]),[],0,true),None);assert_eq!(reconcile(Some([0;4]),Some([0;8]),[([u32::MAX,0,0],1,0,0)],1,true),None);assert_eq!(reconcile(Some([0;4]),Some([0;8]),[([0;3],u32::MAX,0,0)],u32::MAX,true),None);}
#[test]fn overflow_rejected(){assert_eq!(reconcile(Some([u32::MAX-1,u32::MAX-1,0,0]),Some([0;8]),[([u32::MAX-1,u32::MAX-1,0],1,0,0)],1,true),None);}
#[test]fn zero_is_valid(){assert_eq!(reconcile(Some([0;4]),Some([0;8]),[],0,true),Some([0;9]));}
/* RECEIPT_OPERATIONS_END */
