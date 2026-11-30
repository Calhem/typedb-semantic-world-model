"""LABS-1.068: build author pack v1.2 for the E2 supplemental corpus (benchmark/e2s/author-pack/).

    uv run --offline python -I scripts/e2s_author_pack.py

v1.2 = the v1.1 pack (benchmark/e2/author-pack, unchanged) with:
- the contracts' author edition regenerated from the current approved contracts (it now carries the approved CL-8
  interpretation), by the same filter as v1.1 (scripts/e2_author_pack.py);
- `identity-design.md`: the approved identity design text (terms, ID-1 to ID-9 semantics, the decision wording and the
  final ID-5 wording), with defect references removed;
- `pack-v1.2.md`: the representation and fixture rules the original corpus showed authors need (LABS-1.066/1.067).
The same leak scan is applied; its result is written beside the pack and must have no unreviewed hits.
"""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import e2_author_pack as P  # noqa: E402

V11 = REPO / "benchmark" / "e2" / "author-pack"
OUT = REPO / "benchmark" / "e2s" / "author-pack"
DI = re.compile(r"\s*\((?:[^()]*\b(?:DI-\d+|I\d+)\b[^()]*)\)|;?\s*\b(?:DI-\d+|I\d+)(?:, I\d+)*\b[^;.|]*")


IDENTITY = """# Identity design (approved text, for authors)

The approved semantics of contextually established identity: decisions ID-1 to ID-9 as worded at the decision gate,
the terms they use, and the approved elaboration of ID-3 and ID-5. Where this text and the reader contracts' §0.11
seem to differ, §0.11 governs.

## Terms
- **Stated names:** the two ids a same-as attestation names, as written.
- **Identity link:** the same-as content for one unordered pair of stated names.
- **Link judgement:** the canonical judgement of one identity link in a context, computed by its stated names.
- **Identity class:** the names the perspective takes as one thing in a context.
- **Context:** (world, knowledge time `as_of`, perspective). Identity does not depend on valid time.

## Decisions (exact wording)
- **ID-1.** An identity link is judged by its stated names with the canonical polarity layer, never through identity.
- **ID-2.** Two names are one thing only where a link between them is ESTABLISHED in the context; disputed, denied,
  pending, unknown and contextually inapplicable links join nothing.
- **ID-3.** Identity is timeless: valid time does not enter; stated intervals on same-as are ignored, and new same-as
  attestations with an interval are refused.
- **ID-4.** Identity classes are the connected components of established links.
- **ID-5.** A component containing two names whose own link is disputed or denied is not merged at all, and the
  conflict is reported.
- **ID-6.** The nearest world decides each link; a variant's denial or stipulated link applies in it and its
  descendants only.
- **ID-7.** Identity is per perspective and knowledge time.
- **ID-8.** Every reader uses this identity and selects contents by the subject's class, except frame chains and
  `parts_in_database`.
- **ID-9.** `occurrence()` gives one view for every name of an occurrence, with additive `aliases` and `identity`
  fields.
- ID-10 (`descriptions()` listing by the describes link's judgement) is optional and **not** approved: do not expect it.

## ID-3: identity is timeless
Identity is decided once per context, the same for every valid time `t`. Why not a time-indexed identity: every
content class is keyed by canonical names. If two names were one thing at noon and two things at one o'clock, the same
attestation would belong to different contents at different times, and contents could not be compared across time.
"These records named one thing during a period" is a different relation (a register mapping, a role holding), not
`same-as`.

## ID-4: transitivity
r1~r2 and r2~r3 established make r1, r2 and r3 one class, although no attestation names r1 with r3. A link that is not
established breaks the chain.

## ID-5: conflicting evidence inside a class
A component is **in conflict** when two of its members are the stated names of a link whose judgement is DISPUTED or
NOT_HOLDING by denial (the evidence explicitly says they are *not* one thing, or is split on it), while established
links connect them through other names. Example: s1~s2 and s2~s3 established, s1 ≠ s3 denied and accepted.

A component in conflict is **not merged at all**: each of its names is its own class, and `identity()` reports the
conflict (the names, the established links, and the denying or disputed links, each with its evidence). Answers about
those names are computed as if no link existed among them, and where two of those names are different players of a
single-valued role the role becomes DISPUTED, never silently one player (s1 and s2, whose own link is established, are
not merged either). This rule is conservative, deterministic and independent of the order links are read in.

## What answers report
`occurrence()` has the additive `aliases` and `identity` fields, and `identity()`'s result lists `conflicts` and
`links` (the established links with their support). Answers that compared players under identity cite their own
support; the identity links they relied on are listed by `identity()` and `occurrence()`, not added to every answer's
evidence.
"""


