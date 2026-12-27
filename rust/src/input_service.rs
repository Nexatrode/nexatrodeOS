#![no_std]
#![no_main]

#[cfg(target_os = "none")]
#[path = "freestanding.rs"]
mod freestanding;

mod input_protocol;

use core::{
    cell::UnsafeCell,
    ptr,
    ptr::NonNull,
    sync::atomic::{AtomicU32, Ordering},
};
use input_protocol::{
    ABS_X, ABS_Y, BTN_LEFT, DEVICE_KEYBOARD, DEVICE_TABLET, DISPLAY_HEIGHT, DISPLAY_WIDTH,
    EVENT_ABS, EVENT_CAPACITY, EVENT_KEY, EVENT_SYN, EventRecord, EventRing, FocusTarget, KEY_ESC,
    KEY_TAB, KeyOwners, NavigationAction, POINTER_PARK_X, POINTER_PARK_Y, REPLY_ROUTED_EVENT_OK,
    REQUEST_ROUTED_EVENT, SYN_REPORT, UiPointerState, focus_value, next_focus_target,
    onscreen_key_code, onscreen_keyboard_area, tablet_axis_to_pixel, touch_calculator_action,
    touch_contacts_action, touch_focus_target, touch_navigation_action, touch_notes_action,
    touch_notes_list_action, touch_phone_action, valid_event,
};
use sel4_microkit::{
    Channel, ChannelSet, Handler, Infallible, MessageInfo, MessageRegisterValue, debug_println,
    memory_region_symbol, protection_domain, set_mr,
};

const INPUT_NOTIFICATION: Channel = Channel::new(0);
const NOTES_INPUT: Channel = Channel::new(2);
const CONTACTS_INPUT: Channel = Channel::new(3);
const GPU_FOCUS_NOTIFICATION: Channel = Channel::new(4);
const CALCULATOR_INPUT: Channel = Channel::new(5);
const CALENDAR_INPUT: Channel = Channel::new(6);
const MESSAGES_INPUT: Channel = Channel::new(7);
const PHONE_INPUT: Channel = Channel::new(8);
#[cfg(feature = "utm-slint-input")]
const SLINT_INPUT: Channel = Channel::new(9);
#[cfg(feature = "utm-slint-input")]
const REQUEST_SLINT_EVENT: u64 = 0x530;

#[protection_domain]
fn init() -> InputService {
    let ring = memory_region_symbol!(input_handoff: *mut EventRing);
    let ui_focus = memory_region_symbol!(ui_focus: *mut AtomicU32);
    let ui_pointer = memory_region_symbol!(ui_pointer: *mut UiPointerState);
    let notes_touch_mode = memory_region_symbol!(notes_touch_mode: *mut AtomicU32);
    unsafe {
        ui_focus.as_ref().store(
            focus_value(if cfg!(feature = "utm-slint-input") {
                FocusTarget::Notes
            } else {
                FocusTarget::None
            }),
            Ordering::Release,
        );
        ui_pointer.as_ptr().write(UiPointerState::new());
    };
    debug_println!(
        "UIINPUT|READY: bounded event service capacity={} posted=224 focus={} touch-surfaces=notes,contacts,calculator,clock,calendar,messages pointer=guest-cursor",
        EVENT_CAPACITY,
        focus_name(if cfg!(feature = "utm-slint-input") {
            FocusTarget::Notes
        } else {
            FocusTarget::None
        })
    );
    InputService {
        ring,
        ui_focus,
        ui_pointer,
        notes_touch_mode,
        focus: if cfg!(feature = "utm-slint-input") {
            FocusTarget::Notes
        } else {
            FocusTarget::None
        },
        tablet_x: None,
        tablet_y: None,
        key_owners: KeyOwners::new(),
        next_sequence: 0,
        accepted: 0,
        forwarded: 0,
        unfocused: 0,
        rejected: 0,
        call_errors: 0,
        seen_dropped: 0,
        gpu_dirty: false,
        last_pointer_gpu_x: POINTER_PARK_X,
        last_pointer_gpu_y: POINTER_PARK_Y,
        #[cfg(feature = "utm-slint-input")]
        pointer_down: false,
        #[cfg(feature = "utm-slint-input")]
        last_drag_x: u32::MAX,
        #[cfg(feature = "utm-slint-input")]
        last_drag_y: u32::MAX,
    }
}

