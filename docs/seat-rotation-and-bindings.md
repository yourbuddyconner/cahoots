# Seat rotation and seat bindings

**Status: proposed.** Written 2026-11-04 after reading the TrustStackers p2p-trust-stack. Nothing on this page is built. It specifies two additions to the signed-object model of [protocol section 8](protocol.md#8-signed-objects): a way for a seat to replace its key with the other seats as witnesses, and a way to bind a seat to a key in another system, so that a circle can stand behind a community in that system. The second depends on the first only where a bound seat has rotated.

The words MUST, SHOULD and MAY have their RFC 2119 meanings. Every object below is a canonical CBOR map signed as a COSE_Sign1 under the profile of section 8.1. Every log position is the relay's sequence number, as in section 8.9.

## Part 1: seat rotation

### 1.1 What it is for

A seat key is made at the ceremony and lives on one device. When that device is lost, wiped or stolen, the member cannot sign as their seat. Today the only answer is to make the circle again. A rotation lets the other seats say, each on their own device, that a new key now speaks for that seat.

What a rotation does: from a log position on, the new key signs as the seat. Grants, approvals, facts, receipts, cards, channel governance and bindings (part 2) from that seat verify under the new key, and no longer under the old one.

What a rotation does not do. It does not recover anything secret. The lost device holds the pad, the root and the seat's pair keys, and whoever holds that device keeps them. After a rotation:

- The seat's **slice of the pad** is still assigned to the seat. The new device does not hold it and cannot spend it. The old device can. A circle whose pad matters should be made again.
- **Chat** keys come from the root, which every member holds, so the old device can still read chat. Nothing in a rotation changes that.
- The seat's **pair keys** came from the ceremony's sealed reveals and are gone with the device. Hello words with that seat do not work until the circle is made again.
- **Grants** the old key issued stand until their own `not_after`, except under a compromise rotation (section 1.6).

A rotation is for the signing identity of a seat. That is the part an outside system sees, which is why part 2 depends on it.

### 1.2 The rotation object

Domain `cahoots/rotation/v1`.

| Key | Value |
|---|---|
| 0 | version, 1 |
| 1 | circle_id, bstr 16 |
| 2 | seat, uint, the seat whose key changes |
| 3 | old_key, bstr 33, the key the roster holds for the seat before this rotation |
| 4 | new_key, bstr 33 |
| 5 | tier, uint, the new device's tier, 0 to 4 |
| 6 | evidence, bstr, the new device's chip proof of its key, empty in this version |
| 7 | parent, bstr 32, the roster id this rotation applies to (section 1.4) |
| 8 | reason, uint: 0 lost, 1 replaced, 2 compromised |
| 9 | log, uint, the log position from which the new key speaks for the seat |
| 10 | nonce, bstr 16 |

`old_key` is in the body so that a rotation cannot be replayed against a later roster, and so that a reader with only the body knows which key it retires. `parent` makes rotations a chain: each names the roster it changes, and two rotations with the same parent conflict (section 1.5).

The rotation id is the SHA-256 of the canonical body.

### 1.3 Who signs

The old key usually cannot sign, because it is gone. So a rotation is not signed by the seat it changes. It is signed by the new key, to prove possession, and by other seats, as witnesses.

**The possession proof.** A COSE_Sign1 by `new_key` with the body as detached payload, external AAD `cahoots/rotation/v1`, and kid the SHA-256 of the 33 bytes of `new_key`, as a grantee key signs in section 8.3.

**A witness.** Domain `cahoots/witness/v1`. Signed by a seat with kid `[seat]`, attached payload. Its fields are what the witness's device showed, as an approval's are.

| Key | Value |
|---|---|
| 0 | version, 1 |
| 1 | circle_id, bstr 16 |
| 2 | seat, uint, the witness |
| 3 | rotation, bstr 32, the rotation id |
| 4 | assurance, uint, 0 to 3, section 8.2 |
| 5 | log, uint |

A seat MUST NOT witness a rotation of its own seat. A witness signs under the key the roster holds for it at the rotation's parent.

**The sealed form** is the CBOR array `[body, proof, [witness, ...]]`. It verifies when:

1. `body` decodes canonically and `parent` names a roster the verifier holds (section 1.4).
2. That roster's key for `seat` equals `old_key`.
3. `proof` verifies under `new_key`, and `new_key` differs from every key in the roster.
4. Every witness verifies under its seat's roster key, names this rotation id and circle, is not for `seat`, and each witnessing seat appears once.
5. The number of witnesses is at least the threshold.

**The threshold** is fixed by `n`, the circle's size, with no field to set it: a majority of the other seats, `floor((n - 1) / 2) + 1`.

| n | other seats | witnesses needed |
|---|---|---|
| 2 | 1 | 1 |
| 3 | 2 | 2 |
| 4 | 3 | 2 |
| 5 | 4 | 3 |
| 8 | 7 | 4 |

In a circle of two, the other member can replace your key alone. That is what a circle of two already trusts them with. A verifier MAY demand more witnesses than the threshold, never fewer. A verifier that wants a least assurance checks the witnesses' `assurance` fields; the badge signs a witness only after both buttons, so its witnesses carry 2 or 3.

A seat that still holds its old key cannot rotate without witnesses either. That is deliberate: a thief with the old key cannot move the seat to a key of their own, and one rule covers every reason.

### 1.4 The roster

The roster is the current key and tier of every seat. The manifest is the first roster. Each rotation makes the next. The roster id is the manifest id for the first roster and the rotation id of the last applied rotation after that.

In code, a roster is a `Manifest` value: the manifest with one seat's `key`, `tier` and `evidence` replaced. Every `verify(bytes, manifest)` in `cahoots-objects` and `cahoots-channel` takes a roster unchanged. A verifier chooses the roster by log position: an object whose `log` is below a rotation's `log` verifies under the roster before it; at or above, under the roster after it. An object with no log position, which is only a manifest attestation, always verifies under the manifest.

`cahoots-core` gains:

```
Roster::from(manifest)                       the first roster
Roster::apply(&self, sealed_rotation)        the next roster, or an error
Roster::at(manifest, rotations, log)         the roster in force at a log position
Roster::id(&self)
```

`apply` rejects a rotation whose parent is not this roster's id. `at` takes rotations in log order and stops before the first with `log` above the position.

### 1.5 Conflicts and order

Two valid rotations with the same parent conflict. The relay accepts the first it receives and refuses the second with `409 conflict`. A device that reads both from chat keeps the one at the lower relay sequence number and shows the other as refused. Since each rotation needs a majority of the other seats, two conflicting rotations need two majorities among the same seats, which one honest seat prevents by witnessing only one.

A rotation's `log` MUST be at or above the relay position it is published at, and the relay refuses one that is not, so no rotation takes effect in the past. Rotations for different seats chain in the order they are applied; each still names its parent.

### 1.6 Compromise

A rotation with reason 2 says the old key was in the wrong hands. From its `log` on, a verifier MUST refuse every grant chain whose root was signed by `old_key`, whatever the chain's `not_after`, and every binding (part 2) signed by `old_key`. Other reasons leave grants and bindings in force; the member rebinds when they choose.

Nothing can retire what the old device can read. The circle's members decide whether to make the circle again.

### 1.7 Where it travels

- **Relay.** With the `objects` feature: `PUT /v1/circles/{circle_id}/rotations` with the sealed form; `201 {"rotation_id"}`, `409 conflict`, `403 signature`, `404 manifest`. `GET /v1/circles/{circle_id}/rotations` returns them in acceptance order. The relay verifies each against the roster it has built. Channel endpoints that verify against "the owner's manifest" verify against the roster at the object's log.
- **Chat.** A new message type, `rotation`, carrying the sealed form, so every member's device applies it. A reader verifies it before applying and ignores one that fails.
- **Badge.** The badge keeps each applied rotation beside the sealed manifest and rebuilds the roster from them. To witness, the badge shows "Seat N: new key for <name>, reason <reason>" and the short id of the new key, and signs after both buttons. The phone carries the body to the badge and the witness back. A badge whose own seat is rotated away stops signing for that circle.

### 1.8 The flow on a phone

1. The member with a new device opens the app, joins nothing, and picks **Replace my seat** on a circle a fellow member shares with them as a sealed manifest and current rotations (a QR code or a file; the manifest is public).
2. The device makes a seat key, builds the body, signs the proof, and shows the body as a QR code.
3. Each witness scans it in the room, checks the name and the reason on screen, and signs on their device, or on their badge. The witness posts its witness object to the relay under the circle, or shows it as a code for the new device to scan.
4. When the threshold is met, the new device assembles the sealed form and publishes it to the relay and to chat.

Witnessing is in the room by default, because a code on a screen is how this project proves presence. A witness MAY sign from a request it receives in chat; its assurance level then says what its device checked.

### 1.9 Follow-ups, out of scope

- Giving the new device the seat's slice and the root. Every member holds the whole pad, so a member sealing it to the new device's KEM key is no worse than the original ceremony, but it is a new in-person step with its own screens.
- A `witness_threshold` key in the manifest, when a circle wants a rule other than majority. Adding it changes the manifest version.
- Chip evidence in field 6, when seat evidence is built in the manifest.

## Part 2: seat bindings

### 2.1 What it is for

The p2p-trust-stack models a community as a governance document: a list of admin keys, a signature threshold, and the claim types the community may issue. Membership and witnessing are credentials co-signed by admins. Its keys are Ed25519 and its identities are DIDs; a seat key is P-256 and lives in a manifest.

A binding is a seat's signed statement that a key in that other system is theirs, counter-signed by that key. With one binding per seat, a community whose admin keys are the bound keys is backed by the circle: every admin met the others in a room, and the manifest says so. Their stack need not sign with P-256 or read COSE, except through the Cahoots crates, which do the checking.

The mapping is deliberately one way. Cahoots verifies the binding completely, with no DID resolution. The DID is carried for their side to use.

### 2.2 The binding object

Domain `cahoots/binding/v1`.

| Key | Value |
|---|---|
| 0 | version, 1 |
| 1 | circle_id, bstr 16 |
| 2 | seat, uint |
| 3 | alg, uint: 0 Ed25519 |
| 4 | key, bstr, the bound public key, 32 bytes for Ed25519 |
| 5 | did, tstr, optional, a DID whose document lists `key`; informative, never verified by Cahoots |
| 6 | log, uint, the log position from which the binding holds |
| 7 | nonce, bstr 16 |

The binding id is the SHA-256 of the canonical body.

**The sealed form** is the CBOR array `[body, seat_sig, key_sig]`:

- `seat_sig` is a COSE_Sign1 by the seat with kid `[seat]`, detached payload `body`, external AAD `cahoots/binding/v1`.
- `key_sig` is the bound key's signature over `SHA-256("cahoots/binding/v1" || body)`. For Ed25519 it is the 64-byte signature. It is not COSE, so that their stack can produce it with the Ed25519 primitive it already has and nothing else.

It verifies when the body decodes canonically, `seat_sig` verifies under the roster key for `seat` at `log`, and `key_sig` verifies under `key`. A circle MAY hold more than one binding per seat (one per outside system, or a rebinding after their key rotates); each is independent. A later binding does not retire an earlier one. Retirement is a rotation with reason 2 (section 1.6), or the other system's own revocation.

`alg` has one value. A second, for P-256 or ML-DSA-65, adds a value and a signature rule and nothing else.

### 2.3 What a community looks like, from Cahoots

Nothing new is signed for the community itself. The claim "this community is backed by this circle" is computed, not stated:

```
backing(governance_doc, sealed_manifest, rotations, bindings)
  -> { circle_id, roster_id, seats_bound: [(admin_index, seat)], admins_unbound: [...] }
```

A verifier on their side calls this and decides. A community whose every admin is a distinct seat of one circle is fully backed. One whose admins come from two circles, or partly from nowhere, is reported as such and the policy is theirs. Cahoots takes no position on their `threshold`; the natural setting is the same majority rule as section 1.3.

Their governance document has no field for a manifest id, and it does not need one. Both documents are public and the bindings join them. If they want a single statement, a credential of their own claim type, say `cahoots-circle`, issued by the community to itself with the roster id in the claim, is the right place, and the Cahoots crates verify the roster id it names.

### 2.4 The flow

1. The member's agent in their stack makes or already has an identity: an Ed25519 key, a DID.
2. The agent exports the key and the DID to the member's Cahoots app, as a QR code or over the browser bridge.
3. The app builds the binding body and signs it as the seat. On a badge: both buttons, with the screen showing the key's short id and the DID's tail.
4. The app hands the sealed-but-for-`key_sig` form back to the agent, which signs with its Ed25519 key and completes it.
5. The agent publishes the binding to the relay (`PUT /v1/circles/{circle_id}/bindings`, with the `objects` feature, same answers as rotations) and to its own trust graph. The app publishes it in chat as a `binding` message so the other members hold it.
6. One member's agent creates the community with the bound keys as admins. The other agents verify backing before they co-sign anything.

Step 3 is where presence enters: a seat on a badge does not sign a binding for a key it was not shown.

### 2.5 What a circle gives them, once bound

- **A witness pool that met.** Their key rotation collects attestations from witnesses on an admin list. A backed community is a witness pool whose members proved presence to each other. A member's DID rotation can be witnessed by the other seats' bound keys with no new machinery on either side.
- **A personhood assertion with evidence.** Their membership rows carry a personhood event with a reason. A binding id and a roster id in that reason is a stronger reason than a button press.
- **Rotation on both sides.** If their key rotates, the member rebinds (a new binding, same seat, new key). If the seat rotates, bindings signed by the old key stand unless the rotation says compromise, and the member rebinds under the new seat key when they can. A verifier reads both chains.

### 2.6 How they would use the Cahoots crates

Their stack is Node 22 and has no browser build. The Cahoots path to Node is the existing `cahoots-wasm` crate built for the `nodejs` target, with a feature that exposes the verifiers and nothing that needs a device. The package would be `@cahoots/objects` or similar, published from this repository, with this surface:

| Function | Does |
|---|---|
| `verifyManifest(sealed)` | The manifest, or an error naming the seat that failed |
| `applyRotation(roster, sealed)` | The next roster, or an error |
| `rosterAt(sealed_manifest, rotations[], log)` | The roster in force at a log position |
| `verifyBinding(roster, sealed)` | The binding body |
| `backing(adminKeys[], sealed_manifest, rotations[], bindings[])` | Section 2.3 |
| `bindingBody(circle_id, seat, key, did, log, nonce)` | The canonical body for their agent to counter-sign, and the bytes `key_sig` covers |
| `rotationBody(...)` and `witnessBody(...)` | Likewise, for an agent that holds a seat key in software |

Everything above is verification plus canonical encoding. Signing as a seat stays in the app, the badge or the laptop host. Their agent never needs a seat key.

Two things on the Cahoots side make this possible: `cahoots-objects` gains Ed25519 verification (the workspace already depends on `ed25519-dalek`), and `cahoots-wasm` gains a `node` feature with no QR or camera code. Their side adds nothing to `core`; a small adapter package of theirs can wrap these calls and read a binding's `did` field.

The licence boundary stays clean: their packages are GPL-3 or commercial, and nothing of theirs is linked. They consume a package built from this repository under its own licence.

### 2.7 What they could change later

None of this requires it, but each makes the join tighter:

- A P-256 VID code in their CESR layer, so that a seat key can be an admin directly, with no binding. Their `decodeVidToPublicKey` accepts Ed25519 only today.
- COSE verification in their verifier, so that a seat's signature on their digest counts as a co-signature.
- A `cahoots-circle` claim type and a `rotation-witness` policy that accepts bound seat keys as witnesses.

## Vectors

`crates/vectors/rotation.json` and `bindings.json`: against the three-seat manifest of `objects.json`, one rotation of seat 1 with two witnesses, the roster before and after, a rotation refused for a wrong parent, a rotation refused for one witness, a witness refused for witnessing its own seat; one binding per seat with its body, `seat_sig`, `key_sig` and the bytes `key_sig` covers, and a backing result for a three-admin list. Every client, theirs included, MUST reproduce them. The Ed25519 test keys are fixed seeds in the file.

## Decisions taken here, open to change

1. The old key never signs a rotation, even when it exists. One rule, and a thief holding the old key cannot move the seat.
2. The threshold is a majority of the other seats and has no field. A manifest field can come later.
3. A rotation does not touch the pad, the root or pair keys, and the page says so rather than promising a recovery it cannot give.
4. A binding points at a raw key, not a DID, so Cahoots verifies it with no resolver. The DID rides along unverified.
5. `key_sig` is a plain Ed25519 signature over a domain-separated hash, not COSE, so their stack can produce it today.
6. Backing is computed from public objects rather than stated in a new signed object. One fewer thing to govern.
7. Their consumption of Cahoots is a Node package built from `cahoots-wasm`, not a port, and not a dependency in the other direction.
