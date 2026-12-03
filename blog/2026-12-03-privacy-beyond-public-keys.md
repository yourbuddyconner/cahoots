---
title: Privacy Beyond Public Keys
date: 2026-12-03
author: Conner Swann
role: Building Cahoots
tags: Cryptography, Post-quantum
about: Cahoots was built for a world where public-key cryptography, old or new, gets weaker. The design degrades gracefully as layers fail.
audience: People who saw the headlines and want to understand what they mean for their privacy.
learn:
- What Anthropic published and what the NSA asked for
- What "bits of security" measures
- Why quantum computers threaten some kinds of cryptography more than others
- What researchers estimate about when those computers might exist
- What an attacker gains as each of Cahoots' layers fails
- Which outer layers we plan to tighten
cover: bits
description: Cahoots was built for a world where public-key cryptography, old or new, gets weaker. The design degrades gracefully as layers fail.
---

Cahoots was built for a world where public-key cryptography, old or new, gets weaker. The design degrades gracefully as layers fail. I put the one-time pad made in person at the centre because its confidentiality rests on no assumption that a mathematical problem will stay hard. That claim requires truly random pad bytes, kept secret and never reused. The cryptography around the pad has its own limits.

On November 30, Anthropic published four papers about the mathematics behind some of the new post-quantum cryptography standards. Two days later, the NSA urged the people responsible for national security systems to speed up their move to post-quantum cryptography. This uncertainty is what I designed Cahoots for. I expect researchers to find weaknesses in both familiar algorithms and their replacements.

Anthropic's published attack is far from practical. The NSA also cites findings that have not been made public. I can't tell you what those findings mean for a particular system. I can explain what these announcements mean, and what an attacker would gain if the cryptography Cahoots uses became weaker.

## What Anthropic found