#[cfg(feature = "utm-slint-input")]
fn kick_slint_catch_up(ui_focus: NonNull<AtomicU32>) {
    // Volatile — matches slint's write_volatile on uncached ui_focus[1].
    let flag = unsafe { ui_focus.as_ptr().add(1).cast::<u32>() };
    let catch_up = unsafe { core::ptr::read_volatile(flag) };
    if catch_up == 0 {
        return;
    }
    unsafe { core::ptr::write_volatile(flag, 0) };
    debug_println!("UIINPUT|CATCH_UP: notify slint wallet boot");
    SLINT_INPUT.notify();
}

struct InputService {
    ring: NonNull<EventRing>,
    ui_focus: NonNull<AtomicU32>,
    ui_pointer: NonNull<UiPointerState>,
    notes_touch_mode: NonNull<AtomicU32>,
    focus: FocusTarget,
    tablet_x: Option<u32>,
    tablet_y: Option<u32>,
    key_owners: KeyOwners,
    next_sequence: MessageRegisterValue,
    accepted: u32,
    forwarded: u32,
    unfocused: u32,
    rejected: u32,
    call_errors: u32,
    seen_dropped: u32,
    gpu_dirty: bool,
    last_pointer_gpu_x: u32,
    last_pointer_gpu_y: u32,
    #[cfg(feature = "utm-slint-input")]
    pointer_down: bool,
    #[cfg(feature = "utm-slint-input")]
    last_drag_x: u32,
    #[cfg(feature = "utm-slint-input")]
    last_drag_y: u32,
}

impl InputService {
    /// Queue a tap or key for the Slint PD and wake it.
    ///
    /// A protected call blocks here while the wallet sync pump owns that PD,
    /// so the button release never arrives and the press is stuck. The focus
    /// page already holds the focus word and the catch-up flag; the ring
    /// starts at the third word and is drained from Slint's own handler.
    #[cfg(feature = "utm-slint-input")]
    fn post_slint_event(&mut self, event: EventRecord) {
        let x = self
            .tablet_x
            .map(|value| tablet_axis_to_pixel(value, DISPLAY_WIDTH))
            .unwrap_or(0);
        let y = self
            .tablet_y
            .map(|value| tablet_axis_to_pixel(value, DISPLAY_HEIGHT))
            .unwrap_or(0);
        unsafe {
            let base = self.ui_focus.as_ptr().cast::<u32>();
            let head = &*base.add(2).cast::<core::sync::atomic::AtomicU32>();
            let tail = &*base.add(3).cast::<core::sync::atomic::AtomicU32>();
            let h = head.load(Ordering::Relaxed);
            let t = tail.load(Ordering::Acquire);
            if h.wrapping_sub(t) >= 224 {
                self.rejected = self.rejected.saturating_add(1);
                return;
            }
            let slot = (h % 224) as usize;
            let record = base.add(4 + slot * 4);
            core::ptr::write_volatile(
                record,
                event.device as u32 | ((event.event_type as u32) << 16),
            );
            core::ptr::write_volatile(record.add(1), event.code as u32);
            core::ptr::write_volatile(record.add(2), event.value);
            core::ptr::write_volatile(record.add(3), x | (y << 16));
            head.store(h.wrapping_add(1), Ordering::Release);
        }
        SLINT_INPUT.notify();
        self.gpu_dirty = true;
    }

