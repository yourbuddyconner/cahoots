//! The pin map: which Baochip pad does what, with the Dabao header pin it comes out on.
//!
//! The Dabao breaks out ports PB and PC only. The e-paper sits on the chip's SPI master 2
//! (bank B, alternate function 2), the two buttons on plain inputs, and PB11/PB12 are left
//! for an I2C NFC part. PB13/PB14 belong to the Xous console and to the bootloader, and
//! PC13 is toggled by the bootloader before USB starts, so nothing of ours is on them.

use bao1x_api::IoxPort;

/// One pad: its port and its bit in the port.
#[derive(Clone, Copy)]
pub struct Pad(pub IoxPort, pub u8);

/// e-paper CLK: `SPIM_CLK_B[2]`, header pin 14.
pub const EPD_CLK: Pad = Pad(IoxPort::PC, 0);
/// e-paper DIN: `SPIM_SD0_B[2]` (MOSI), header pin 12.
pub const EPD_DIN: Pad = Pad(IoxPort::PC, 1);
/// e-paper CS: `SPIM_CSN0_B[2]`, header pin 10.
pub const EPD_CS: Pad = Pad(IoxPort::PC, 3);
/// e-paper DC, a plain output, header pin 11. (The pad is SPI 2's MISO, which a write-only
/// panel does not use.)
pub const EPD_DC: Pad = Pad(IoxPort::PC, 2);
/// e-paper RST, a plain output, header pin 9.
pub const EPD_RST: Pad = Pad(IoxPort::PC, 7);
/// e-paper BUSY, a plain input, header pin 7.
pub const EPD_BUSY: Pad = Pad(IoxPort::PC, 8);

/// Button A (left), to ground, on the chip's pull-up. Header pin 34.
pub const BUTTON_A: Pad = Pad(IoxPort::PB, 4);
/// Button B (right), to ground, on the chip's pull-up. Header pin 35.
pub const BUTTON_B: Pad = Pad(IoxPort::PB, 5);

/// The e-paper's SPI clock. The module's level shifter on jumper wires drops a fast stream.
pub const EPD_HZ: u32 = 1_000_000;
