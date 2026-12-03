//! Cahoots badge firmware for the Baochip-1x on a Dabao board, as a Xous app.
//!
//! The badge's behaviour is `cahoots-badge`, the same code the simulator, the Nano and the
//! Pico run; this crate is the board under it ([`board::DabaoBoard`]) and the setup here.
//! See the README for the wiring, the build and the flashing steps.

#[macro_use]
mod link;
mod board;
mod buttons;
mod display;
mod entropy;
mod pins;
mod store;

use bao1x_api::{IoSetup, IoxDir, IoxEnable, IoxFunction, IoxHal};
use board::DabaoBoard;
use buttons::{Button, Buttons};
use cahoots_badge::{screens, Badge, Board as _};
use cahoots_hal::health::{HealthTests, Tested};
use cahoots_hal::Display as _;
use std::rc::Rc;
use std::time::{Duration, Instant};

/// The post-quantum sealing in the ceremony wants well over 100 KiB of stack, so the badge
/// runs on a thread of its own with room for it.
const BADGE_STACK: usize = 512 * 1024;

fn main() -> ! {
    log_server::init_wait().unwrap();
    log::set_max_level(log::LevelFilter::Info);
    log::info!("cahoots-dabao PID is {}", xous::process::id());

    // Let the reader thread run while the badge's thread is busy.
    bao1x_hal_service::Hal::new().set_preemption(true);

    std::panic::set_hook(Box::new(|info| {
        let msg = format!("PANIC: {info}");
        log::error!("{msg}");
        store::save_panic(msg.as_bytes());
        link::emergency_log(&msg);
    }));

    std::thread::Builder::new()
        .name("badge".into())
        .stack_size(BADGE_STACK)
        .spawn(badge)
        .expect("badge thread");

    // Park this thread: nobody holds this server's id, so the wait never returns.
    let parked = xous::create_server().unwrap();
    loop {
        let _ = xous::receive_message(parked);
    }
}

fn badge() {
    // Give the USB service time to come up before the first message to it.
    std::thread::sleep(Duration::from_millis(500));
    link::init();
    let xns = xous_names::XousNames::new().unwrap();

    // A bench build can be sent to the bootloader from the laptop, which leaves the
    // bootloader set to wait at every start. This turns the wait off again, so a board
    // unplugged and plugged back in starts the badge.
    #[cfg(feature = "bench")]
    {
        let ks = keystore::Keystore::new(&xns);
        if ks.bootwait(None).unwrap_or(false) {
            let _ = ks.bootwait(Some(false));
        }
    }

    #[cfg(feature = "bench")]
    log!("cahoots dabao {} on a Baochip-1x, BENCH BUILD", env!("CARGO_PKG_VERSION"));
    #[cfg(not(feature = "bench"))]
    log!("cahoots dabao {} on a Baochip-1x", env!("CARGO_PKG_VERSION"));

    let iox = Rc::new(IoxHal::new());
    let per_hz = bao1x_hal_service::ClockManager::new().get_per();
    log!("peripheral clock {per_hz} Hz, starting the e-paper");
    let screen = display::Epd::new(iox.clone(), per_hz).expect("e-paper");
    log!("e-paper up");

    for pad in [pins::BUTTON_A, pins::BUTTON_B] {
        iox.setup_pin(
            pad.0,
            pad.1,
            Some(IoxDir::Input),
            Some(IoxFunction::Gpio),
            Some(IoxEnable::Enable),
            Some(IoxEnable::Enable),
            None,
            None,
        );
    }
    let buttons = Buttons::new(
        Button::new(iox.clone(), pins::BUTTON_A),
        Button::new(iox.clone(), pins::BUTTON_B),
    );

    let entropy = Tested::new(entropy::Hw, HealthTests::for_min_entropy(6));
    let mut badge = Badge::new(DabaoBoard {
        screen,
        buttons,
        entropy,
        slots: store::open(&xns),
        started: Instant::now(),
    });
    badge.boot();
    loop {
        if badge.circle().is_none() {
            if let Err(e) = badge.run_once() {
                log!("{e}");
                let screen = screens::status(&[&e]);
                badge.board().note_screen(&screen.lines, screen.secret);
                badge.board().display().draw(&screen.frame);
                badge.board().delay_ms(1500);
            }
        } else {
            badge.idle_step();
        }
    }
}