    fn route_event(&mut self, event: EventRecord) {
        if !valid_event(event) {
            self.rejected = self.rejected.saturating_add(1);
            if event.device == DEVICE_TABLET && event.event_type == EVENT_KEY {
                debug_println!(
                    "UIINPUT|REJECT code={} val={}",
                    event.code,
                    event.value
                );
            }
            return;
        }
        self.accepted = self.accepted.saturating_add(1);

        if event.device == DEVICE_TABLET && event.event_type == EVENT_ABS {
            match event.code {
                ABS_X => self.tablet_x = Some(event.value),
                ABS_Y => self.tablet_y = Some(event.value),
                _ => {}
            }
            if let (Some(x), Some(y)) = (self.tablet_x, self.tablet_y) {
                let pixel_x = tablet_axis_to_pixel(x, DISPLAY_WIDTH);
                let pixel_y = tablet_axis_to_pixel(y, DISPLAY_HEIGHT);
                if unsafe { self.ui_pointer.as_mut() }.publish(pixel_x, pixel_y) {
                    // Throttle pointer-only redraws: full frames are expensive and
                    // stack up behind typing. Key/focus flushes still pick up the
                    // latest shared pointer coordinates.
                    let dx = pixel_x.abs_diff(self.last_pointer_gpu_x);
                    let dy = pixel_y.abs_diff(self.last_pointer_gpu_y);
                    if dx + dy >= 3 {
                        self.last_pointer_gpu_x = pixel_x;
                        self.last_pointer_gpu_y = pixel_y;
                        self.gpu_dirty = true;
                    }
                }
            }
        }

        #[cfg(feature = "utm-slint-input")]
        {
            if event.device == DEVICE_TABLET
                && (event.event_type == EVENT_ABS || event.event_type == EVENT_SYN)
            {
                // The tablet path drops SYN and keeps only the latest point in
                // each batch. While the button is held, that point is the drag.
                if self.pointer_down && event.event_type == EVENT_ABS {
                    if let (Some(x), Some(y)) = (self.tablet_x, self.tablet_y) {
                        let pixel_x = tablet_axis_to_pixel(x, DISPLAY_WIDTH);
                        let pixel_y = tablet_axis_to_pixel(y, DISPLAY_HEIGHT);
                        if pixel_x != self.last_drag_x || pixel_y != self.last_drag_y {
                            self.last_drag_x = pixel_x;
                            self.last_drag_y = pixel_y;
                            // The cursor alone is not a Slint pointer move.
                            // Preserve this position in the queued event so a
                            // drag can pan content while the button is held.
                            self.post_slint_event(event);
                        }
                    }
                }
                return;
            }
            if (event.device == DEVICE_TABLET
                && event.event_type == EVENT_KEY
                && event.code == BTN_LEFT)
                || (event.device == DEVICE_KEYBOARD && event.event_type == EVENT_KEY)
            {
                // Keep modifier/Enter releases for edge state, while omitting
                // ordinary character releases from long typing bursts.
                let release_needed = input_protocol::slint_key_release_needed(event.code);
                if event.device == DEVICE_KEYBOARD
                    && event.value == 0
                    && !release_needed
                {
                    return;
                }
                self.post_slint_event(event);
                if event.device == DEVICE_TABLET && event.code == BTN_LEFT {
                    self.pointer_down = event.value != 0;
                    if event.value == 0 {
                        self.last_drag_x = u32::MAX;
                        self.last_drag_y = u32::MAX;
                    }
                }
                return;
            }
            if event.event_type == EVENT_SYN {
                return;
            }
        }

        // Tab is a system-level focus shortcut. Consume press, repeat, and
        // release so it cannot be typed into either app's private field.
        if event.device == input_protocol::DEVICE_KEYBOARD
            && event.event_type == input_protocol::EVENT_KEY
            && event.code == KEY_TAB
        {
            if event.value == 1 {
                self.set_focus(next_focus_target(self.focus));
                debug_println!("UIROUTER|FOCUS: {} key=TAB", focus_name(self.focus));
            }
            return;
        }

        // Escape returns from an app to the launcher. Consume all key states
        // so the navigation key can never become app text.
        if event.device == DEVICE_KEYBOARD && event.event_type == EVENT_KEY && event.code == KEY_ESC
        {
            if event.value == 1 && self.focus != FocusTarget::None {
                self.set_focus(FocusTarget::None);
                debug_println!("UIROUTER|NAV: HOME key=ESC");
            }
            return;
        }

        // The home screen's cards open apps. Once inside an app, the top strip
        // provides direct Home/Notes/Contacts navigation.
        if let (Some(x), Some(y)) = (self.tablet_x, self.tablet_y) {
            if self.focus == FocusTarget::None {
                if let Some(focus) = touch_focus_target(event, x, y) {
                    self.set_focus(focus);
                    debug_println!(
                        "UIROUTER|FOCUS: {} touch=({}, {})",
                        focus_name(focus),
                        tablet_axis_to_pixel(x, DISPLAY_WIDTH),
                        tablet_axis_to_pixel(y, DISPLAY_HEIGHT)
                    );
                }
            } else if event.device == DEVICE_TABLET
                && event.event_type == EVENT_KEY
                && event.code == BTN_LEFT
            {
                let pixel_x = tablet_axis_to_pixel(x, DISPLAY_WIDTH);
                let pixel_y = tablet_axis_to_pixel(y, DISPLAY_HEIGHT);
                if let Some(action) = touch_navigation_action(pixel_x, pixel_y) {
                    if event.value == 1 {
                        let focus = match action {
                            NavigationAction::Home => FocusTarget::None,
                            NavigationAction::Open(target) => target,
                        };
                        self.set_focus(focus);
                        debug_println!("UIROUTER|NAV: {} touch", screen_name(focus));
                    }
                    return;
                }
                if let Some(code) = touch_contacts_action(self.focus, pixel_x, pixel_y) {
                    if event.value == 1 {
                        self.dispatch_virtual_key(code);
                        debug_println!("UIROUTER|VKEY: {} code={}", focus_name(self.focus), code);
                    }
                    return;
                }
                let notes_mode = unsafe { self.notes_touch_mode.as_ref().load(Ordering::Acquire) };
                if let Some(code) =
                    touch_notes_list_action(self.focus, notes_mode == 1, pixel_x, pixel_y)
                {
                    if event.value == 1 {
                        self.dispatch_virtual_key(code);
                        debug_println!("UIROUTER|VKEY: NOTES row-code={}", code);
                    }
                    return;
                }
                if let Some(code) = touch_notes_action(self.focus, notes_mode, pixel_x, pixel_y) {
                    if event.value == 1 {
                        self.dispatch_virtual_key(code);
                        debug_println!("UIROUTER|VKEY: NOTES code={}", code);
                    }
                    return;
                }
            }

            if event.device == DEVICE_TABLET
                && event.event_type == EVENT_KEY
                && event.code == BTN_LEFT
                && onscreen_keyboard_area(tablet_axis_to_pixel(y, DISPLAY_HEIGHT))
            {
                if event.value == 1 {
                    let pixel_x = tablet_axis_to_pixel(x, DISPLAY_WIDTH);
                    let pixel_y = tablet_axis_to_pixel(y, DISPLAY_HEIGHT);
                    let code = if self.focus == FocusTarget::Calculator {
                        touch_calculator_action(self.focus, pixel_x, pixel_y)
                    } else if self.focus == FocusTarget::Phone {
                        touch_phone_action(self.focus, pixel_x, pixel_y)
                    } else {
                        onscreen_key_code(pixel_x, pixel_y)
                    };
                    if let Some(code) = code {
                        self.dispatch_virtual_key(code);
                        debug_println!("UIROUTER|VKEY: {} code={}", focus_name(self.focus), code);
                    }
                }
                return;
            }
        }

        // Keep tablet ABS/SYN in-router for the guest cursor. Forwarding every
        // sample (including SYN reports) into Notes burns IPC and drops moves.
        if event.device == DEVICE_TABLET
            && (event.event_type == EVENT_ABS || event.event_type == EVENT_SYN)
        {
            return;
        }
        // Host keyboards also emit SYN_REPORT; apps only act on KEY.
        if event.event_type == EVENT_SYN {
            return;
        }

        let target = self.key_owners.target_for_event(event, self.focus);
        self.dispatch_event(target, event);
    }

