# Memory: allocator retention, plan cache, unbounded growth, or leak? And why one query needs so much

Standalone: Python 3.9+ standard library, Docker, and a throwaway TypeDB 3.14.1 server. No USWM code. Measured
2026-12-16 on linux/arm64, 2.5 GB cap. All scripts start from this directory; `H` is the handover directory.

## Fastest reproduction, no probe needed (generic schema, three items, two links)
`generic-schema.tql` (functions `f1`..`f14`; each calls the previous one in three places), `generic-data.tql`, then:
```
match $x isa item, has n 1; let $y in f9($x); $y has n $n; select $n; distinct;
```
`f9` needs about 1.3 GB and 0.9 s, cached or not. `f10` OOM-kills a 2.5 GB server. Replace the schema by
`tabled-schema.tql` (the same functions plus one redundant self-recursive branch each) and the same query, with the
same answer, needs 7 ms, with 15 MB resident in total.

## With the heap probe
`heapprobe.c` is loaded with `LD_PRELOAD` into the throwaway container. It reports live heap (`live_MB`), memory the
program freed but the allocator still holds (`free_kept_MB`), and can call `malloc_trim(0)`. `anon_MB` is the
cgroup's resident memory. After a trim, `free_kept_MB` still counts the trimmed space; read `anon_MB` instead.
```
gcc -shared -fPIC -O2 -o heapprobe.so heapprobe.c -lpthread   # on linux with glibc 2.33-2.35, same CPU type as the server
H=../../..
sh start.sh                                   # fresh server wm-e3-heap: driver 1739, HTTP 8010
python3 split.py $H                           # compile or run? first and cached runs need the same memory
python3 generic.py 10                         # growth per nesting depth (depth 10 OOM-kills the server)
sh start.sh; python3 control.py 20            # one call per level: no growth
python3 tabled.py 12                          # recursive (tabled) calls: no growth
python3 generic.py 8; python3 same_answers.py # the same answers in both forms, checked against Python
python3 replay.py $H                          # create, load, query, delete, three times (arguments: see the script)
python3 cachebound.py $H 400                  # 400 distinct plans: the caches stop growing
python3 staged_vs_composed.py $H              # a real query: nested functions against pipeline stages
python3 wrap.py $H/repro/TL-P-5/schema.tql shared-schema.tql wm_usable wm_class_of wm_items wm_kept wm_deciding wm_members wm_chain
python3 shared.py $H                          # a real query: the same nested functions, made recursive
zsh all.sh $H                                 # soaks: 25 database cycles, 120 plans, 8 parallel clients, tuned allocator
docker rm -f -v wm-e3-heap
```
Set `DOCKER` if the docker command is not on the path. Raw results: `results/`.