ADDITIONS = """# Author pack v1.2: additions (LABS-1.068)

These rules apply to every fixture, question and expected answer in the supplemental corpus. They state requirements
that pack v1.1 left implicit. They do not change any approved semantics.

## 1. Fixture preconditions

- **Measurement category.** A fixture that has any `measure` step must declare the category `measurement` before the
  first one: `{"op": "entity", "kind": "category", "id": "measurement"}`. Units (`define_unit`) and quality kinds
  (`define_quality_kind`) used by a `measure` must also be declared earlier.
- **Timeless identity.** A `same-as` attestation takes **no** `start`, `end` or `until_superseded` (identity is timeless:
  ontology v0.2 §3.4; identity design ID-3).
- **Perspectives are declared.** Every perspective named in `accepted_by`, `holder` or `attester` (other than
  `system`) must be declared as an entity before it is used (for example `{"op": "entity", "kind": "social-object",
  "id": "qa-office", "name": "QA office"}`).
- **Causal claims in this corpus** (`claim_cause`, `claim_effect`, `describe_occurrence`): give a `start` and
  `until_superseded: true`, or no interval at all. Do not give these steps an explicit `end` in this corpus.
- **Measurement supersession.** `supersedes` on a `measure` step names an earlier `measure` step of the same attester;
  it supersedes that measurement's reported content only.

## 2. Names of attestations and how answers refer to them

- Evidence, premises, `[attestation=…]` selectors and attestation-valued answer fields are written with
  **fixture-level names**: the step id, or the derived names below. The harness maps the recorded attestation ids to
  these names before comparing, and resolves selectors in later plan steps by them.
- **Generated identifiers.** Some steps do not store their attestation under the step id: an `account` (the event
  description's interval) and a `measure` (its reported content, activity, links) get generated ids. Never write a
  generated id; always the fixture-level name.
- **Derived names:** a measurement's reported content is `<step>`; its
  activity's account `<step>/activity`; the activity's classification `<step>/kind:measurement`; its links
  `<step>/produced`, `<step>/reports`; a describes link written with an account `<step>/describes`; effects
  `<step>/effect:<n>`.
- A selector must pick **exactly one** item. A name shared by two listed items (for example a restatement beside its
  original) makes the selector ambiguous: avoid it.

## 3. Representations in answers (established forms)

- **Occurrence roles** are keyed by the **stored role label** `<relation>:<role>`: an `account` stores
  `event:<role>` (for example `roles.event:patient`); an `act_in_office` stores `official-act:official`.
- **Resolved role players** (`occurrence`, `roles.<label>.resolved.players`) are objects with `names` (a list),
  `accounts` and `status`: address `resolved.players[*].names`, which is a list of lists.
- **Content roles are lists of players.** In `facts_about` entries, `roles.<role>` is a list
  (`["cal-house-ostra"]`), even with one player.
- **Measurement activities** list `operator` and `instrument` as lists of ids: `records[*].activities[*].instrument`
  is a list of lists of lists (`[[["gauge-q4"]]]` for one record with one activity and one instrument).
- `measurement_calibration`'s own `instrument` field is a single id.
- When in doubt about a field's form, the contracts' output tables (column "type") decide; do not expect a field
  whose form the contracts leave open.

## 4. Default attestation basis

An attestation written by an `attest` or `deny` step has basis **testimony** unless the step says otherwise; a
`stipulates` stance (variant worlds only) has basis **stipulation**. A measurement's reported content has basis
**observation**. Derived results (frame-transform derivations) have no stored attestation and no basis.

## 5. Derivations and premises

- Every question or probe whose plan calls a reader that can present a derivation (`where`, `transform_between`)
  authors `admissible_premises` (contracts §0.7): fixture steps that are visible, applicable
  (`positioned-in` or `frame-transform` content) and usable (accepted, not superseded, not denied by an accepted
  denial, holding at t) for the question's world, perspective, `as_of` and t. An empty set when no valid derivation
  is possible, or for a declared convention (frame identity, SD-SPA-2).

## 6. `where`: position-less candidates (approved CL-8 interpretation)

- A disputed chain may provide **conflicting** evidence explaining why a position cannot be established.
- It cannot support a derived spatial conclusion: a candidate with no position contributes no supporting evidence
  and presents no spatial derivation.
- Unverified candidates and pairs, `alternatives` and `incomparable` keep the role **alternative**.
- Both candidates of a verified conflict pair are **conflicting**, whether or not they have a position.
"""


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    for f in sorted(V11.glob("*.md")):
        if f.name not in ("reader-contracts-author-edition.md", "README.md"):
            shutil.copy(f, OUT / f.name)
    (OUT / "reader-contracts-author-edition.md").write_text(
        "# E2 reader contracts: author edition (pack v1.2)\n\nGenerated from `benchmark/e2/spec/reader-contracts.md` "
        "by the v1.1 filter. Statements about how any program behaves have been removed; what remains is the approved "
        "semantics, including the approved CL-8 interpretation (`where` §6). Where a field or value is not fixed here, "
        "a question must not expect it.\n\n" + P.final_filter(P.contracts()) + "\n")
    (OUT / "identity-design.md").write_text(IDENTITY)
    (OUT / "pack-v1.2.md").write_text(ADDITIONS)
    readme = (V11 / "README.md").read_text()
    readme = readme.replace("**LABS-1.065, pack v1.1.**", "**LABS-1.068, pack v1.2 (supplemental corpus).**")
    readme = readme.replace("| `answer-form.md` |", "| `pack-v1.2.md` | (v1.2) fixture preconditions, names of attestations, "
                            "answer representations, default basis, premises, the CL-8 interpretation |\n"
                            "| `identity-design.md` | (v1.2) the approved identity design text (ID-1 to ID-9) |\n"
                            "| `answer-form.md` |")
    readme += ("| v1.2 | LABS-1.068 | supplemental authors and verifiers | `pack-v1.2.md` and `identity-design.md` added; "
               "contracts edition regenerated (CL-8 interpretation) |\n")
    (OUT / "README.md").write_text(readme)
    hits, allowed = [], []
    for f in sorted(OUT.glob("*.md")):
        for n, l in enumerate(f.read_text().split("\n"), 1):
            if P.LEAK.search(l):
                (allowed if (f.name, l.strip()) in P.REVIEWED else hits).append(f"{f.name}:{n}: {l.strip()[:200]}")
    scan = ["# Author-pack v1.2 leak scan (scripts/e2s_author_pack.py)", f"unreviewed hits: {len(hits)}"] + hits + \
        [f"reviewed and kept (architectural statements, no reader behaviour): {len(allowed)}"] + allowed
    (OUT.parent / "author-pack-leak-scan.txt").write_text("\n".join(scan) + "\n")
    manifest = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(OUT.glob("*")) if f.is_file()}
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(f"{len(hits)} unreviewed leak-scan hits; {len(allowed)} reviewed; {len(manifest)} files hashed")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