    fn set_focus(&mut self, focus: FocusTarget) {
        let previous = self.focus;
        if previous != FocusTarget::None && previous != focus {
            // Flush vault-backed edits before leaving (Notes types without
            // persisting every keystroke). SYN value must stay 0 (wire valid).
            self.dispatch_event(
                previous,
                EventRecord {
                    device: DEVICE_KEYBOARD,
                    event_type: EVENT_SYN,
                    code: SYN_REPORT,
                    reserved: 0,
                    value: 0,
                },
            );
        }
        if focus != FocusTarget::None && focus != previous {
            // Let the app restore its own view before the GPU reads its
            // snapshot. This matters when switching to an app without typing.
            self.dispatch_event(
                focus,
                EventRecord {
                    device: DEVICE_KEYBOARD,
                    event_type: EVENT_SYN,
                    code: SYN_REPORT,
                    reserved: 0,
                    value: 0,
                },
            );
        }
        self.focus = focus;
        unsafe {
            self.ui_focus
                .as_ref()
                .store(focus_value(focus), Ordering::Release)
        };
        self.gpu_dirty = true;
    }

    fn dispatch_virtual_key(&mut self, code: u16) {
        let press = EventRecord {
            device: DEVICE_KEYBOARD,
            event_type: EVENT_KEY,
            code,
            reserved: 0,
            value: 1,
        };
        let target = self.key_owners.target_for_event(press, self.focus);
        self.dispatch_event(target, press);

        let release = EventRecord { value: 0, ..press };
        let target = self.key_owners.target_for_event(release, self.focus);
        self.dispatch_event(target, release);
    }

