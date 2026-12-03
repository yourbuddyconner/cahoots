---
title: What the NSA and Anthropic announcements mean, and what Cahoots will do
date: 2026-12-03
author: Conner Swann
role: Building Cahoots
tags: Cryptography, Post-quantum
about: Nothing in use broke last week. What changed is how sure anyone can be about the maths under our encryption, old and new. The sensible response is to stop depending on any single hard problem, and this is how Cahoots plans to do that.
audience: People who saw the headlines and want to know what they mean, and builders deciding what to change.
learn:
- What Anthropic published and what the NSA asked for
- What "bits of security" measures
- Why a quantum computer halves some encryption and destroys other kinds
- When a quantum computer that can do this might exist
- Which parts of Cahoots depend on which maths
- What we plan to change in the app and the badge
description: Nothing in use broke last week. What changed is how sure anyone can be about the maths under our encryption, old and new, and the sensible response is to stop depending on any single hard problem.
---

Nothing in use broke last week. I want to say that first, because the headlines did not.

On November 30 Anthropic published four papers about a kind of mathematics called lattices. On December 2 the NSA told the people who run national security systems to move to post-quantum cryptography now. This post is my attempt to say what happened in plain terms, and then what I plan to do about it in Cahoots.

## What was announced

**Anthropic.** Most encryption that protects a connection today rests on two maths problems, factoring and elliptic curves. A large enough quantum computer solves both. The replacements, standardized by NIST in 2024 as ML-KEM and ML-DSA, rest on a different problem, about lattices, that quantum computers are not known to solve.

Anthropic's Claude found a quantum algorithm that makes progress on that lattice problem. By Anthropic's own account it is nowhere near practical: at the sizes the standards use it needs far more than 2^1000 operations, a number with no physical meaning. They found no improvement for ordinary computers. They still call the two standards among the strongest available. They also say the result lowers their long-term confidence in this family of lattices. [Tenable's summary](https://www.tenable.com/blog/anthropics-lattice-cryptography-papers-what-they-mean-for-post-quantum-security) is the clearest I have read.

**The NSA.** Two days later the NSA published an advisory, [Immediate Actions to Push Toward Post-Quantum](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/). It cites findings that AI companies disclosed privately and does not say what they are. A joint statement with CISA and the White House said the findings "do not present an immediate and widespread threat".

So the public finding is about the new maths, and the instruction is to hurry toward the new maths. Both can be right. The old maths has a known end date and the new maths has a new doubt. What I take from it is that a machine found something people had not found in twenty years of looking, and nobody knows what it finds next.

## What "bits of security" means

A scheme has 128 bits of security if the best known attack takes about 2^128 steps. Every bit you lose halves the attacker's work.

| Bits | What it takes |
|---|---|
| 64 | Within reach of a large, well-funded effort today |
| 80 | Out of reach, but nobody builds on it any more |
| 128 | The normal target. Not reachable with any computer anyone can describe |

The number is a statement about the best attack anyone has published. It only ever goes down, each time someone finds a better attack.

Here is a thought experiment. Bitcoin's curve, secp256k1, has about 128 bits of security against ordinary computers. Suppose a new attack cut that to 64. No key would break that afternoon. But every wallet whose public key is visible would become a prize worth a data center, and the people holding those coins would have to move them before someone built the data center. That is what losing bits means: the lock is the same, and the price of breaking it has dropped into someone's budget.

## What a quantum computer does

It does two different things, and they get mixed up.

- **To symmetric encryption and hashes** (AES, ChaCha20, SHA-256) it halves the bits. A 256-bit key keeps 128 bits. You fix this by using bigger keys, and most systems already do.
- **To RSA and elliptic curves** it does something much worse. Shor's algorithm solves the underlying problem directly. The bits go from 128 to roughly none.

RSA, the NIST curve P-256 and Bitcoin's secp256k1 are all in the second group. Their histories are very different. The NSA supplied P-256's constants in 1997 with no explanation, and in October [Anthropic showed](https://www.anthropic.com/research/ecdsa-curve-origins) they came from a random number generator seeded with the clock, which makes a planted weakness much less likely. secp256k1 has almost no constants to argue about. RSA has none: you make your own primes. None of that history matters to a quantum computer. All three fall the same way.

## When

Nobody knows. These are the facts I would reason from:

- No machine today can break a real key.
- In 2025 Craig Gidney of Google estimated that breaking RSA-2048 needs fewer than a million noisy qubits running for under a week. His 2019 estimate was twenty million.
- A 2025 survey of experts put the chance of such a machine within ten years between 28 and 49 percent.
- Google plans to finish its own migration by 2029. Germany's security agency plans around the early 2030s. The NSA's deadline for national security systems is 2035.

The date matters less than you would think, because of recordings. Anyone can store encrypted traffic today and open it when the machine exists. For anything that must stay secret for ten years, the deadline was a while ago.

## Where Cahoots stands

A circle is a group of people who met in a room and made a secret together. Different parts of Cahoots rest on different things, and I would rather list them than claim more than is true.

| Part | Rests on | A quantum computer |
|---|---|---|
| The circle's secret, for someone who was not in the room | Nothing. It is random bytes they never saw | Does not help |
| The circle's secret, for someone who recorded the meeting | X-Wing: an elliptic curve and ML-KEM together | Breaks the curve half. The lattice half must also fall |
| Messages encrypted directly with the secret, each byte used once | Nothing | Does not help |
| Group chat | ChaCha20 with 256-bit keys made from the secret | Leaves 128 bits |
| Signatures: who said what, and who may act | P-256 | Forges them, from the day it exists |
| Pairing a phone with a badge by tap | P-256 | Opens a recorded tap |

Two rows there are the work.

I chose P-256 for signatures because it is what secure hardware speaks. The iPhone's Secure Enclave and the chip in the badge both hold P-256 keys and will not hand them out. That compatibility is worth having, and it will stay worth having for a while.

## What we plan to do

1. **Fix the pairing tap first.** It is the one place where a recording made today could be opened later. The key that a phone and a badge agree on during pairing will stop depending on P-256 alone.
2. **Let a circle choose its signing algorithms.** Every signed object in Cahoots already says which algorithm signed it. A circle will name the set it accepts, and that choice will be part of the circle's record so that nobody can talk two devices down to a weaker one.
3. **Sign twice during the transition.** P-256 and a post-quantum signature, both required. If either is broken the other still holds. After last week I will not move to a lattice signature alone.
4. **Keep P-256 where hardware needs it.** Apple's developer tools now include post-quantum keys. I have not yet confirmed which of them the Secure Enclave will hold, or what the badge's chip offers. The chip we want in the finished badge runs our own code, so a new algorithm there is a firmware update.
5. **Keep the core where it is.** The part of Cahoots that rests on no maths problem is the part made in the room. Everything else is built to be replaced.

## Why not wait

The fair objection is that the attack is theoretical, the machine does not exist, and the agencies themselves say there is no immediate threat. All true.

I am doing it now because of what the announcement was about. A model found a new line of attack on standards that spent eight years in public review. The next finding might be practical, and it might be against the old maths or the new. A system that can change its algorithms, and that requires two unrelated ones to fail before it does, is ready for either.

The next post goes back to the hardware.
