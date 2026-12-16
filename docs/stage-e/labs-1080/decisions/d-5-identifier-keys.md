# D-5: identifier keys, `proposition-key` and `wm-id` (evidence record)

**Status: evidence only. The owner decision is to keep both for now (LABS-1.080 G).** Source: E3 review §6 D-5. Native
inventory §7, TL-6.

## 1. Question

Every proposition owns two keys:
- `proposition-key @key`: the canonical content string `type|role=id,…|param=value`
  (`schema/core/core-0.3.tql:20, 91`);
- `wm-id @key`: `"p:" + sha256(key)[:24]` (`schema/core/core-0.4-a0.tql`: `proposition owns wm-id @key;`).

Both are computed by `<repo>/src/worldmodel/keys.py` (`proposition_key`, line 41; `proposition_id`, line 53). Are both
necessary, or is one redundant? This file records the evidence for a later decision.

## 2. Where each is used

| Use | `proposition-key` | `wm-id` |
|---|---|---|
| "store once": `_ensure_proposition` (`model.py:809-837`) | written. Exact lookup on pre-A0 databases (`:826`) | written. **The lookup on A0+ databases** (`:820-825`): one query answers both "already stored?" and "does another key own this id?" (`PropositionIdCollision`) |
| addressing a proposition **as a role player** (`initiates`/`terminates` outcome, `reports` content): `_kinds_of` / `_players` (`model.py:783-806`) | not used | **required**: players are bound by `wm-id`, and only ids of the `p:` form name propositions (`keys.PROPOSITION_ID`; `check_new_id` reserves the form, `keys.py:23-29`) |
| lookups by key: `proposition_id(key)` (`model.py:839-843`), `content(key_or_id)` (`:868-889`), `attest(content=key)` (`:968`), `:1055`, `:1120-1122` | yes | — |
| reader output | `content` in the attestation listings (`model.py:1677`: `"content": a.content`), the evidence rows | `outcome_id` in `changes` (`reader-contracts.md:1824`: "`p:` + hash", [E] PLAN Stage A0); `dynamics.py:473, 539`; `qualities.py:155, 222` |
| upgrade | `upgrade_to_a0` (`model.py:417-433`) derives ids from keys | — |

## 3. Evidence

**Redundancy is exact in every retained database.** Script: [d5_identifiers.py](d5_identifiers.py). Output:
[d5_identifiers.out](d5_identifiers.out). This was a read-only scan of the retained server.
- 14 databases, **2,257 propositions**.
- Every proposition has exactly one key and one id.
- **0** ids differ from `proposition_id(key)`.

The id is therefore a pure function of the key: it carries no information of its own.

**Size.** Keys have a median of 55 characters, a mean of 59.3 and a maximum of 155. Ids are a fixed 26 characters.
Both are indexed (`@key`).

**Why the key cannot be dropped in favour of a native mechanism** (native inventory §7, TL-6):
- There are no composite keys over role players (`@key(l, r)` is a parse error).
- `@unique` is not allowed on `relates`.
- Two relations with identical players are both stored.
- `put` matches a pattern, not exact content (E7 Q1: a `put` without an optional role reused the content *with* it,
  which violates SD-CORE-1).
- TypeQL 3.14 has no hash or number formatting (TL-3), so neither string can be computed in the database.

Canonicalisation therefore stays in the thin SDK, and "stored once" rests on an `@key` over a client-computed string.

**Why the id cannot be dropped:**
- Propositions are role players (effects, reports).
- `wm-id` is the one identifier namespace that `_players` resolves, shared with particulars, concepts and events
  (`@key` per type, with collisions prevented by the reserved `p:` form).
- `outcome_id` is a contract field.

**Why the key could lose its `@key`.**
- Since A0, the uniqueness check that matters runs on the id (`model.py:820-825`). A different key with the same id is
  refused as a collision, and the same key yields the same id.
- `@key` on the key therefore guards only against a writer that bypasses `_ensure_proposition` with a wrong id, or a
  96-bit hash collision. Both are already detected on write.

## 4. Options (for a later decision)

| Option | Schema | Effect |
|---|---|---|
| K0 (current) | both `@key` | two unique indexes. The key is self-describing and the id is short and stable |
| K1 | `wm-id @key`, `proposition-key` `@card(1..1)` (not `@key`) | one unique index. The key is kept for diagnostics, `content()`, the evidence rows and lookups (a non-unique index scan; lookup by key would go through `proposition_id(key)` → id instead). Needs a core module version and an upgrade step (`redefine` annotation; no data change) |
| K2 | `wm-id @key` only, key dropped | the smallest storage. But readers that output `content` (the key) must recompute it from players and params on read, and `content(key)` has to hash. Loses self-description in the database |
| K3 | `proposition-key @key` only | impossible without reworking role-player resolution and the `outcome_id` contract (§3) |

## 5. Migration and compatibility

- K1 is a schema-annotation change and needs a new core module version (the gate's `LIBRARY_FACTS`). It could be
  bundled with D-2's `@card(1..1)` module.
- K2 changes the reader output only if the key were removed from `content` rows. That is a contract question: the
  E2 gold compares content by `type` and `roles` (`reader-contracts.md:552`), never by key string, so no frozen gold
  depends on the key format (`grep` over `benchmark/e2/questions` for `|role=` keys and `p:` ids finds none).
- Pre-A0 databases (none exist, SQ-4) are the only place where the key is the only identifier.

## 6. Recommendation and open points

**Recommendation (as the owner decided): keep both (K0) for the first public release.** Record that:
1. `wm-id` is **necessary**. It is the role-player identifier and a contract field (`outcome_id`).
2. `proposition-key` is **necessary as stored data**: it is the canonical-content string the SDK computes and
   readers report, and TypeDB cannot compute or enforce it (TL-6, TL-3).
3. The **two `@key` annotations are redundant**: id = f(key), with 0 exceptions in 2,257 retained propositions. K1
   (drop `@key` from `proposition-key`) is the low-risk simplification if write cost or index size ever matters.

Open points:
1. Should the public schema document that `wm-id` of a proposition is derived (`p:` + 24 hex of SHA-256 of the key)?
   It is already a contract field description.
2. Should the 96-bit id be widened before a public release? A collision is detected and refused, never merged, so this
   is a capacity question, not a correctness one.