    fn dispatch_event(&mut self, target: FocusTarget, event: EventRecord) {
        let channel = match target {
            FocusTarget::None => {
                self.unfocused = self.unfocused.saturating_add(1);
                return;
            }
            FocusTarget::Notes => NOTES_INPUT,
            FocusTarget::Contacts => CONTACTS_INPUT,
            FocusTarget::Calculator => CALCULATOR_INPUT,
            FocusTarget::Calendar => CALENDAR_INPUT,
            FocusTarget::Messages => MESSAGES_INPUT,
            FocusTarget::Phone => PHONE_INPUT,
            // Clock and Settings are read-only snapshots; no app endpoint
            // receives their input events.
            FocusTarget::Clock | FocusTarget::Settings => return,
        };

        self.next_sequence = self.next_sequence.saturating_add(1);
        if forward_event(channel, event, self.next_sequence) {
            self.forwarded = self.forwarded.saturating_add(1);
            if event.device == DEVICE_KEYBOARD && event.event_type == EVENT_KEY && event.value != 0
            {
                self.gpu_dirty = true;
            }
        } else {
            self.call_errors = self.call_errors.saturating_add(1);
            debug_println!(
                "UIROUTER|ERROR: {} endpoint rejected input",
                focus_name(target)
            );
        }
    }

    fn flush_gpu(&mut self) {
        if self.gpu_dirty {
            if let (Some(x), Some(y)) = (self.tablet_x, self.tablet_y) {
                self.last_pointer_gpu_x = tablet_axis_to_pixel(x, DISPLAY_WIDTH);
                self.last_pointer_gpu_y = tablet_axis_to_pixel(y, DISPLAY_HEIGHT);
            }
            self.gpu_dirty = false;
            GPU_FOCUS_NOTIFICATION.notify();
        }
        #[cfg(feature = "utm-slint-input")]
        kick_slint_catch_up(self.ui_focus);
    }
}

impl Handler for InputService {
    type Error = Infallible;

