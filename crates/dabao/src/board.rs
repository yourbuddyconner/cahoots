//! [`DabaoBoard`]: the Dabao as a `cahoots_badge::Board`. The badge's behaviour lives in
//! `cahoots-badge`; this is the e-paper, the two buttons, the chip's random source, the
//! chip's own memory and the USB link under it.
//!
//! The board holds one circle: the chip gives an app 48 KiB, and one 16 KiB pad with its
//! record and ledger is what fits with room to spare.

use crate::buttons::Buttons;
use crate::display::Epd;
use crate::entropy;
use crate::link::{self, Absent, UsbLink};
use crate::store::{self, SharedSlots, SlotPad, SlotRecords};
use cahoots_badge::{screens, Board, BoardError, Circle, Press};
use cahoots_core::circle_id::CircleId;
use cahoots_hal::health::Tested;
use cahoots_hal::{Display, Link};
use std::time::{Duration, Instant};

/// This board's proposal for a circle, used only if it is the bottom of the pile.
const NAME: &str = "dabao";
const PAD_LEN: u32 = 16 * 1024;

pub struct DabaoBoard {
    pub screen: Epd,
    pub buttons: Buttons,
    pub entropy: Tested<entropy::Hw>,
    pub slots: SharedSlots,
    pub started: Instant,
}

impl Board for DabaoBoard {
    type Entropy = Tested<entropy::Hw>;
    type Pad = SlotPad;
    type Records = SlotRecords;
    type Display = Epd;
    type Link = Box<dyn Link>;

    fn entropy(&mut self) -> &mut Self::Entropy {
        &mut self.entropy
    }

    fn display(&mut self) -> &mut Epd {
        &mut self.screen
    }

    fn press(&mut self) -> Press {
        #[cfg(feature = "bench")]
        if let Some(p) = link::bench_press() {
            log!("bench: the laptop pressed {p:?}");
            return p;
        }
        self.buttons.press()
    }

    fn screen_drawn(&mut self) {
        // A press made while this page was drawing was made against the page before it:
        // drop what is queued and take nothing until both buttons have been up.
        self.buttons.clear();
        self.buttons.wait_release();
        #[cfg(feature = "bench")]
        log!("drawn");
    }

    fn a_down(&self) -> bool {
        self.buttons.a.is_down()
    }

    fn delay_ms(&mut self, ms: u32) {
        // Every state of the badge waits here, so this is where queued log lines leave the
        // board even when nothing else touches the USB link.
        link::pump();
        std::thread::sleep(Duration::from_millis(u64::from(ms)));
    }

    /// The USB port below and nothing above. Both are unit handles, so every call returns
    /// usable links to the same two connectors.
    fn links(&mut self) -> (Box<dyn Link>, Box<dyn Link>) {
        (Box::new(UsbLink), Box::new(Absent))
    }

    fn load_circle(&self) -> Option<Circle> {
        store::load_circle(&self.slots)
    }

    fn save_circle(&mut self, c: &Circle) -> Result<(), BoardError> {
        store::save_circle(&self.slots, c).map_err(|()| BoardError::Storage)
    }

    fn forget(&mut self, _circle: &CircleId, pad_len: u32) -> Result<(), BoardError> {
        store::wipe(&self.slots, pad_len).map_err(|()| BoardError::Storage)
    }

    fn write_pad(&mut self, _circle: &CircleId, pad: &[u8]) -> Result<SlotPad, BoardError> {
        SlotPad::write(self.slots.clone(), pad).map_err(|()| BoardError::Storage)
    }

    fn open_pad(&mut self, _circle: &CircleId, len: u32) -> Result<SlotPad, BoardError> {
        SlotPad::open(self.slots.clone(), len).map_err(|()| BoardError::Storage)
    }

    fn records(&mut self, _circle: &CircleId, fresh: bool) -> Result<SlotRecords, BoardError> {
        if fresh {
            SlotRecords::fresh(self.slots.clone()).map_err(|()| BoardError::Storage)
        } else {
            Ok(SlotRecords::open(self.slots.clone()))
        }
    }

    fn proposal(&self) -> (String, u32) {
        (NAME.into(), PAD_LEN)
    }

    /// Tier 1. The pad is in the chip's own memory, but this is a board in developer mode:
    /// anyone holding it can load an image that reads the slots. The tier a locked Baochip
    /// badge can claim is M5's question.
    fn tier(&self) -> u8 {
        1
    }

    /// The memory line and the buttons line. The badge adds the TRNG and circle lines.
    fn selftest(&mut self) -> Vec<String> {
        if let Some(msg) = store::take_panic(&self.slots) {
            // Keep the file name and line, drop the directory. The screen wraps the rest.
            let msg = msg.replace("PANIC: panicked at ", "");
            let compact: String = msg
                .split('\n')
                .map(|l| l.rsplit('/').next().unwrap_or(l).trim())
                .filter(|l| !l.is_empty())
                .collect::<Vec<_>>()
                .join(" ");
            log!("last boot panicked: {compact}");
            let screen = screens::panic(&compact);
            self.note_screen(&screen.lines, screen.secret);
            self.screen.draw(&screen.frame);
            // Shown until Both, or for ten seconds on a board with no buttons wired.
            let shown = Instant::now();
            while self.press() != Press::Both && shown.elapsed() < Duration::from_secs(10) {
                link::pump();
                std::thread::sleep(Duration::from_millis(10));
            }
            // The badge reads A after this returns to decide on the wipe, so the Both that
            // dismissed this screen must be over first.
            let waited = Instant::now();
            while (self.buttons.a.is_down() || self.buttons.b.is_down())
                && waited.elapsed() < Duration::from_secs(10)
            {
                std::thread::sleep(Duration::from_millis(10));
            }
        }
        let memory = match store::selftest(&self.slots) {
            Ok(()) => "rram: write, read back, zero ok".into(),
            Err(s) => format!("rram: FAILED {s}"),
        };
        let state = |down: bool| if down { "held" } else { "up" };
        let buttons = format!(
            "buttons: A {}  B {}",
            state(self.buttons.a.is_down()),
            state(self.buttons.b.is_down())
        );
        // Nothing pressed during the self-test carries into the badge's first screen.
        self.buttons.clear();
        vec![memory, buttons]
    }

    fn log(&mut self, line: &str) {
        log!("{line}");
    }

    /// The screen's text goes to the log as one line, which is what the laptop's bench driver
    /// reads, and how a board with no panel is followed. A key screen is never copied.
    fn note_screen(&mut self, lines: &[String], secret: bool) {
        if secret {
            return;
        }
        log!("screen: {}", lines.join(" | "));
    }

    fn uptime_secs(&self) -> u64 {
        self.started.elapsed().as_secs()
    }
}
