---
title: The first badge, soldered by hand
date: 2026-12-03
author: Conner Swann
role: Building Cahoots
tags: Building in public, Hardware
about: A badge built from three bought modules on a perfboard now pairs with a phone by tap. Building it by hand showed which steps are too hard to ask of anyone else, and a review caught faults in two board designs before either was paid for.
audience: People who want to build a badge, and anyone who has ordered a circuit board and regretted it.
learn:
- What is on the hand-built badge and what it does today
- Why the secure element loses its power while a phone taps
- Which faults a review found in the first board before it was ordered
- Why there is now a board made only of holes
- What gets ordered next
description: A badge built from three bought modules on a perfboard now pairs with a phone by tap. Building it by hand showed which steps are too hard to ask of anyone else.
---

The last post ended with a promise to write about the board, the constraints and the mistakes. This is the first of those. There is a badge on my desk that I soldered together, and it pairs with my phone when I tap them together.

<figure>
<img src="/blog/img/perfboard-front.jpg" alt="A green perfboard with a small e-paper screen on four standoffs. The screen reads: paired with Mini Me, hold the phone again." width="1200" height="1600" class="narrow">
<figcaption>The badge after my phone, which is named Mini Me, paired with it by tap.</figcaption>
</figure>

## What is on it

The badge is three modules you can buy, on a perfboard. A Raspberry Pi Pico 2 runs the firmware. A Waveshare 1.54" e-paper module is the screen. A MikroE Click board holds the secure element, an NXP SE051, with its NFC antenna. Around them are two buttons, two resistors and one transistor.

<figure>
<img src="/blog/img/perfboard-open.jpg" alt="The perfboard with the screen lifted away, showing a Raspberry Pi Pico 2 soldered along the top and two push buttons below it." width="1200" height="1600" class="narrow">
<figcaption>Under the screen: the Pico 2 and the two buttons.</figcaption>
</figure>

It does what the firmware does on the bench. It joins a circle with a laptop or a browser standing in for the other badges, and it keeps the circle in the chip. A phone pairs with it by tap, and after that one tap brings the phone every key its chats are waiting for.

## The mistakes so far

I wired it wrong the first time. The firmware now has a pin test that says which pin follows which, because I needed one to find the fault.

The tap did not work at first either. The secure element answers a phone only when the phone's field is what starts it. If the badge is already powering the chip, the phone gets nothing. The fix is the transistor: the badge cuts the chip's power for two minutes when you open the window for a tap.

<figure>
<img src="/blog/img/perfboard-back.jpg" alt="The back of the perfboard: the Click board with its square antenna, two small switches, and a bundle of jumper wires." width="1200" height="1600" class="narrow">
<figcaption>The back: the Click board and its antenna, and more wire than I would ask anyone else to solder.</figcaption>
</figure>

The first board I drew, V1, has never been ordered. A review against the parts' datasheets found faults that the automatic checks pass. The screen's connector faced away from the screen. The USB socket sat inside the board's edge with the case's opening in the opposite wall. Each would have meant ordering the board again, which takes about three weeks.

## A board made of holes

The perfboard took a lot of wire. I do not want the next person to do that, so there is now a second board. It carries the same three modules and has nothing on it but holes and labels. The factory makes the bare board, and you solder the parts on with an iron. Five of them cost about $73 delivered.

That board got the same review before I paid for it, and the review found that the two halves of the magnetic connector, the part that lets badges stack, would not have touched. I had copied a height from V1 without checking it against the maker's drawing.

The chip I want in the finished badge is the Baochip-1x. Its first evaluation board arrived in November, and the firmware has run a ceremony on it.

## What comes next

The board of holes gets ordered first. Two of them stacked will tell me whether badges that snap together by magnet feel the way I hope. V1 gets its faults fixed and one more review, and then it gets ordered too. The next post will say what arrived and what was wrong with it.
