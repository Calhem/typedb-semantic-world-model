# TypeDB 3.14.1: engineering handover from the USWM native-semantics work

Final version, 2026-12-16, for the TypeDB core team. It replaces v1 (2026-12-15, which covered TL-P-1 only).

**About USWM.**
- USWM is a bitemporal, multi-perspective world-model ontology: attestations with acceptance, supersession,
  uncertain validity intervals, perspectives, branching worlds and identity (same-as) closure.
- It aims to run its semantics as TypeDB functions, not as client code.
- This handover lists what blocked or slowed that on TypeDB CE 3.14.1. Every item has a self-contained reproduction
  that needs only Python 3.9+ (standard library, HTTP API) and a **disposable** TypeDB server.
- Optionally, the official `typedb-driver` can be used to import the binary exports.

## 0. Summary
1. **TL-P-1, a server panic (CONFIRMED engine defect, critical).**
   - **Panic:** `internal error: entered unreachable code` at `executor/instruction/checker.rs:485:83`, and in a second
     form at `:493:83`.
   - **Effect:** a read query terminates the server process.
   - **Minimal reproduction:** a 10-line schema (one entity, one attribute, one function with a disjunction
     containing a negation), one instance, and a query that consumes the function and negates the same function.
   - **Rate:** 40% of first executions on a fresh database; 0% once the query has answered in that server process.
   - **Supported avoidance:** count instead of negation, or write the negated pattern out (0/800 per rule).
   - **Corrections to earlier reports:** `with fun` and has-constraints are not needed to trigger it.
2. **Memory (TL-P-5, TL-P-6) and first-execution cost (TL-P-7)** (resource problems, NEEDS CLARIFICATION).
   - The first execution of one composed-function query allocates 0.45-1.3 GB on a 37-entity database.
   - That memory is kept: repeated runs add nothing, a schema commit makes recompilation add more, and deleting the
     database does not reliably release it. In the project's runs this OOM-killed capped servers.
   - First executions take 5-120× longer than warm ones (up to 291 s against 37 s).
3. **Performance of composed functions (TL-P-4 and the exp2/exp3 measurements).**
   - Native answers are correct (0 differences in about 6,900 comparisons) but often slower than the Python reader:
     - a question context: 1.84 s against 0.6 s;
     - nested negation: 1.16 s against 0.14 s;
     - identity closure: a 4.3 s median, with a 25 s p95.
   - The composed function costs about 10× the sum of its parts. We suspect repeated evaluation per call site and per
     binding (no sharing or tabling).
4. **Language items TL-1 to TL-9, TL-P-2 and TL-P-3.** All were re-verified on 3.14.1.
   - Most are limitations or questions of intent: lists, cycle-safe value recursion, composite keys, struct literals,
     error messages.
   - Two earlier claims are corrected (TL-3): string `+` and `^ 0.5` exist.
5. **Positive.** The whole USWM judgement semantics is expressible in TypeQL 3.14.1 functions and gives the same
   answers as the reference implementation. Several operations are 2-4× faster natively, with 1-3 round trips
   instead of 8-128.

The classification table is §6. Package contents are in `README.md`.

## 1. Environment
- **Server.**
  - TypeDB CE 3.14.1 (`GET /v1/version` → `{"distribution":"TypeDB CE","version":"3.14.1"}`).
  - Image `typedb/typedb:3.14.1@sha256:d39d4f29eb571ee856cb221e8175b76dcb96dfa39939ebde5360cffa0e5bb680`.
  - Default configuration (entrypoint `typedb server --storage.data-directory=/var/lib/typedb/data`, no environment
    overrides, restart policy `no`).
  - Two containers: a "lab" server and a "crash" server, the latter with a 2 GB memory cap
    (`mem_limit`/`memswap_limit`).
- **Host.**
  - macOS on arm64 (`uname -m` = arm64).
  - Docker Desktop 4.96.3, Engine 29.9.2 (linux/arm64), 10 CPUs and 7 GB for the Docker VM.
- **Clients.**
  - TypeDB HTTP API (`POST /v1/query`, one transaction per request) from Python's standard library.
  - Python driver 3.14.0 used only to build and export fixtures.
- **Throwaway server for the reproductions:**
  ```
  docker run -d --name tlp1 -p 127.0.0.1:1729:1729 -p 127.0.0.1:8000:8000 \
    typedb/typedb:3.14.1@sha256:d39d4f29eb571ee856cb221e8175b76dcb96dfa39939ebde5360cffa0e5bb680
  ```
  - Credentials are the local defaults `admin` / `password`.
  - After a panic, `docker start tlp1` restarts the same container.
  - For the memory items, add `--memory 2g --memory-swap 2g`.