    fn notified(&mut self, channels: ChannelSet) -> Result<(), Self::Error> {
        #[cfg(feature = "utm-slint-input")]
        if channels.contains(SLINT_INPUT) {
            // The chat or wallet published a frame without a key or click.
            debug_println!("UIINPUT|SCANOUT");
            self.gpu_dirty = true;
            self.flush_gpu();
        }
        // The virtio driver only runs on an edge. Ask it to drain any taps
        // that arrived while the line was stuck. It runs above us, so the
        // records are in the ring before the next wake; drain here too in
        // case they were already published.
        #[cfg(feature = "utm-slint-input")]
        INPUT_NOTIFICATION.notify();
        let ring_pending = {
            let ring = unsafe { self.ring.as_ref() };
            ring.head.load(Ordering::Acquire) != ring.tail.load(Ordering::Relaxed)
        };
        if !channels.contains(INPUT_NOTIFICATION) && !ring_pending {
            if channels.contains(GPU_FOCUS_NOTIFICATION) {
                // gpu_client pulses after each Slint scanout — advance one
                // wallet-boot phase / sync poll without a tablet tap.
                #[cfg(feature = "utm-slint-input")]
                {
                    debug_println!("UIINPUT|POST_SCANOUT: notify slint");
                    SLINT_INPUT.notify();
                }
                return Ok(());
            }
            #[cfg(feature = "utm-slint-input")]
            if channels.contains(SLINT_INPUT) {
                return Ok(());
            }
            debug_println!("UIINPUT|ERROR: unexpected notification");
            return Ok(());
        }

        let ring = unsafe { self.ring.as_ref() };
        let head = ring.head.load(Ordering::Acquire);
        let mut tail = ring.tail.load(Ordering::Relaxed);
        let pending = head.wrapping_sub(tail);
        if pending > EVENT_CAPACITY {
            self.rejected = self.rejected.saturating_add(pending);
            ring.tail.store(head, Ordering::Release);
            debug_println!("UIINPUT|ERROR: corrupt ring distance={}", pending);
            return Ok(());
        }

        // Coalesce tablet ABS in this batch: keep KEY/BTN order, but only the
        // latest X/Y matter for the guest cursor.
        let mut latest_abs_x: Option<EventRecord> = None;
        let mut latest_abs_y: Option<EventRecord> = None;
        let mut coalesced = 0u32;
        for _ in 0..pending {
            let slot = (tail & (EVENT_CAPACITY - 1)) as usize;
            // The producer publishes head with release ordering after writing
            // the record; this acquire load makes the slot contents visible.
            let event = unsafe { ptr::read_volatile(ring.events[slot].get()) };
            tail = tail.wrapping_add(1);
            if event.device == DEVICE_TABLET && event.event_type == EVENT_ABS {
                match event.code {
                    ABS_X => latest_abs_x = Some(event),
                    ABS_Y => latest_abs_y = Some(event),
                    _ => self.route_event(event),
                }
                coalesced = coalesced.saturating_add(1);
                continue;
            }
            if event.device == DEVICE_TABLET && event.event_type == EVENT_SYN {
                // SYN only flushes the coalesced point; skip per-sample SYN.
                continue;
            }
            if let Some(abs) = latest_abs_x.take() {
                self.route_event(abs);
            }
            if let Some(abs) = latest_abs_y.take() {
                self.route_event(abs);
            }
            self.route_event(event);
        }
        if let Some(abs) = latest_abs_x.take() {
            self.route_event(abs);
        }
        if let Some(abs) = latest_abs_y.take() {
            self.route_event(abs);
        }

        ring.tail.store(tail, Ordering::Release);
        let dropped = ring.dropped.load(Ordering::Acquire);
        let newly_dropped = dropped.wrapping_sub(self.seen_dropped);
        self.seen_dropped = dropped;
        // One GPU redraw per batch (pointer + text), not per sample/key.
        self.flush_gpu();
        // Serial is slow on UTM; only shout when the ring is losing events.
        if newly_dropped != 0 {
            debug_println!(
                "UIROUTER|BATCH: accepted={} forwarded={} unfocused={} rejected={} call_errors={} dropped={} coalesced={}",
                self.accepted,
                self.forwarded,
                self.unfocused,
                self.rejected,
                self.call_errors,
                newly_dropped,
                coalesced
            );
        }
        Ok(())
    }

    fn protected(
        &mut self,
        _channel: Channel,
        _request: MessageInfo,
    ) -> Result<MessageInfo, Self::Error> {
        // No application or general-purpose service can select its own focus.
        Ok(MessageInfo::new(0, 0))
    }
}

fn forward_event(channel: Channel, event: EventRecord, sequence: MessageRegisterValue) -> bool {
    let header = ((event.device as MessageRegisterValue) << 32)
        | ((event.event_type as MessageRegisterValue) << 16)
        | event.code as MessageRegisterValue;
    set_mr(0, header);
    set_mr(1, event.value as MessageRegisterValue);
    set_mr(2, sequence);
    let reply = channel.pp_call(MessageInfo::new(REQUEST_ROUTED_EVENT, 3));
    reply.label() == REPLY_ROUTED_EVENT_OK && reply.count() == 0
}

const fn focus_name(focus: FocusTarget) -> &'static str {
    match focus {
        FocusTarget::None => "none",
        FocusTarget::Notes => "NOTES",
        FocusTarget::Contacts => "CONTACTS",
        FocusTarget::Calculator => "CALCULATOR",
        FocusTarget::Clock => "CLOCK",
        FocusTarget::Calendar => "CALENDAR",
        FocusTarget::Messages => "MESSAGES",
        FocusTarget::Settings => "SETTINGS",
        FocusTarget::Phone => "PHONE",
    }
}

const fn screen_name(focus: FocusTarget) -> &'static str {
    match focus {
        FocusTarget::None => "HOME",
        other => focus_name(other),
    }
}

const _: () = assert!(core::mem::size_of::<UnsafeCell<input_protocol::EventRecord>>() == 12);
const _: () = assert!(core::mem::size_of::<EventRing>() == 3088);
const _: () = assert!(core::mem::align_of::<EventRing>() == 4);
const _: () = assert!(BTN_LEFT == 272 && DEVICE_TABLET == 1 && EVENT_ABS == 3);
