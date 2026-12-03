//! The pad, the ledger and the circle record in the Baochip's own memory.
//!
//! A Dabao has no flash chip and no file system. What an app may keep is the chip's
//! application key slots: 1536 slots of 32 bytes in the on-chip RRAM, 48 KiB in all, read
//! and written through the Xous keystore service. RRAM rewrites a slot in place, with no
//! erase step, so `PadStore::erase` of a spent range writes zeros over it, reading and
//! writing back the slots at its two edges.
//!
//! The pad never leaves the chip that does the arithmetic on it: there is no bus to a
//! memory part, which is what V2 is for. On a board in developer mode that protects
//! nothing, since any developer image may read the slots.
//!
//! The regions, in slots (bytes are slots times 32):
//!
//! | Region | First slot | Slots | Bytes | Contents |
//! |---|---|---|---|---|
//! | (kept free) | 0 | 128 | 4096 | the slots Baochip's own demo app uses |
//! | pad | 128 | 512 | 16384 | the circle's pad, spent bytes written to zero |
//! | circle | 640 | 128 | 4096 | the circle's record, `CAH3` |
//! | ledger | 768 | 128 | 4096 | 256 spent-range records of 16 bytes |
//! | panic | 896 | 16 | 512 | the last panic's message, shown at the next boot |
//! | scratch | 912 | 1 | 32 | written and read back by the self-test |

use cahoots_badge::board::record_body_len;
use cahoots_badge::Circle;
use cahoots_hal::ledger::RecordStore;
use cahoots_hal::{EraseError, PadStore, StoreError};
use keystore::Keystore;
use std::rc::Rc;

pub const SLOT: u32 = 32;

/// A run of slots.
#[derive(Clone, Copy)]
pub struct Region {
    pub first: u32,
    pub slots: u32,
}

impl Region {
    pub const fn bytes(&self) -> u32 {
        self.slots * SLOT
    }
}

pub const PAD: Region = Region { first: 128, slots: 512 };
pub const CIRCLE: Region = Region { first: 640, slots: 128 };
pub const LEDGER: Region = Region { first: 768, slots: 128 };
pub const PANIC: Region = Region { first: 896, slots: 16 };
pub const SCRATCH: Region = Region { first: 912, slots: 1 };

/// The keystore's application slots, by byte offset within a region.
pub struct Slots {
    ks: Keystore,
}

pub type SharedSlots = Rc<Slots>;

pub fn open(xns: &xous_names::XousNames) -> SharedSlots {
    Rc::new(Slots { ks: Keystore::new(xns) })
}

impl Slots {
    fn read_slot(&self, index: u32) -> Result<[u8; 32], ()> {
        self.ks.read_app_key(index as usize).map_err(|_| ())
    }

    fn write_slot(&self, index: u32, data: &[u8; 32]) -> Result<(), ()> {
        self.ks.write_app_key(index as usize, data).map_err(|_| ())
    }

    /// Read `out.len()` bytes at byte `off` of region `r`.
    pub fn read(&self, r: Region, off: u32, out: &mut [u8]) -> Result<(), ()> {
        let end = off.checked_add(out.len() as u32).ok_or(())?;
        if end > r.bytes() {
            return Err(());
        }
        let mut pos = off;
        while pos < end {
            let slot = self.read_slot(r.first + pos / SLOT)?;
            let from = (pos % SLOT) as usize;
            let n = ((end - pos) as usize).min(SLOT as usize - from);
            let at = (pos - off) as usize;
            out[at..at + n].copy_from_slice(&slot[from..from + n]);
            pos += n as u32;
        }
        Ok(())
    }

    /// Write `data` at byte `off` of region `r`. A slot only partly covered is read first
    /// and written back whole.
    pub fn write(&self, r: Region, off: u32, data: &[u8]) -> Result<(), ()> {
        let end = off.checked_add(data.len() as u32).ok_or(())?;
        if end > r.bytes() {
            return Err(());
        }
        let mut pos = off;
        while pos < end {
            let index = r.first + pos / SLOT;
            let from = (pos % SLOT) as usize;
            let n = ((end - pos) as usize).min(SLOT as usize - from);
            let at = (pos - off) as usize;
            let mut slot = if n == SLOT as usize { [0u8; 32] } else { self.read_slot(index)? };
            slot[from..from + n].copy_from_slice(&data[at..at + n]);
            self.write_slot(index, &slot)?;
            pos += n as u32;
        }
        Ok(())
    }

