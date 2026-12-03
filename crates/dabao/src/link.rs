//! The link to the laptop: the Baochip's USB serial port as a `Link`.
//!
//! Xous owns the USB hardware in its own service, and this module talks to it by message.
//! A reader thread waits for bytes and queues them; the badge's thread sends. As on the
//! other boards, `peer_present` is "a frame byte arrived in the last two seconds" (the host
//! sends a `Ping` frame twice a second), and log lines travel on the same port as `Log`
//! frames ahead of other traffic.
//!
//! One thing differs. Bytes handed to the Xous USB service while no program on the laptop
//! has the port open do not all arrive later: the laptop gets the stream from somewhere in
//! the middle, torn. So this board writes nothing until it has heard from the laptop in
//! the last [`HEARD_FOR`], and keeps log lines until then as whole frames, the oldest
//! dropped first. A program that only wants the log sends a zero byte twice a second,
//! which is "I am listening" and not a pile below.
//!
//! The Dabao has no second link yet. Its header carries one UART, on PB13 and PB14, and
//! Xous uses it as the system console.

use cahoots_core::frame::{encode, Frame};
use cahoots_hal::pile::KIND_LOG;
use cahoots_hal::Link;
use std::collections::VecDeque;
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, Instant};
use usb_bao1x::UsbHid;

pub const PRESENT_FOR: Duration = Duration::from_secs(2);
/// How long after the laptop's last byte this board still writes to it.
const HEARD_FOR: Duration = Duration::from_millis(1200);
const OUT_CAP: usize = 64 * 1024;
/// The most handed to the USB service at a time, and the pause after it. A write that fills
/// a whole 512-byte USB packet did not reach the laptop on the bench (xous-core 31fbe230),
/// while shorter ones did, so every write is a short packet and is given time to leave.
const SEND_MAX: usize = 256;
const SEND_GAP: Duration = Duration::from_millis(2);

struct Port {
    usb: UsbHid,
    rx: VecDeque<u8>,
    pending: VecDeque<u8>,
    logs: VecDeque<Vec<u8>>,
    last_rx: Option<Instant>,
    /// When the laptop last sent anything at all, a listener's zero bytes included.
    last_heard: Option<Instant>,
    seq: u32,
    dropped: u32,
    /// Bytes taken from the laptop and bytes the USB service accepted, since boot.
    rx_total: u64,
    tx_total: u64,
    #[cfg(feature = "bench")]
    presses: VecDeque<cahoots_badge::Press>,
    #[cfg(feature = "bench")]
    scan: Vec<u8>,
}

static PORT: OnceLock<Mutex<Port>> = OnceLock::new();

/// Connect to the USB service and start the reader thread.
pub fn init() {
    let port = Port {
        usb: UsbHid::new(),
        rx: VecDeque::new(),
        pending: VecDeque::new(),
        logs: VecDeque::new(),
        last_rx: None,
        last_heard: None,
        rx_total: 0,
        tx_total: 0,
        seq: 0,
        dropped: 0,
        #[cfg(feature = "bench")]
        presses: VecDeque::new(),
        #[cfg(feature = "bench")]
        scan: Vec::new(),
    };
    if PORT.set(Mutex::new(port)).is_err() {
        return;
    }
    std::thread::spawn(|| {
        // The wait holds a message in the USB service until bytes arrive, so it has a
        // connection of its own and the badge's sends never queue behind it.
        let usb = UsbHid::new();
        #[cfg(feature = "bench")]
        let mut test = LinkTest::default();
        loop {
            let bytes = usb.serial_wait_binary();
            if bytes.is_empty() {
                continue;
            }
            #[cfg(feature = "bench")]
            if bench_bootloader(&bytes) || bench_wipe(&bytes) || test.take(&bytes) {
                continue;
            }
            // A run of zero bytes is a listener saying it is there: it is not a frame, and
            // it is not a pile below.
            let listener_only = bytes.iter().all(|&b| b == 0);
            with(|p| {
                p.last_heard = Some(Instant::now());
                if listener_only {
                    return;
                }
                p.last_rx = Some(Instant::now());
                p.rx_total += bytes.len() as u64;
                #[cfg(feature = "bench")]
                p.bench_scan(&bytes);
                p.rx.extend(bytes.iter());
            });
        }
    });
    // Log lines queued while no host was listening, or by a thread that then stopped, leave
    // the board from here: the badge's own waits are not the only pump.
    std::thread::spawn(|| {
        #[cfg(feature = "bench")]
        let (mut said, mut tick) = ((0u64, 0u64), 0u32);
        loop {
            std::thread::sleep(Duration::from_millis(200));
            pump();
            // A bench build says how much has crossed the link whenever that has changed,
            // and how much the badge has not read yet.
            #[cfg(feature = "bench")]
            {
                tick += 1;
                if tick % 25 == 0 {
                    let now = with(|p| (p.rx_total, p.tx_total, p.rx.len())).unwrap_or((0, 0, 0));
                    if (now.0, now.1 / 4096) != (said.0, said.1 / 4096) {
                        said = (now.0, now.1);
                        log_line(format!("link: {} bytes in, {} out, {} unread", now.0, now.1, now.2));
                    }
                }
            }
        }
    });
}

