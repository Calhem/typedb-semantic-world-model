# TypeDB 3.14.1 engineering handover (v1, interim: TL-P-1 only)

Status: **v1 interim**. It covers the server panic TL-P-1 with a self-contained reproduction. Phase 2 will add the
minimal reproduction, the avoidance study, every TL item and the performance section.

## Summary
A read query makes TypeDB CE 3.14.1 panic, and the server process exits:
`internal error: entered unreachable code` at `executor/instruction/checker.rs:485:83`.

- **Trigger shape.** A query-local `with fun` that calls schema functions, consumed in the main query, with a
  negation and a disjunction over the same function stream.
- **Reproduction.** `repro/TL-P-1/` needs only Python's standard library and a disposable server.
- **Strongest condition found so far.** The first execution of the query on a freshly created and loaded database:
  - `e3-basis.tql` panicked in **24 of 30** fresh-database runs;
  - 10 of the 12 original pilot queries panicked in **5 of 5** fresh-database runs each;
  - once the query had answered on a database, **0 of 100** repeat runs panicked.

## Environment
- **Server.**
  - TypeDB CE 3.14.1 (`GET /v1/version` → `{"distribution":"TypeDB CE","version":"3.14.1"}`).
  - Image `typedb/typedb:3.14.1@sha256:d39d4f29eb571ee856cb221e8175b76dcb96dfa39939ebde5360cffa0e5bb680`.
  - Default configuration: entrypoint `typedb server --storage.data-directory=/var/lib/typedb/data`; no environment
    beyond PATH/LANG; restart policy `no`.
  - The log reports `cpu: 10, memory: 7 GB`.
- **Host.**
  - macOS on arm64 (`uname -m` = `arm64`).
  - Docker Desktop 4.96.3, Engine 29.9.2, linux/arm64 (`docker version`).
- **Client.** The HTTP API (`POST /v1/query`, one read transaction per request), Python standard library. The data
  was also loaded once with the Python driver 3.14.0 `import_from_file`, with the same result.

## TL-P-1: server panic on a read query (engine defect)

### Failing TypeQL (`repro/TL-P-1/queries/e3-basis.tql`)
```
with fun deciding($t: datetime-tz) -> { attestation, boolean }:
  match
    $w isa world, has wm-id "w";
    $x1 isa particular, has wm-id "pers-bex"; $x2 isa concept, has wm-id "forklift-certified";
    let $m1 in wm_members($x1, "w", "system", 2999-01-01T00:00:00Z);
    $c isa classified-as (classified: $m1, class: $x2);
    not { $c links (context: $cx); };
    $a isa attestation (content: $c, context: $w);
    let $u = wm_usable($a, "system", 2999-01-01T00:00:00Z); $u == true;
    let $v in wm_verdict($a, $t);
  return { $a, $v };
match let $a, $v in deciding(2026-11-10T09:00:00Z);
  { not { let $a2, $v2 in deciding(2026-11-10T09:00:00Z); $v2 != $v; }; let $j = "holds-value"; } or
  { let $a3, $v3 in deciding(2026-11-10T09:00:00Z); $v3 != $v; let $j = "disputed"; };
  $a has wm-id $aid, has basis $bs; select $aid, $v, $j, $bs;
```
- **Correct answer when it does not panic:** 1 row (`bf0cf4a771` in the logs).
- **Required schema:** `repro/TL-P-1/fixture-export/e2-x-core-1/schema.tql` (driver export).
  - The functions used are `wm_members` (which in turn calls `wm_identity_blocked`, `wm_same_reach` and
    `wm_same_established`), `wm_usable` (calls `wm_accepted` and `wm_superseded`) and `wm_verdict` (calls `wm_inside`).
- **Dataset:** `fixture-export/e2-x-core-1/data.tql`, a synthetic benchmark fixture: 32 entities, 4 relations,
  105 ownerships and 11 role players.

### Verbatim panic (`repro/TL-P-1/results/crash-server-full.log`)
```
2026-12-15T17:11:10.556860Z ERROR ThreadId(55) common/logger/log_panic.rs:101: A panic occurred panic.payload="internal error: entered unreachable code" panic.location="executor/instruction/checker.rs:485:83"

thread 'tokio-rt-worker' (525) panicked at executor/instruction/checker.rs:485:83:
internal error: entered unreachable code
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```
- All 77 panics in this session's crash-server log have exactly this payload and location.
- **No backtrace was captured.** The default image does not set `RUST_BACKTRACE`, and the container configuration was
  not changed.
- **Client side:** `RemoteDisconnected: Remote end closed connection without response`.
- **Container:** exits with code 1.

### Frequency (crash server, this package; logs in `repro/TL-P-1/results/`)
| Condition | Query | Panics / runs |
|---|---|---|
| fresh database each run (create, schema commit, data commit, then the query) | e3-basis | **24 / 30** |
| fresh database, after a driver `import_from_file` | e3-basis | 2 / 3 |
| one database, after the query had once answered on it | e3-basis | **0 / 100** |
| fresh database each run | PI-02a, 02b, 02d, 03a, 03b, 04a, 04b, 05b, 06a, 06b (`.q1`) | 5 / 5 each |
| fresh database each run | PI-02c.q1, PI-05a.q1, every `.q2` | 0 / 5 each |

### Observed facts
1. The same query text both panics and answers correctly: every answered run returned the same rows.
2. Whether the query has already answered once on the database matters. Two observations show it:
   - after a panic and a `docker start`, the next run on the same database panicked again in 2 of 3 cases;
   - after the first successful answer, 100 of 100 runs answered.
3. The panicking texts all have a query-local `with fun` that calls schema functions returning streams or booleans.
   The main query also has a negation and a disjunction over the same function.
4. The "workaround" form also panicked, 5 of 5 times on fresh databases. In that form (PI-02a.q1 and others) the
   has-constraints are moved into the function, so that the main query binds no attributes. An earlier bisect
   concluded "has-constraints after the disjunction" from single runs on warm databases.

### Suspected causes (not established)
- An `unreachable!()` in the instruction checker (`checker.rs:485`). We guess it is a check variant that the planner
  did not expect for some variable-binding mode.
- The plan may depend on database statistics, or on whether something is already cached. That would explain why
  fresh databases panic and warm ones do not.
- The parts that the bisect implicated (the function composition, the negation and disjunction over a function
  stream, has-constraints after the disjunction) rest on single runs. A run that did not panic on a warm database
  shows nothing, so **non-reproduction is not avoidance**. Phase 2 re-tests each element on fresh databases.
