//! The 1.54" e-paper as the badge's `Display`, on the Baochip's SPI master 2.
//!
//! The panel driver is `epd-waveshare`, as on the other boards. Under it are three small
//! adapters to `embedded-hal`: the chip's SPI master (which drives CS itself), plain pins
//! through the Xous HAL service, and a delay.
//!
//! A panel that is not wired must not hang the badge. The driver waits on BUSY with no
//! limit, so the BUSY pin here gives up after [`BUSY_LIMIT`] of unbroken "busy", says so in
//! the log, and reads idle for the rest of the boot. The badge then runs with no screen,
//! which is how it runs on a bare Dabao.

use crate::pins::{self, Pad};
use bao1x_api::{
    IoSetup, IoxDir, IoxDriveStrength, IoxEnable, IoxFunction, IoxHal, IoxValue, PeriphId,
    SpimChannel,
};
use bao1x_hal::udma::{Spim, SpimClkPha, SpimClkPol, SpimCs};
use cahoots_hal::{Display, Frame};
use core::convert::Infallible;
use embedded_hal::delay::DelayNs;
use embedded_hal::digital::{ErrorType as PinError, InputPin, OutputPin};
use embedded_hal::spi::{ErrorType as SpiError, Operation, SpiDevice};
use epd_waveshare::epd1in54_v2::Epd1in54;
use epd_waveshare::prelude::*;
use std::rc::Rc;
use std::time::{Duration, Instant};

/// A full refresh takes about two seconds. BUSY high for this long is no panel.
const BUSY_LIMIT: Duration = Duration::from_secs(8);

/// The chip's SPI master as an `embedded-hal` device. Each write is one transfer with CS
/// low around it, which is how the panel driver sends a command and then its data.
pub struct Bus {
    spim: Spim,
}

impl SpiError for Bus {
    type Error = Infallible;
}

impl SpiDevice for Bus {
    fn transaction(&mut self, ops: &mut [Operation<'_, u8>]) -> Result<(), Infallible> {
        for op in ops {
            match op {
                Operation::Write(bytes) if !bytes.is_empty() => {
                    self.spim.tx_data_async(bytes, true, false);
                    self.spim.tx_data_await(true);
                }
                Operation::DelayNs(ns) => std::thread::sleep(Duration::from_nanos(u64::from(*ns))),
                // The panel is write-only: nothing here reads.
                _ => {}
            }
        }
        Ok(())
    }
}

/// A plain output.
pub struct Out {
    iox: Rc<IoxHal>,
    pad: Pad,
}

impl PinError for Out {
    type Error = Infallible;
}

impl OutputPin for Out {
    fn set_low(&mut self) -> Result<(), Infallible> {
        self.iox.set_gpio_pin_value(self.pad.0, self.pad.1, IoxValue::Low);
        Ok(())
    }
    fn set_high(&mut self) -> Result<(), Infallible> {
        self.iox.set_gpio_pin_value(self.pad.0, self.pad.1, IoxValue::High);
        Ok(())
    }
}

/// The panel's BUSY line, which gives up on a panel that never goes idle.
pub struct Busy {
    iox: Rc<IoxHal>,
    pad: Pad,
    since: Option<Instant>,
    gave_up: bool,
}

impl Busy {
    fn busy(&mut self) -> bool {
        if self.gave_up {
            return false;
        }
        if self.iox.get_gpio_pin_value(self.pad.0, self.pad.1) == IoxValue::Low {
            self.since = None;
            return false;
        }
        let since = *self.since.get_or_insert_with(Instant::now);
        if since.elapsed() > BUSY_LIMIT {
            self.gave_up = true;
            log!("e-paper: BUSY never dropped, so no panel is wired; running without a screen");
            return false;
        }
        true
    }
}

impl PinError for Busy {
    type Error = Infallible;
}

impl InputPin for Busy {
    fn is_high(&mut self) -> Result<bool, Infallible> {
        Ok(self.busy())
    }
    fn is_low(&mut self) -> Result<bool, Infallible> {
        Ok(!self.busy())
    }
}

/// A delay on the Xous timer.
#[derive(Clone, Copy)]
pub struct Wait;

impl DelayNs for Wait {
    fn delay_ns(&mut self, ns: u32) {
        std::thread::sleep(Duration::from_nanos(u64::from(ns)));
    }
}

type Panel = Epd1in54<Bus, Busy, Out, Out, Wait>;

pub struct Epd {
    spi: Bus,
    epd: Panel,
    /// The image in the panel's own layout: the same rows of 25 bytes, most significant bit
    /// first, as a `Frame`, but a set bit is white.
    buf: [u8; 5000],
    delay: Wait,
}

fn output(iox: &IoxHal, pad: Pad, function: IoxFunction) {
    iox.setup_pin(
        pad.0,
        pad.1,
        Some(IoxDir::Output),
        Some(function),
        None,
        None,
        Some(IoxEnable::Enable),
        Some(IoxDriveStrength::Drive2mA),
    );
}

impl Epd {
    /// Set up the pins and the SPI master, and start the panel. `per_hz` is the chip's
    /// peripheral clock.
    pub fn new(iox: Rc<IoxHal>, per_hz: u32) -> Result<Self, &'static str> {
        output(&iox, pins::EPD_CLK, IoxFunction::AF2);
        output(&iox, pins::EPD_DIN, IoxFunction::AF2);
        output(&iox, pins::EPD_CS, IoxFunction::AF2);
        output(&iox, pins::EPD_DC, IoxFunction::Gpio);
        output(&iox, pins::EPD_RST, IoxFunction::Gpio);
        iox.set_gpio_pin_value(pins::EPD_RST.0, pins::EPD_RST.1, IoxValue::High);
        iox.setup_pin(
            pins::EPD_BUSY.0,
            pins::EPD_BUSY.1,
            Some(IoxDir::Input),
            Some(IoxFunction::Gpio),
            Some(IoxEnable::Enable),
            Some(IoxEnable::Disable),
            None,
            None,
        );