fn with<R>(f: impl FnOnce(&mut Port) -> R) -> Option<R> {
    let port = PORT.get()?;
    // A thread that panicked while it held the port poisons it; the bytes are still good.
    let mut guard = port.lock().unwrap_or_else(|e| e.into_inner());
    Some(f(&mut guard))
}

impl Port {
    /// True while a program on the laptop is reading: only then is anything written.
    fn heard(&self) -> bool {
        self.last_heard.map(|t| t.elapsed() < HEARD_FOR).unwrap_or(false)
    }

    /// Keep the waiting log lines under the cap, dropping the oldest whole.
    fn cap_logs(&mut self) {
        let mut total: usize = self.logs.iter().map(Vec::len).sum();
        while total > OUT_CAP {
            match self.logs.pop_front() {
                Some(l) => {
                    total -= l.len();
                    self.dropped = self.dropped.wrapping_add(1);
                }
                None => break,
            }
        }
    }

    fn queue_logs(&mut self) {
        if !self.heard() {
            self.cap_logs();
            return;
        }
        while let Some(l) = self.logs.pop_front() {
            self.pending.extend(l);
        }
    }

    fn push_out(&mut self) {
        if !self.heard() {
            // Nobody is reading. What is left of a frame cut short goes too: its start
            // went to a program that has since closed the port.
            self.pending.clear();
            return;
        }
        while !self.pending.is_empty() {
            let (front, _) = self.pending.as_slices();
            let n = front.len().min(SEND_MAX);
            match self.usb.serial_send(&front[..n]) {
                Ok(sent) if sent > 0 => {
                    self.pending.drain(..sent);
                    self.tx_total += sent as u64;
                    std::thread::sleep(SEND_GAP);
                    if sent < n {
                        break;
                    }
                }
                // Nothing taken: the service's buffer is full.
                _ => break,
            }
        }
    }

    fn present(&self) -> bool {
        self.last_rx.map(|t| t.elapsed() < PRESENT_FOR).unwrap_or(false)
    }

    /// Watch the byte stream for `Press` frames. The pile and the ceremony skip frame kinds
    /// they do not know, so the same bytes also go to them unchanged.
    #[cfg(feature = "bench")]
    fn bench_scan(&mut self, bytes: &[u8]) {
        use cahoots_badge::Press;
        use cahoots_core::frame::{decode_max, FrameError};
        use cahoots_hal::pile::KIND_PRESS;
        self.scan.extend_from_slice(bytes);
        let mut i = 0;
        let mut keep_from = None;
        while i < self.scan.len() {
            if self.scan[i] != KIND_PRESS {
                i += 1;
                continue;
            }
            match decode_max(&self.scan[i..], 16) {
                Ok((f, used)) => {
                    let press = match f.payload.first() {
                        Some(0) => Some(Press::Left),
                        Some(1) => Some(Press::Right),
                        Some(2) => Some(Press::Both),
                        _ => None,
                    };
                    if let Some(p) = press {
                        self.presses.push_back(p);
                    }
                    keep_from = None;
                    i += used;
                }
                Err(FrameError::Incomplete) => {
                    keep_from.get_or_insert(i);
                    i += 1;
                }
                Err(FrameError::Crc) => i += 1,
            }
        }
        match keep_from {
            Some(k) => {
                self.scan.drain(..k);
            }
            None => self.scan.clear(),
        }
    }
}

/// The line that sends a bench build back to its bootloader, so the laptop can flash the
/// board with nobody at the buttons.
#[cfg(feature = "bench")]
const BOOTLOADER_LINE: &[u8] = b"cahoots-dabao:bootloader\n";

/// If `bytes` holds the bootloader line: tell the bootloader to wait at the next start, and
/// restart the chip. The app turns the wait off again when it next runs (see `main`).
#[cfg(feature = "bench")]
fn bench_bootloader(bytes: &[u8]) -> bool {
    if !bytes.windows(BOOTLOADER_LINE.len()).any(|w| w == BOOTLOADER_LINE) {
        return false;
    }
    log::info!("bench: the laptop asked for the bootloader");
    let Ok(xns) = xous_names::XousNames::new() else { return true };
    let ks = keystore::Keystore::new(&xns);
    let _ = ks.bootwait(Some(true));
    if let Ok(sr) = susres::Susres::new_without_hook(&xns) {
        let _ = sr.reboot(true);
    }
    true
}

/// The byte the link test expects at position `i`, in both directions.
#[cfg(feature = "bench")]
fn pattern(i: usize) -> u8 {
    (i as u8).wrapping_mul(31) ^ (i >> 8) as u8
}

/// The bench's link test. `cahoots-dabao:tx <n>\n` makes the board send `n` pattern bytes.
/// `cahoots-dabao:rx <n>\n` makes it check the next `n` bytes against the pattern and log
/// what it found once they are all in, or when a `cahoots-dabao:rx?\n` asks.
#[cfg(feature = "bench")]
#[derive(Default)]
struct LinkTest {
    want: usize,
    got: usize,
    bad: usize,
    first_bad: Option<usize>,
    chunks: usize,
    active: bool,
}

