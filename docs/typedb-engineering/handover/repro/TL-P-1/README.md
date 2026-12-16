# TL-P-1 reproduction (full fixture): TypeDB CE 3.14.1 panics on a read query

`panic.payload="internal error: entered unreachable code" panic.location="executor/instruction/checker.rs:485:83"`;
the server process exits (code 1).

Self-contained: needs only Python 3.9+ (standard library) and a **disposable** TypeDB 3.14.1 server. No project code.

## 1. Start a throwaway server (do not use a server holding data you care about)

```sh
docker run -d --name tlp1 -p 127.0.0.1:1729:1729 -p 127.0.0.1:8000:8000 \
  typedb/typedb:3.14.1@sha256:d39d4f29eb571ee856cb221e8175b76dcb96dfa39939ebde5360cffa0e5bb680
```
Default configuration, no flags. Default credentials `admin` / `password`. No `--rm`, so that `docker start tlp1`
brings the same container back after a panic.

## 2. Run the trigger

From this directory (`repro/TL-P-1`); `../../tools/` holds the runner:

```sh
# 30 runs, each on a freshly created and loaded database (the condition that panics most often):
python3 -I ../../tools/run_repro.py --url http://127.0.0.1:8000 --database tlp1 \
  --schema fixture-export/e2-x-core-1/schema.tql --data fixture-export/e2-x-core-1/data.tql \
  --query queries/e3-basis.tql --runs 30 --fresh-each-run \
  --restart-cmd "docker start tlp1" --log-cmd "docker logs --tail 5 tlp1"

# 100 runs on ONE database (load once, then repeat the query):
python3 -I ../../tools/run_repro.py --url http://127.0.0.1:8000 --database tlp1 \
  --schema fixture-export/e2-x-core-1/schema.tql --data fixture-export/e2-x-core-1/data.tql \
  --query queries/e3-basis.tql --runs 100 --restart-cmd "docker start tlp1"
```
Without `--restart-cmd` the runner stops at the first death. Each run is one HTTP `POST /v1/query` with a read
transaction. A run is counted as `died` only when the request gets no HTTP response **and** `/v1/version` is then
unreachable. Answered runs are reduced to a row signature, so you can check that answers agree.

Alternative load with the official driver (binary export made by `Database.export_to_file`):
`python3 -I ../../tools/import_driver.py --address 127.0.0.1:1729 --database tlp1 --schema fixture-export/e2-x-core-1/schema.tql --data fixture-export/e2-x-core-1/data.typedb`
then run the runner with `--no-setup`.

## Contents
- `fixture-export/<scenario>/schema.tql`: the full schema, functions included (driver export).
  - Includes the 16 pilot functions `wm_*` plus 2 schema functions.
- `fixture-export/<scenario>/data.typedb`: the driver's binary data export.
- `fixture-export/<scenario>/data.tql`: the same data as one TypeQL `insert` (made by `../../tools/dump_typeql.py`).
  - The scenarios are synthetic benchmark fixtures; `e2-x-core-1` has 32 entities, 4 relations and 105 ownerships.
- `queries/e3-basis.tql`: the bisected trigger (scenario `e2-x-core-1`).
- `queries/PI-*.tql`: the original pilot query files that panicked. Each file holds several queries separated by
  `# ---`, and the `# scenario:` header names the fixture.
- `queries/split/`: the same queries, one per file, with knowledge-time marks substituted (`.q1` is the query that
  panics).
- `results/`: JSONL logs of the measurements and the server log (`crash-server-full.log`).