    /// Write zeros over `len` bytes at byte `off` of region `r`.
    pub fn zero(&self, r: Region, off: u32, len: u32) -> Result<(), ()> {
        let zeros = [0u8; 256];
        let mut pos = off;
        let end = off.checked_add(len).ok_or(())?;
        while pos < end {
            let n = ((end - pos) as usize).min(zeros.len());
            self.write(r, pos, &zeros[..n])?;
            pos += n as u32;
        }
        Ok(())
    }
}

/// The pad region as a `PadStore`.
pub struct SlotPad {
    slots: SharedSlots,
    len: u32,
}

impl SlotPad {
    /// Write a new pad over the region, and zero what is left of the region after it.
    pub fn write(slots: SharedSlots, pad: &[u8]) -> Result<Self, ()> {
        let len = u32::try_from(pad.len()).map_err(|_| ())?;
        if len > PAD.bytes() {
            return Err(());
        }
        slots.write(PAD, 0, pad)?;
        slots.zero(PAD, len, PAD.bytes() - len)?;
        // Read it back: a pad that did not land is no pad.
        let mut back = [0u8; 256];
        let mut pos = 0u32;
        while pos < len {
            let n = ((len - pos) as usize).min(back.len());
            slots.read(PAD, pos, &mut back[..n])?;
            if back[..n] != pad[pos as usize..pos as usize + n] {
                back.fill(0);
                return Err(());
            }
            pos += n as u32;
        }
        back.fill(0);
        Ok(SlotPad { slots, len })
    }

    pub fn open(slots: SharedSlots, len: u32) -> Result<Self, ()> {
        if len > PAD.bytes() {
            return Err(());
        }
        Ok(SlotPad { slots, len })
    }
}

impl PadStore for SlotPad {
    fn len(&self) -> u32 {
        self.len
    }

    fn read(&self, off: u32, buf: &mut [u8]) {
        // The trait has no error path: a failed read leaves zeros, which the pad treats as
        // spent bytes and never as key material.
        if self.slots.read(PAD, off, buf).is_err() {
            buf.fill(0);
        }
    }

    fn erase(&mut self, off: u32, len: u32) -> Result<(), EraseError> {
        let end = off.checked_add(len).ok_or(EraseError::OutOfRange)?;
        if end > self.len {
            return Err(EraseError::OutOfRange);
        }
        self.slots.zero(PAD, off, len).map_err(|()| EraseError::VerifyFailed)
    }

    /// RRAM rewrites one 32-byte slot at a time.
    fn erase_unit(&self) -> u32 {
        SLOT
    }
}

/// The ledger region as a `RecordStore`.
pub struct SlotRecords {
    slots: SharedSlots,
}

impl SlotRecords {
    pub fn open(slots: SharedSlots) -> Self {
        SlotRecords { slots }
    }

    /// Clear the region, then open it.
    pub fn fresh(slots: SharedSlots) -> Result<Self, ()> {
        slots.zero(LEDGER, 0, LEDGER.bytes())?;
        Ok(SlotRecords { slots })
    }
}

impl RecordStore for SlotRecords {
    fn capacity(&self) -> u32 {
        LEDGER.bytes()
    }

    fn read(&self, off: u32, buf: &mut [u8]) {
        // A failed read is all ones: neither blank nor a record, so the ledger stops there
        // and counts it torn, and never reads it as "nothing spent".
        if self.slots.read(LEDGER, off, buf).is_err() {
            buf.fill(0xFF);
        }
    }

    fn write(&mut self, off: u32, data: &[u8]) -> Result<(), StoreError> {
        let end = off.checked_add(data.len() as u32).ok_or(StoreError::OutOfRange)?;
        if end > LEDGER.bytes() {
            return Err(StoreError::OutOfRange);
        }
        self.slots.write(LEDGER, off, data).map_err(|()| StoreError::WriteFailed)
    }
}