#[cfg(feature = "bench")]
impl LinkTest {
    fn report(&mut self) {
        log_line(format!(
            "linktest rx: {} of {} bytes in {} pieces, {} wrong, first wrong at {:?}",
            self.got, self.want, self.chunks, self.bad, self.first_bad
        ));
        *self = LinkTest::default();
    }

    /// True if `bytes` belonged to the test and must not reach the badge.
    fn take(&mut self, bytes: &[u8]) -> bool {
        let text = core::str::from_utf8(bytes).unwrap_or("");
        if text.starts_with("cahoots-dabao:rx?") {
            self.report();
            return true;
        }
        if let Some(n) = text.strip_prefix("cahoots-dabao:tx ") {
            let n: usize = n.trim().parse().unwrap_or(0);
            with(|p| {
                p.last_heard = Some(Instant::now());
                p.pending.extend((0..n).map(pattern));
                p.push_out();
            });
            return true;
        }
        if let Some(n) = text.strip_prefix("cahoots-dabao:rx ") {
            *self = LinkTest { want: n.trim().parse().unwrap_or(0), active: true, ..Default::default() };
            return true;
        }
        if !self.active {
            return false;
        }
        self.chunks += 1;
        for &b in bytes {
            if b != pattern(self.got) {
                self.bad += 1;
                self.first_bad.get_or_insert(self.got);
            }
            self.got += 1;
        }
        if self.got >= self.want {
            self.report();
        }
        true
    }
}

/// The line that makes a bench build forget its circle and start again, so a ceremony can
/// be run twice with nobody at the buttons.
#[cfg(feature = "bench")]
const WIPE_LINE: &[u8] = b"cahoots-dabao:wipe\n";

/// If `bytes` holds the wipe line: zero the record, the pad and the ledger, and restart.
#[cfg(feature = "bench")]
fn bench_wipe(bytes: &[u8]) -> bool {
    if !bytes.windows(WIPE_LINE.len()).any(|w| w == WIPE_LINE) {
        return false;
    }
    let done = crate::store::wipe_all().is_ok();
    log::info!("bench: the laptop asked for a wipe, done: {done}");
    if let Ok(xns) = xous_names::XousNames::new() {
        if let Ok(sr) = susres::Susres::new_without_hook(&xns) {
            let _ = sr.reboot(true);
        }
    }
    true
}

/// A press the laptop sent (bench builds only), consumed.
#[cfg(feature = "bench")]
pub fn bench_press() -> Option<cahoots_badge::Press> {
    with(|p| p.presses.pop_front()).flatten()
}

/// Queue one log line as a `Log` frame, and copy it to the Xous console.
pub fn log_line(s: String) {
    log::info!("{s}");
    with(|p| {
        let f = Frame { kind: KIND_LOG, seq: p.seq, payload: s.as_bytes() };
        p.seq = p.seq.wrapping_add(1);
        p.logs.push_back(encode(&f));
        p.queue_logs();
        p.push_out();
    });
}

#[macro_export]
macro_rules! log {
    ($($t:tt)*) => {
        $crate::link::log_line(format!($($t)*))
    };
}

/// Push queued bytes toward the laptop. The badge's waits call this, so log lines leave the
/// board even when nothing else touches the port.
pub fn pump() {
    with(|p| {
        p.queue_logs();
        p.push_out();
    });
}

/// A handle to the USB port as a touch link.
pub struct UsbLink;

impl Link for UsbLink {
    fn send(&mut self, frame: &[u8]) {
        with(|p| {
            p.queue_logs();
            if p.heard() {
                p.pending.extend(frame);
            }
            p.push_out();
        });
    }

    fn recv(&mut self, buf: &mut [u8]) -> usize {
        with(|p| {
            p.queue_logs();
            p.push_out();
            let n = buf.len().min(p.rx.len());
            for (slot, b) in buf.iter_mut().zip(p.rx.drain(..n)) {
                *slot = b;
            }
            n
        })
        .unwrap_or(0)
    }

    fn peer_present(&self) -> bool {
        with(|p| p.present()).unwrap_or(false)
    }

    fn flush(&mut self) -> bool {
        with(|p| {
            p.queue_logs();
            p.push_out();
            p.pending.is_empty() || !p.present()
        })
        .unwrap_or(true)
    }
}

/// A connector with nothing plugged in.
pub struct Absent;

impl Link for Absent {
    fn send(&mut self, _frame: &[u8]) {}
    fn recv(&mut self, _buf: &mut [u8]) -> usize {
        0
    }
    fn peer_present(&self) -> bool {
        false
    }
}

/// From the panic hook: one last `Log` frame, if the port is not held by the thread that
/// panicked.
pub fn emergency_log(msg: &str) {
    let Some(port) = PORT.get() else { return };
    let Ok(mut p) = port.try_lock() else { return };
    let f = Frame { kind: KIND_LOG, seq: u32::MAX, payload: msg.as_bytes() };
    p.pending.extend(encode(&f));
    p.push_out();
}