        let channel = SpimChannel::Channel2;
        bao1x_hal_service::UdmaGlobal::new().udma_clock_config(PeriphId::from(channel), true);
        // Safety: the SPI master's clock was ungated on the line above, and the handle lives
        // as long as the badge does, so it is never unmapped while in use.
        let spim = unsafe {
            Spim::new(
                channel,
                pins::EPD_HZ,
                per_hz,
                SpimClkPol::LeadingEdgeRise,
                SpimClkPha::CaptureOnLeading,
                SpimCs::Cs0,
                3,
                2,
                None,
                // One whole image in a transfer, and room for the driver's lookup tables.
                5120,
                0,
                None,
                None,
            )
        }
        .ok_or("no memory for the SPI buffer")?;

        let mut spi = Bus { spim };
        let busy = Busy { iox: iox.clone(), pad: pins::EPD_BUSY, since: None, gave_up: false };
        let dc = Out { iox: iox.clone(), pad: pins::EPD_DC };
        let rst = Out { iox, pad: pins::EPD_RST };
        let mut delay = Wait;
        let epd = Epd1in54::new(&mut spi, busy, dc, rst, &mut delay, None)
            .map_err(|_| "the panel did not start")?;
        Ok(Epd { spi, epd, buf: [0xFF; 5000], delay })
    }

    fn full(&mut self) {
        // The panel keeps two images, the one to show and the previous one. Clearing both
        // first leaves the previous image blank, so every refresh is a full one and the
        // screen only shows what the badge drew. (See the Nano's driver for the long form.)
        let _ = self.epd.clear_frame(&mut self.spi, &mut self.delay);
        let _ = self.epd.set_lut(&mut self.spi, &mut self.delay, Some(RefreshLut::Full));
        let _ = self.epd.update_frame(&mut self.spi, &self.buf, &mut self.delay);
        let _ = self.epd.display_frame(&mut self.spi, &mut self.delay);
    }
}

impl Display for Epd {
    /// The frame's pixels map one to one onto the panel's; only the bit polarity is
    /// opposite, so each byte is inverted.
    fn draw(&mut self, frame: &Frame) {
        for (out, &b) in self.buf.iter_mut().zip(frame.bits.iter()) {
            *out = !b;
        }
        self.full();
    }
}