Public-key cryptography lets people exchange secrets and check signatures without already sharing a secret. RSA and elliptic-curve cryptography depend on mathematical problems that a sufficiently capable quantum computer could solve. Post-quantum cryptography is intended to withstand that kind of attack. Two of the replacements, [ML-KEM](https://csrc.nist.gov/pubs/fips/203/final) and [ML-DSA](https://csrc.nist.gov/pubs/fips/204/final), became NIST standards in 2024. They depend on problems involving lattices, mathematical grids in many dimensions.

Anthropic reported that Claude found a quantum algorithm that makes progress on those lattice problems. At the sizes used in the standards, the attack would require an impractical amount of computation. Anthropic found no improvement for ordinary computers and still considers ML-KEM and ML-DSA among the strongest available choices. But the result has lowered its long-term confidence in this family of lattices. Anthropic published [the papers and their proofs](https://github.com/anthropics/formal-math/tree/main/lattices).

The [cryptographers who reviewed the work](https://cirg.org/statements/1/) say the attack falls far short of compromising today's standards. Calling an algorithm post-quantum still depends on our understanding of the mathematics behind it.

## What the NSA asked for

On December 2, the NSA published [Immediate Actions to Push Toward Post-Quantum](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/). It asks the people who run national security systems to accelerate the transition. It also cites findings that AI companies disclosed privately, without explaining what they found. A [joint statement with CISA and the White House](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662453/joint-statement-from-oncd-nsa-and-cisa-on-recent-advances-in-cryptographic-and/) said the findings "do not present an immediate and widespread threat".

It can sound confusing to hear doubts about the new cryptography alongside instructions to move to it sooner. But we already know how a sufficiently capable quantum computer could attack RSA and elliptic curves. The published lattice result gives us another uncertainty to account for as we replace them. We don't have enough public information to say how the private findings fit into that picture.

## What "bits of security" means

Bits of security estimate how much work an attacker would need to do. About 128 bits means the best known attack takes roughly 2^128 steps. Every bit lost halves that work. A new attack can lower the estimate even though nobody has changed the encryption itself.

Here's a hypothetical example. Bitcoin's curve, secp256k1, has about 128 bits of security against ordinary computers. Suppose a new attack cut that to 64. No key would break that day just because someone published the attack. But breaking one would come within reach of a large, funded effort. People whose coins were protected by exposed public keys would have to move them to protection the attack couldn't defeat.

That estimate only makes sense if we say what kind of computer the attacker has. For symmetric ciphers such as AES or ChaCha20, which use a shared secret key, a quantum computer's [search speed-up](https://arxiv.org/abs/quant-ph/9605043) roughly halves the security bits. A 256-bit key would provide about 128 bits against that attack. That is an estimate for searching for the key. It doesn't establish the security of everything around it.

RSA and elliptic curves have a different problem. A sufficiently capable quantum computer running [Shor's algorithm](https://arxiv.org/abs/quant-ph/9508027) could break them outright by solving the mathematics they depend on. That threatens both encrypted exchanges and digital signatures, which let software check who approved something. P-256, the curve Cahoots uses for signatures, is in this group.

The NSA supplied P-256's constants in 1997 without explaining their origin; secp256k1 has almost no such arbitrary constants, and RSA has no comparable set because you generate your own primes. All three are vulnerable to Shor's algorithm regardless of that history.

You may also have seen Anthropic's October work on P-256. [Anthropic traced its origins](https://www.anthropic.com/research/ecdsa-curve-origins) to a random number generator seeded with the clock. That helps answer the question of where its constants came from. It doesn't remove the quantum attack.

## When could such a quantum computer exist?

Nobody knows the date. No quantum computer today can break a real RSA or elliptic-curve key of the sizes used in practice.

In May 2025, Google's Craig Gidney [estimated that factoring RSA-2048 would take fewer than a million noisy qubits running for under a week](https://arxiv.org/abs/2505.15917). His 2019 estimate had been about twenty million qubits. These are estimates of the hardware an attack would require.

The Global Risk Institute's [2025 expert survey](https://globalriskinstitute.org/publication/quantum-threat-timeline-report-2025b/) put the chance of such a machine within ten years between 28 and 49 percent. The NSA's earlier [CNSA 2.0 timetable](https://www.nsa.gov/Resources/CNSA-Suite/) set 2035 as the deadline for national security systems. I wouldn't treat a migration deadline as a prediction of when the machine will exist.

## Where Cahoots stands

I started with the one-time pad because I wanted a way to keep messages private even if researchers found ways to break public-key cryptography. People meet in person to form a circle. Their devices contribute random bytes and combine them into the pad. Everyone compares six words on their screens to check that they agree.

For a pure-pad message, the device combines each byte of the message with a fresh byte of the pad. An attacker who has only that encrypted message cannot recover it by doing more computation. Claude Shannon [proved this in 1949](https://doi.org/10.1002/j.1538-7305.1949.tb00928.x). The confidentiality claim depends on the pad being truly random, secret and used once. It has no hardness assumption for an ordinary or quantum computer to overturn.

Every device must contribute the required hardware randomness for the circle to qualify. A circle that includes software-generated randomness has computational protection. Every member holds the whole pad, so a member can disclose it. A compromised device can expose the secrets it holds. I don't describe the whole system as unconditionally secure.

The other layers protect the exchange of those bytes and the other things people do with a circle. Their failures have different consequences. The [protocol specification](/docs/#/protocol) and the [security guide](/docs/#/security) have the details.

| Part | What protects it today | What a quantum attack would mean |
|---|---|---|
| Pure-pad messages | Truly random pad bytes, kept secret and used only once | More computing power cannot recover the message under those conditions. A recording of the ceremony has the separate limits below. |
| The exchange during the ceremony | [X-Wing](https://datatracker.ietf.org/doc/draft-connolly-cfrg-xwing-kem/) combines X25519, an elliptic curve, with ML-KEM-768; ChaCha20-Poly1305 encrypts the contributions | Breaking the curve alone would not defeat the combined key exchange. Protection still depends on ML-KEM and the encryption around it. |
| Circle chat | ChaCha20-Poly1305 with 256-bit keys derived from a separate circle root | The key-search estimate is roughly 128 bits. This remains conventional encryption, and someone who gets the root can read the chat. |
| Channels | ChaCha20-Poly1305 with keys generated by the owner's device; P-256 signatures on posts | Encryption and signatures have separate risks. The signatures are vulnerable even if the encryption holds. |
| Signed approvals, grants, and membership records | P-256 signatures | An attacker who can break P-256 could forge these signatures. |
| Pairing a phone with a badge by tap | P-256 key exchange protects the key sent during pairing | An attacker who recorded the exchange and later broke P-256 could recover that key. |
| The paired phone's slot on the chip | AES-128 protects the session after pairing | The quantum key-search estimate is roughly 64 bits. Fixing the pairing exchange alone would not establish post-quantum protection for the whole connection. |

Start with an attacker who can break P-256. They could forge signed approvals, grants and membership records. Channels also depend on those signatures to establish who posted and who may govern them. Those are serious losses. Forging a signature does not by itself reveal the pad or decrypt an earlier pure-pad message.

An attacker who recorded the phone-to-badge pairing tap would gain something different: they could recover the key for the phone's slot on the chip. While that key remained in use, someone who could reach the chip could use the slot's permissions, including asking for chat keys. The slot does not grant permission to export the pad or the badge's signing key. Its AES-128 protection is a separate limit even after we fix the exchange.

Now suppose the attacker can break elliptic curves in the circle ceremony too. X-Wing also uses ML-KEM-768, so breaking X25519 alone does not reveal the contributions. If the attacker can defeat the combined exchange and recover every contribution from a ceremony recording, they can reconstruct the pad. They could make that recording today and keep it until they have the means to attack it. The pure-pad guarantee requires the pad to remain secret. Meeting in person does not make a recorded exchange immune to later attacks.

An attacker who has only the later pure-pad messages has no ceremony exchange to attack. Breaking the public-key algorithms does not give them the random bytes used to encrypt those messages. That is the protection I built the rest around.

Ordinary chat uses a separate circle root derived from the content keys exchanged during the ceremony. Someone who obtains that root can read the chat messages the relay still holds. Channels use keys generated by the owner's device, and anyone holding a live channel link can read. Neither mode gets the pure-pad guarantee. Their encryption still relies on the difficulty of recovering a conventional key.

## Tightening the outer layers

Signatures and the phone-to-badge pairing tap still rely on P-256 alone. I chose P-256 for signatures because the iPhone's Secure Enclave and the badge's secure element support keeping those keys without exporting them. I plan to keep P-256 for hardware compatibility for a period.

I plan to let each circle choose its signing algorithms and require two signatures during the transition: P-256 and a post-quantum signature, both of which must verify. I also plan to fix the pairing tap so it no longer relies on P-256 alone to protect the key it exchanges. These are plans in outline. Today's protocol still uses P-256 for both jobs.

The next post goes back to the hardware.
