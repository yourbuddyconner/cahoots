//! The Baochip's ring-oscillator random source, through the Xous kernel.
//!
//! Xous keeps a pool fed by the chip's hardware source and hands 128 bits of it to any
//! process that asks for a fresh server id. Every byte here comes from that call, and none
//! from a software generator stretching a seed, so a pad is as many bits of the pool as it
//! is long. The kernel conditions the pool before handing it out: the health tests in
//! `cahoots_hal::health::Tested` see conditioned bytes, and catch a stuck source and not a
//! weak one. The raw source's estimate is M5 work.

use cahoots_hal::{Entropy, HealthError};

pub struct Hw;

impl Entropy for Hw {
    fn fill(&mut self, buf: &mut [u8]) -> Result<(), HealthError> {
        for chunk in buf.chunks_mut(16) {
            let words = xous::create_server_id()
                .map_err(|_| HealthError::SourceUnavailable)?
                .to_array();
            let mut bytes = [0u8; 16];
            for (b, w) in bytes.chunks_mut(4).zip(words) {
                b.copy_from_slice(&w.to_le_bytes());
            }
            chunk.copy_from_slice(&bytes[..chunk.len()]);
        }
        Ok(())
    }
}