/// The circle record, if the region holds one that decodes.
pub fn load_circle(slots: &Slots) -> Option<Circle> {
    let mut head = [0u8; 6];
    slots.read(CIRCLE, 0, &mut head).ok()?;
    let len = record_body_len(&head)?;
    let mut bytes = zeroize_vec(6 + len);
    slots.read(CIRCLE, 0, &mut bytes).ok()?;
    let c = Circle::decode_record(&bytes);
    bytes.fill(0);
    c
}

fn zeroize_vec(len: usize) -> Vec<u8> {
    vec![0u8; len]
}

/// Store the circle record, replacing the last.
pub fn save_circle(slots: &Slots, c: &Circle) -> Result<(), ()> {
    let record = c.encode_record().ok_or(())?;
    if record.len() as u32 > CIRCLE.bytes() {
        return Err(());
    }
    slots.write(CIRCLE, 0, &record)
}

/// Forget the circle: the record first, then `pad_len` bytes of pad, then the ledger.
pub fn wipe(slots: &Slots, pad_len: u32) -> Result<(), ()> {
    slots.zero(CIRCLE, 0, CIRCLE.bytes())?;
    slots.zero(PAD, 0, pad_len.min(PAD.bytes()))?;
    slots.zero(LEDGER, 0, LEDGER.bytes())
}

/// Forget the circle from any thread, on a connection of its own. For the bench.
#[cfg(feature = "bench")]
pub fn wipe_all() -> Result<(), ()> {
    let xns = xous_names::XousNames::new().map_err(|_| ())?;
    wipe(&Slots { ks: Keystore::new(&xns) }, PAD.bytes())
}

const PANIC_MAGIC: &[u8; 4] = b"PNC1";

/// Remember a panic's message for the next boot. Called from the panic hook, on whatever
/// thread panicked, so it opens its own connection to the keystore.
pub fn save_panic(msg: &[u8]) {
    let Ok(xns) = xous_names::XousNames::new() else { return };
    let slots = Slots { ks: Keystore::new(&xns) };
    let n = msg.len().min(PANIC.bytes() as usize - 6);
    let mut rec = Vec::with_capacity(6 + n);
    rec.extend_from_slice(PANIC_MAGIC);
    rec.extend_from_slice(&(n as u16).to_le_bytes());
    rec.extend_from_slice(&msg[..n]);
    let _ = slots.write(PANIC, 0, &rec);
}

/// The last panic's message, if one is stored, and clear it.
pub fn take_panic(slots: &Slots) -> Option<String> {
    let mut head = [0u8; 6];
    slots.read(PANIC, 0, &mut head).ok()?;
    if &head[..4] != PANIC_MAGIC {
        return None;
    }
    let n = usize::from(u16::from_le_bytes([head[4], head[5]])).min(PANIC.bytes() as usize - 6);
    let mut msg = vec![0u8; n];
    slots.read(PANIC, 6, &mut msg).ok()?;
    let _ = slots.zero(PANIC, 0, 32);
    Some(String::from_utf8_lossy(&msg).into_owned())
}

/// Write a pattern to the scratch slot, read it back, then zero it.
pub fn selftest(slots: &Slots) -> Result<(), &'static str> {
    let pat: Vec<u8> = (0..32u8).map(|i| i.wrapping_mul(7) ^ 0xA5).collect();
    slots.write(SCRATCH, 0, &pat).map_err(|()| "write")?;
    let mut back = [0u8; 32];
    slots.read(SCRATCH, 0, &mut back).map_err(|()| "read")?;
    if back[..] != pat[..] {
        return Err("pattern read back wrong");
    }
    slots.write(SCRATCH, 5, &[0u8; 9]).map_err(|()| "zero")?;
    slots.read(SCRATCH, 0, &mut back).map_err(|()| "read")?;
    if back[4] != pat[4] || back[5..14].iter().any(|&b| b != 0) || back[14] != pat[14] {
        return Err("zeroing read back wrong");
    }
    slots.zero(SCRATCH, 0, 32).map_err(|()| "zero")?;
    Ok(())
}
