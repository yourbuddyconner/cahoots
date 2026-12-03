---
title: The First Badge
date: 2026-12-03
author: Conner Swann
role: Building Cahoots
tags: Dev log, Hardware, iOS
about: Since the October post, I've built a perfboard badge for IIW, paired it with the iPhone app, and revised two board designs. Here's what worked, what went wrong, and what still needs checking.
audience: People following the build, and anyone who wants to make a badge.
learn:
- What I took to IIW and what people said
- What the iPhone app does today
- Why pairing by tap needed a transistor
- What is holding up the board orders
- What I'm building next
cover: badge
description: I built a badge to take to IIW. Getting it to pair with my phone took wiring fixes, a transistor, and a change to when the app asks for Face ID.
---

Since the [October post](/blog/privacy-hardware-needs-a-renaissance/), I've built a badge on perfboard and taken it to the Internet Identity Workshop (IIW). I wanted something I could put in people's hands. There's an iPhone app now, too, and I've paired the two by tap.

<figure>
<img src="/blog/img/perfboard-front.jpg" alt="A green perfboard badge with an e-paper screen on four standoffs. The screen reads: paired with Mini Me, hold the phone again." width="1200" height="1600" class="narrow">
<figcaption>The badge paired with my phone, Mini Me.</figcaption>
</figure>

I got good feedback at IIW, especially about timing: this is a good time to be building it. In the conversations I had, people were interested in post-quantum security, but few treated it as urgent. I've written about the recent [NSA advisory](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/) and Anthropic news in [a separate post](/blog/privacy-beyond-public-keys/).

## The iPhone app

I uploaded Cahoots to TestFlight at the end of October. Two phones can make a circle through the relay, or use codes on their screens with no network. Each circle has a group chat, and any member can reset the chat keys for everyone. Channels let the owner publish to people outside the circle. I've run circle creation, chat and channels between two real phones.

The app keeps the phone's signing key for each circle in the Secure Enclave, behind Face ID. It can also pair with a badge and use the circles the badge holds. Getting that tap to work took some hardware changes and a few tries at the app flow.

I also added something for browser demos: plug a badge into USB and it can join a circle hosted by the browser tab. There's nothing to install. I'm using Chrome for this because the connection uses Web Serial.

## Soldering the badge

The perfboard build uses three modules:

- A Raspberry Pi Pico 2 runs the firmware.
- A Waveshare 1.54" e-paper module is the screen.
- A MikroE Click board holds the NXP SE051 secure element and its NFC antenna.

I added two buttons, a transistor and a few resistors.

<figure>
<img src="/blog/img/perfboard-open.jpg" alt="The badge with its screen lifted away, showing a Raspberry Pi Pico 2 along the top and two push buttons below it." width="1200" height="1600" class="narrow">
<figcaption>The Pico 2 and buttons sit under the screen.</figcaption>
</figure>

The wiring is two diagrams. The first is the screen and the buttons:

<figure>
<img src="/docs/diagrams/pico2-wiring.svg" alt="Wiring diagram: the e-paper module's eight wires go to pins 21 to 27, 36 and 38 of the Pico 2, and the two buttons to pins 19 and 20 with ground on pin 18." width="960" height="500">
<figcaption>The screen takes eight wires and each button takes two.</figcaption>
</figure>

The second is the secure element, with the transistor in its power:

<figure>
<img src="/docs/diagrams/pico2-chip.svg" alt="Wiring diagram: the SE051 Click board's SDA, SCL, EN and GND go to pins 11, 12, 4 and 13 of the Pico 2. Its 3.3 V comes through an S8550 transistor whose base goes through 1 kΩ to pin 5." width="960" height="520">
<figcaption>The Click board gets its 3.3 V through the transistor, which the Pico switches from pin 5.</figcaption>
</figure>

Here's the order I built it in:

1. I ran the Pico 2 and the screen on a breadboard first, wired as in the first diagram, until the firmware finished a ceremony there.
2. I soldered the Pico flat along the top of the perfboard and put the two buttons below it.
3. The screen sits over the Pico on four standoffs. Its cable plugs onto a row of header pins on the back.
4. The Click board hangs off the back on jumper wires. The transistor goes in its 3.3 V line. The 1 kΩ on the transistor's base is three 330 Ω resistors in series.
5. I flashed the firmware and ran the self-test.

It didn't work when I finished soldering. With a meter and a pin test I added to the firmware, I found four faults:

- I'd tied one Pico pin to the Click board's ground.
- The Click board's own ground wasn't connected.
- I'd crossed the two I2C wires.
- The solder joint on the Click board's 3.3 V pin was cold.

<figure>
<img src="/blog/img/perfboard-back.jpg" alt="The back of the perfboard, with the Click board's square antenna, two small switches and jumper wires." width="1200" height="1600" class="narrow">
<figcaption>The Click board and its antenna sit on the back of the badge.</figcaption>
</figure>

## Getting the tap to work

Pairing uses NFC, with button presses on the badge to approve it. The first problem was getting the chip to answer the phone at all.

The SE051 chooses its interface when it powers up. When the badge supplies power, the chip uses the wired connection and stays there until power is removed. I counted 308 restarts with a phone on the antenna. It never answered the phone.

That's why there's a transistor. The badge cuts power to the chip so the phone's NFC field can power it instead. Pressing the left button opens a two-minute window for a tap.

There was also a switch on the Click board holding the chip's enable pin high. The firmware couldn't control that pin until I moved the switch.

Then the first real tap failed because Face ID appeared in the middle of it. I moved Face ID ahead of the NFC session. On November 1, a real phone paired with the bench badge by tap.

After pairing, the app asked for another tap for each set of chat keys it needed. I've changed that to one tap for all the waiting keys. The updated flow has run against the real chip from a laptop using the app's pairing code; the new Card screen still needs a test on a phone.

## Where the boards stand

### The kit board

I don't want to ask someone else to repeat all that perfboard wiring. I've drawn a board for the same three modules, with through-hole parts you can solder by hand. The December 1 quote was about $73 delivered for five bare boards. The modules and other parts are extra.

A review caught a mistake in the magnetic connector height: the two halves wouldn't have touched. I'd copied a height from the other board without checking the maker's drawing. Before ordering, I still need to lay the real modules on a full-size printout and check the fit.

### V1

V1 has the small parts mounted directly on the board. I haven't ordered it either. A datasheet review found the screen connector facing away from the screen, and the USB socket on the opposite side from its opening in the case.

I've fixed those in the files. The fixes still need checking with a real panel and a printed case before I pay for boards. I still need to measure whether the coin cell can run a ceremony and tune the antenna.

### Dabao

The first Dabao board arrived on November 16. It uses the Baochip-1x, which I want for the later badge. The firmware completed a three-badge ceremony in about 20 seconds, with a laptop standing in for the other two badges. It kept the circle through a restart.

I haven't wired its screen or buttons yet, and there's no link to a second board. It's running in developer mode, so anyone holding it can load code that reads what it stores.

## Next

- Test the new Card screen's tap on a phone.
- Check the kit board against the parts, order it, and build two to try stacking them on magnets.
- Check V1 with a real panel and printed case, fix anything that doesn't fit, and review it again before ordering.
- Wire a screen and buttons to the Dabao.

The code and board files are on [GitHub](https://github.com/yourbuddyconner/cahoots).
