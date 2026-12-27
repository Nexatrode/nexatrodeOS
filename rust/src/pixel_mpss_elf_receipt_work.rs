/* ELF_RECEIPT_WORK_BEGIN */
//! Existing receipt-phase and caller observations, never transport authority.
use super::*;
impl RuntimeDomain {
    pub(super) fn show_elf_receipt_work(&self, display: &Display, owner: &ModemOwner, valid: bool) {
        let span = |ticks| self.time_from_us(Some(0), ticks);
        let row = |number, label, fields: &[u32]| {
            display.header_label(number, label);
            let mut values = [(0, 8); 6];
            for (index, value) in fields.iter().enumerate() { values[index] = (*value, 8); }
            display.header_row(number, true, &values[..fields.len()]);
        };
        let wire = |number, lane, fields: &[u32]| {
            let mut values = [(0, 8); 9];
            for (index, value) in fields.iter().enumerate() { values[index] = (*value, 8); }
            display.wire_row(number, lane, &values[..fields.len()]);
        };
        let domain = owner.elf_domain_costs();
        let sample = owner.elf_sample_costs();
        let rx = owner.elf_receive_work();
        let tx = owner.elf_transmit_work();
        wire(2, 3, &[
            rx.map_or(u32::MAX, |v| v.count), rx.map_or(u32::MAX, |v| v.omitted),
            rx.map_or(u32::MAX, |v| u32::from(v.finished)), rx.map_or(u32::MAX, |v| v.unparsed),
            rx.map_or(u32::MAX, |v| v.unknown_samples), rx.map_or(u32::MAX, |v| u32::from(v.overflow)),
            tx.map_or(u32::MAX, |v| v.count), tx.map_or(u32::MAX, |v| v.omitted),
            sample.map_or(u32::MAX, |v| v.entries.iter().flatten().count() as u32)]);
        let phases = core::array::from_fn::<_, 6, _>(|index| {
            if valid { span(domain.map(|v| v.phases[index])) } else { u32::MAX }
        });
        row(4, "FAULT ASID ROUTE REGS SETUP TABLE US", &phases);
        let other = sample.map(|v| v.other);
        let open = sample.is_some_and(|v| v.pending == Some(32));
        let other_valid = sample.is_some_and(|v| !v.invalid && !v.overflow)
            && other.is_some_and(|v| v.flags == 0 && v.failures == 0) && !open;
        wire(4, 3, &[
            other.map_or(u32::MAX, |v| v.attempts), other.map_or(u32::MAX, |v| v.failures),
            other.map_or(u32::MAX, |v| v.calls[0]), other.map_or(u32::MAX, |v| v.calls[1]),
            other.map_or(u32::MAX, |v| v.calls[2]),
            span(other.filter(|_| other_valid).and_then(|v| v.total_ticks())),
            other.map_or(u32::MAX, |v| u32::from(v.flags) | (u32::from(open) << 8))]);
        let parts = domain.and_then(|v| {
            let sum = v.phases.into_iter().try_fold(0u64, u64::checked_add)?;
            let envelope = v.spans[0].checked_add(v.spans[2])?;
            Some([v.spans[0], v.spans[1], v.spans[2], sum, envelope, envelope.checked_sub(sum)?])
        });
        row(5, "PRE BODY POST SUM ENVELOPE GAP US", &parts.filter(|_| valid)
            .map_or([u32::MAX; 6], |v| v.map(|ticks| span(Some(ticks)))));
        wire(5, 3, &[
            domain.map_or(u32::MAX, |v| v.operations),
            domain.map_or(u32::MAX, |v| u32::from(v.valid())), u32::from(valid),
            sample.map_or(u32::MAX, |v| v.count), sample.map_or(u32::MAX, |v| v.failures),
            sample.and_then(|v| v.pending).map_or(u32::MAX, |v| v as u32),
            sample.map_or(u32::MAX, |v| u32::from(v.invalid)),
            sample.map_or(u32::MAX, |v| u32::from(v.overflow))]);
/* ELF_OPERATION_PHASES_BEGIN */
        #[cfg(not(feature="sunfish-elf-operation-phases"))]
/* ELF_OPERATION_PHASES_END */
        for index in 0..32 {
            let bin = sample.and_then(|v| v.entries[index]);
            let open = sample.is_some_and(|v| v.pending == Some(index));
            let numeric = sample.is_some_and(|v| !v.invalid && !v.overflow) && !open
                && bin.is_some_and(|v| v.flags == 0 && v.failures == 0);
            wire(6 + index / 4, index % 4, &bin.map_or([u32::MAX; 9], |v| [
                v.site[0], v.site[1], v.attempts, v.failures, v.calls[0], v.calls[1], v.calls[2],
                span(numeric.then(|| v.total_ticks()).flatten()),
                u32::from(v.flags) | (u32::from(open) << 8)]));
        }
/* ELF_OPERATION_PHASES_BEGIN */
        #[cfg(feature="sunfish-elf-operation-phases")]
        self.show_elf_operation_phases(display,owner,valid);
/* ELF_OPERATION_PHASES_END */
    }
}
/* ELF_OPERATION_PHASES_BEGIN */
#[cfg(feature="sunfish-elf-operation-phases")]
impl RuntimeDomain {
    fn show_elf_operation_phases(&self,display:&Display,owner:&ModemOwner,valid:bool) {
        display.replace_line(1,"ELF OPERATION PHASES");
        let span=|value|self.time_from_us(Some(0),value);
        let row=|number,label,fields:&[u32]|{display.header_label(number,label);let mut values=[(0,8);6];for(i,v)in fields.iter().enumerate(){values[i]=(*v,8);}display.header_row(number,true,&values[..fields.len()]);};
        let wire=|number,lane,fields:&[u32]|{let mut values=[(0,8);9];for(i,v)in fields.iter().enumerate(){values[i]=(*v,8);}display.wire_row(number,lane,&values[..fields.len()]);};
        let categories=owner.elf_category_costs();let domain=owner.elf_domain_costs();
        let calls=owner.elf_transmit_work().and_then(|v|v.window_call_delta());
        let operation_sum=categories.and_then(|rows|rows.into_iter().try_fold(0u32,|sum,v|sum.checked_add(v.operations)));
        let phase_sum=categories.and_then(|rows|{let mut sums=[0u64;6];for v in rows{for i in 0..6{sums[i]=sums[i].checked_add(v.phases[i])?;}}Some(sums)});
        let span_sum=categories.and_then(|rows|{let mut sums=[0u64;3];for v in rows{for i in 0..3{sums[i]=sums[i].checked_add(v.spans[i])?;}}Some(sums)});
        let phases_match=phase_sum.zip(domain).map(|(a,b)|a==b.phases);
        let spans_match=span_sum.zip(domain).map(|(a,b)|a==b.spans);
        let counts_match=categories.zip(calls).map(|(rows,calls)|rows.iter().zip(calls).all(|(row,n)|n!=u32::MAX&&row.operations==n));
        let rows_valid=categories.is_some_and(|rows|rows.iter().all(|v|{
            let empty=v.operations==0&&v.phases==[0;6]&&v.spans==[0;3];
            let sum=v.phases.into_iter().try_fold(0u64,u64::checked_add);
            let envelope=v.spans[0].checked_add(v.spans[2]);
            v.seen&&v.finished&&!v.bad&&!v.faults&&(v.valid()||empty)
                &&sum.zip(envelope).is_some_and(|(a,b)|a<=b)
                &&v.spans.into_iter().try_fold(0u64,u64::checked_add).is_some()
        }));
        let reconciled=valid&&rows_valid&&phases_match==Some(true)&&spans_match==Some(true)
            &&counts_match==Some(true)&&operation_sum.zip(domain).is_some_and(|(a,b)|a!=u32::MAX&&a==b.operations);
        for index in 0..4 {
            let value=categories.map(|rows|rows[index]);
            let numeric=value.filter(|_|reconciled);
            row(6+index,["STATUS FAULT ASID ROUTE REGS SETUP TABLE","CURSOR FAULT ASID ROUTE REGS SETUP TABLE","READ FAULT ASID ROUTE REGS SETUP TABLE","CTL FAULT ASID ROUTE REGS SETUP TABLE"][index],
                &core::array::from_fn::<_,6,_>(|i|span(numeric.map(|v|v.phases[i]))));
            let parts=numeric.and_then(|v|{let sum=v.phases.into_iter().try_fold(0u64,u64::checked_add)?;let env=v.spans[0].checked_add(v.spans[2])?;Some([v.spans[0],v.spans[1],v.spans[2],sum,env,env.checked_sub(sum)?])});
            let p=parts.map_or([u32::MAX;6],|v|v.map(|v|span(Some(v))));
            wire(6+index,3,&[index as u32,value.map_or(u32::MAX,|v|v.operations),p[0],p[1],p[2],p[3],p[4],p[5],calls.map_or(u32::MAX,|v|v[index])]);
        }
        row(10,"MATCH SUM OPS GLOBAL PHASE SPAN COUNTS",&[u32::from(reconciled),operation_sum.unwrap_or(u32::MAX),domain.map_or(u32::MAX,|v|v.operations),phases_match.map_or(u32::MAX,u32::from),spans_match.map_or(u32::MAX,u32::from),counts_match.map_or(u32::MAX,u32::from)]);
        row(11,"CALLS STATUS CURSOR READ CONTROL",&calls.unwrap_or([u32::MAX;4]));
        wire(11,3,&owner.elf_transmit_work().and_then(|v|v.unprofiled_call_delta()).unwrap_or([u32::MAX;4]));
        let phases=self.elf_runtime_phases.summary();let mut runtime=[u32::MAX;6];for i in 0..4{runtime[i]=span(phases.map(|v|v[i]));}runtime[4..].copy_from_slice(&self.elf_runtime_phases.calls);
        row(12,"RUNTIME ROUTER SERVICE GAP TOTAL CALLS",&runtime);
        wire(12,3,&[u32::from(self.elf_runtime_phases.invalid),self.elf_service_io[0],self.elf_service_io[1],self.elf_service_io[2],self.elf_service_io[3]]);
        display.header_label(13,"DETAIL IO US0 7 CALLS0 7");let details=owner.elf_checked_costs();
        wire(13,2,&core::array::from_fn::<_,8,_>(|i|if valid{span(details.and_then(|v|v.time_delta(i)))}else{u32::MAX}));
        wire(13,3,&core::array::from_fn::<_,8,_>(|i|details.and_then(|v|v.call_delta(i)).unwrap_or(u32::MAX)));
    }
}
/* ELF_OPERATION_PHASES_END */
/* ELF_RECEIPT_WORK_END */
/* ELF_CONTROL_SITES_BEGIN */
#[cfg(feature="sunfish-elf-control-sites")]
impl RuntimeDomain {
    pub(super) fn show_elf_control_sites(&self,display:&Display,owner:&ModemOwner,valid:bool){
/* SMEM_HALFWORDS_BEGIN */
        #[cfg(not(feature="sunfish-smem-metadata-halfwords"))]
/* SMEM_HALFWORDS_END */
        display.replace_line(1,"ELF CALLER PHASES");
/* SMEM_HALFWORDS_BEGIN */
        #[cfg(feature="sunfish-smem-metadata-halfwords")]
/* SMEM_PAIRS_BEGIN */
        #[cfg(not(feature="sunfish-smem-metadata-pairs"))]
/* SMEM_PAIRS_END */
/* SMP2P_SNAPSHOT64_BEGIN */
        #[cfg(not(feature="sunfish-smp2p-snapshot64"))]
/* SMP2P_SNAPSHOT64_END */
        display.replace_line(1,"ELF METADATA HALFWORDS");
/* SMEM_PAIRS_BEGIN */
        #[cfg(feature="sunfish-smem-metadata-pairs")]
/* SMP2P_SNAPSHOT64_BEGIN */
        #[cfg(not(feature="sunfish-smp2p-snapshot64"))]
/* SMP2P_SNAPSHOT64_END */
        display.replace_line(1,"ELF METADATA PAIRS");
/* SMEM_PAIRS_END */
/* SMEM_HALFWORDS_END */
/* SMP2P_SNAPSHOT64_BEGIN */
        #[cfg(feature="sunfish-smp2p-snapshot64")]
/* SNAPSHOT_INLINE_BEGIN */
        #[cfg(not(feature="sunfish-snapshot64-inline"))]
/* SNAPSHOT_INLINE_END */
        display.replace_line(1,"ELF SMP2P SNAPSHOT64");
/* SNAPSHOT_INLINE_BEGIN */
        #[cfg(feature="sunfish-snapshot64-inline")]
        display.replace_line(1,"ELF SNAPSHOT64 INLINE");
/* SNAPSHOT_INLINE_END */
/* SMP2P_SNAPSHOT64_END */
        let span=|v|self.time_from_us(Some(0),v);
        let row=|number,label,fields:&[u32]|{display.header_label(number,label);let mut values=[(0,8);6];for(i,v)in fields.iter().enumerate(){values[i]=(*v,8);}display.header_row(number,true,&values[..fields.len()]);};
        let wire=|number,lane,fields:&[u32]|{let mut values=[(0,8);9];for(i,v)in fields.iter().enumerate(){values[i]=(*v,8);}display.wire_row(number,lane,&values[..fields.len()]);};
        let trace=owner.elf_control_sites();let rx=owner.elf_receive_work();
        let expected_calls=owner.elf_transmit_work().and_then(|v|v.window_call_delta()).map(|v|v[3]);
        let expected_ticks=rx.and_then(|v|v.arm_io).zip(rx.and_then(|v|v.records.iter().flatten().last()).and_then(|v|v.io))
            .and_then(|(a,b)|(a[3]!=u64::MAX&&b[3]!=u64::MAX).then(||b[3].checked_sub(a[3])).flatten());
        let sums=trace.and_then(|v|v.entries.iter().flatten().try_fold((0u32,0u64),|(n,t),v|Some((n.checked_add(v.calls)?,t.checked_add(v.ticks)?))));
        let matched=valid&&trace.is_some_and(|v|v.seen&&v.finished&&!v.bad&&v.failures==0&&v.omitted==0&&v.calls!=u32::MAX&&v.ticks!=u64::MAX
            &&v.entries.iter().flatten().all(|v|v.calls!=0&&v.calls!=u32::MAX&&v.failures==0&&!v.bad&&v.site[1]!=0&&v.detail<6&&v.ticks!=u64::MAX))
            &&sums.zip(trace).is_some_and(|((n,t),v)|n==v.calls&&t==v.ticks)
            &&trace.zip(expected_calls).is_some_and(|(v,n)|n!=u32::MAX&&v.calls==n)
            &&trace.zip(expected_ticks).is_some_and(|(v,t)|v.ticks==t)&&span(expected_ticks)!=u32::MAX;
        let phase_sums=trace.and_then(|v|v.entries.iter().flatten().try_fold([0u64;3],|a,v|{
            let b=v.spans?;if b.iter().any(|t|*t==u64::MAX)||b.into_iter().try_fold(0u64,u64::checked_add)?>v.ticks{return None;}
            Some([a[0].checked_add(b[0])?,a[1].checked_add(b[1])?,a[2].checked_add(b[2])?])
        }));
        let category=owner.elf_category_costs().map(|v|v[3]);
        let phase_match=matched&&trace.zip(phase_sums).is_some_and(|(v,s)|v.spans==Some(s))
            &&trace.zip(category).is_some_and(|(v,c)|c.valid()&&c.operations==v.calls&&v.spans==Some(c.spans))
            &&phase_sums.is_some_and(|s|s.into_iter().all(|t|span(Some(t))!=u32::MAX));
        let journal=owner.elf_between_trace();
        row(2,"ERROR FIN INVALID FAIL OVER LOST",&[self.error,journal.map_or(u32::MAX,|v|u32::from(v.finished)),journal.map_or(u32::MAX,|v|u32::from(v.invalidated)),journal.map_or(u32::MAX,|v|u32::from(v.failed)),journal.map_or(u32::MAX,|v|u32::from(v.overflow)),journal.map_or(u32::MAX,|v|v.lost_passes)]);
        wire(2,3,&[trace.map_or(u32::MAX,|v|v.calls),trace.map_or(u32::MAX,|v|v.failures),trace.map_or(u32::MAX,|v|v.omitted),
            trace.map_or(u32::MAX,|v|u32::from(v.seen)),trace.map_or(u32::MAX,|v|u32::from(v.finished)),trace.map_or(u32::MAX,|v|u32::from(v.bad)),
            u32::from(matched),trace.map_or(u32::MAX,|v|v.entries.iter().flatten().count()as u32),expected_calls.unwrap_or(u32::MAX)]);
        let phases=self.elf_runtime_phases.summary();let mut runtime=[u32::MAX;6];for i in 0..4{runtime[i]=span(phases.map(|v|v[i]));}runtime[4..].copy_from_slice(&self.elf_runtime_phases.calls);
        row(12,"RUNTIME ROUTER SERVICE GAP TOTAL CALLS",&runtime);
        wire(12,3,&[u32::from(self.elf_runtime_phases.invalid),self.elf_service_io[0],self.elf_service_io[1],self.elf_service_io[2],self.elf_service_io[3],
            span(expected_ticks),span(sums.map(|v|v.1)),sums.map_or(u32::MAX,|v|v.0),expected_calls.unwrap_or(u32::MAX)]);
        let phases=phase_sums.filter(|_|phase_match);
        let phase_total=phases.and_then(|s|s.into_iter().try_fold(0u64,u64::checked_add));
        row(13,"CONTROL PRE BODY POST SUM N MATCH",&[span(phases.map(|s|s[0])),span(phases.map(|s|s[1])),span(phases.map(|s|s[2])),span(phase_total),trace.map_or(u32::MAX,|v|v.calls),u32::from(phase_match)]);
        wire(13,3,&[span(phase_sums.map(|s|s[0])),span(phase_sums.map(|s|s[1])),span(phase_sums.map(|s|s[2])),span(category.map(|c|c.spans[0])),span(category.map(|c|c.spans[1])),span(category.map(|c|c.spans[2])),span(trace.map(|v|v.ticks)),span(trace.zip(phase_total).and_then(|(v,t)|v.ticks.checked_sub(t))),u32::from(phase_match)]);
        let labels=["C1 FILE LINE DETAIL N TIME US","C2 FILE LINE DETAIL N TIME US","C3 FILE LINE DETAIL N TIME US","C4 FILE LINE DETAIL N TIME US","C5 FILE LINE DETAIL N TIME US","C6 FILE LINE DETAIL N TIME US","C7 FILE LINE DETAIL N TIME US","C8 FILE LINE DETAIL N TIME US","C9 FILE LINE DETAIL N TIME US","C10 FILE LINE DETAIL N TIME US","C11 FILE LINE DETAIL N TIME US","C12 FILE LINE DETAIL N TIME US"];
        let mut used=0u64;
        for rank in 0..12 {
            let index=trace.and_then(|v|(0..v.entries.len()).filter(|i|used&(1u64<<i)==0&&v.entries[*i].is_some()).max_by_key(|i|{
                let b=v.entries[*i].unwrap();(if b.bad||b.ticks==u64::MAX{0}else{b.ticks},b.calls,v.entries.len()-*i)
            }));
            let entry=index.and_then(|i|{used|=1u64<<i;trace.and_then(|v|v.entries[i])});
            row(14+rank,labels[rank],&[rank as u32+1,entry.map_or(u32::MAX,|v|v.site[0]),entry.map_or(u32::MAX,|v|v.site[1]),
                entry.map_or(u32::MAX,|v|u32::from(v.detail)),entry.map_or(u32::MAX,|v|v.calls),span(entry.filter(|_|matched).map(|v|v.ticks))]);
            let p=entry.filter(|_|phase_match).and_then(|v|v.spans);
            let overhead=entry.zip(p).and_then(|(v,s)|v.ticks.checked_sub(s.into_iter().try_fold(0u64,u64::checked_add)?));
            wire(14+rank,3,&[entry.map_or(u32::MAX,|v|v.failures),entry.map_or(u32::MAX,|v|u32::from(v.bad)),u32::from(matched),index.map_or(u32::MAX,|v|v as u32),u32::from(phase_match),span(p.map(|s|s[0])),span(p.map(|s|s[1])),span(p.map(|s|s[2])),span(overhead)]);
        }
    }
}
/* ELF_CONTROL_SITES_END */
