//! Two tactile switches to ground on the chip's pull-ups: A is left, B is right, and both
//! together are the chord. The logic is the Pico's; only the pin read differs, a message to
//! the Xous HAL service.

use crate::pins::Pad;
use bao1x_api::{IoxHal, IoxValue};
use cahoots_badge::Press;
use std::collections::VecDeque;
use std::rc::Rc;
use std::time::{Duration, Instant};

const DEBOUNCE: Duration = Duration::from_millis(30);
/// How long a single press waits for the other button before it counts as a single press.
const CHORD: Duration = Duration::from_millis(80);

pub struct Button {
    iox: Rc<IoxHal>,
    pad: Pad,
    /// The accepted state: true while the switch counts as closed.
    down: bool,
    /// What the pin has read since `candidate_since`, if it differs from `down`.
    candidate: Option<bool>,
    candidate_since: Instant,
}

impl Button {
    pub fn new(iox: Rc<IoxHal>, pad: Pad) -> Self {
        let mut b = Button {
            iox,
            pad,
            down: false,
            candidate: None,
            candidate_since: Instant::now(),
        };
        b.down = b.is_down();
        b
    }

    /// True while the switch reads closed.
    pub fn is_down(&self) -> bool {
        self.iox.get_gpio_pin_value(self.pad.0, self.pad.1) == IoxValue::Low
    }

    /// On the press edge, once per press: when the press was first seen. A new state is
    /// accepted only after the pin has read it for `DEBOUNCE` without interruption.
    fn pressed(&mut self) -> Option<Instant> {
        let now = self.is_down();
        if now == self.down {
            self.candidate = None;
            return None;
        }
        match self.candidate {
            Some(c) if c == now => {
                if self.candidate_since.elapsed() > DEBOUNCE {
                    self.down = now;
                    self.candidate = None;
                    return now.then_some(self.candidate_since);
                }
                None
            }
            _ => {
                self.candidate = Some(now);
                self.candidate_since = Instant::now();
                None
            }
        }
    }

    /// When a press now being debounced was first seen, if one is.
    fn press_seen_since(&self) -> Option<Instant> {
        (!self.down && self.candidate == Some(true)).then_some(self.candidate_since)
    }
}

/// The time between two instants, whichever comes first.
fn gap(x: Instant, y: Instant) -> Duration {
    if x > y {
        x - y
    } else {
        y - x
    }
}

pub struct Buttons {
    pub a: Button,
    pub b: Button,
    /// A single press held back for the chord window, and when it was first seen.
    pending: Option<(Press, Instant)>,
    /// Gestures decided but not yet returned.
    ready: VecDeque<Press>,
    /// False until both buttons have been up at once since the last [`Buttons::wait_release`].
    released: bool,
}

impl Buttons {
    pub fn new(a: Button, b: Button) -> Self {
        Buttons {
            a,
            b,
            pending: None,
            ready: VecDeque::new(),
            released: true,
        }
    }

    /// Take no gesture until both buttons have been up at once.
    pub fn wait_release(&mut self) {
        self.released = false;
    }

    /// Drop every gesture decided or held back so far.
    pub fn clear(&mut self) {
        self.pending = None;
        self.ready.clear();
    }

    /// The next gesture, consumed, or `Press::None`. Each press is timed from when it was
    /// first seen; a debounced press of one button is held back for `CHORD`, and if the
    /// other button's press was first seen within that window the two are one `Both`.
    pub fn press(&mut self) -> Press {
        let mut a = self.a.pressed();
        let mut b = self.b.pressed();
        if !self.released {
            if self.a.is_down() || self.b.is_down() {
                self.pending = None;
                self.ready.clear();
                return Press::None;
            }
            self.released = true;
        }
        if let Some((side, start)) = self.pending {
            let left = side == Press::Left;
            let (mine, other) = if left {
                (&mut a, &mut b)
            } else {
                (&mut b, &mut a)
            };
            if let Some(o) = *other {
                if gap(o, start) <= CHORD {
                    // The chord: both presses are used up.
                    self.pending = None;
                    *mine = None;
                    *other = None;
                    self.ready.push_back(Press::Both);
                } else {
                    // Too late for a chord: the held press stands alone, and the other
                    // starts its own window below.
                    self.pending = None;
                    self.ready.push_back(side);
                }
            } else if mine.is_some() {
                // The same button again: the held press stands alone.
                self.pending = None;
                self.ready.push_back(side);
            } else if start.elapsed() > CHORD {
                let other_btn = if left { &self.b } else { &self.a };
                let other_coming = other_btn
                    .press_seen_since()
                    .is_some_and(|o| gap(o, start) <= CHORD);
                if !other_coming {
                    self.pending = None;
                    self.ready.push_back(side);
                }
            }
        }
        match (a, b) {
            (Some(x), Some(y)) if gap(x, y) <= CHORD => self.ready.push_back(Press::Both),
            (Some(x), Some(y)) => {
                // Both became stable in this poll but started too far apart: the earlier
                // one's window is over, the later one starts its own.
                let (first, second, later) = if x < y {
                    (Press::Left, Press::Right, y)
                } else {
                    (Press::Right, Press::Left, x)
                };
                self.ready.push_back(first);
                self.pending = Some((second, later));
            }
            (Some(x), None) => self.pending = Some((Press::Left, x)),
            (None, Some(y)) => self.pending = Some((Press::Right, y)),
            (None, None) => {}
        }
        self.ready.pop_front().unwrap_or(Press::None)
    }
}
