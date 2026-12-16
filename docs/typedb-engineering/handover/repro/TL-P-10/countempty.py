"""countempty.py: does `return count` give 0 when the function's body narrows the argument to a subtype it is not?"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "TL-P-6", "heap"))
from heaplib import *  # HEAP_URL selects the server (default http://127.0.0.1:8010)
st=Study("countempty.jsonl")
S="""define
attribute n, value integer;
relation fact @abstract, relates s, owns n;
relation loc, sub fact; relation cls, sub fact;
entity item, owns n, plays fact:s;
fun n_loc($c: fact) -> integer: match $c isa loc; return count($c);
fun n_loc_player($c: fact) -> integer: match $c isa loc (s: $x); return count($x);
fun n_locs($c: fact) -> { fact }: match $c isa loc; return { $c };
fun n_loc_via($c: fact) -> integer: match let $d in n_locs($c); return count($d);
fun n_loc_other($c: fact) -> integer: match $d isa loc; $d is $c; return count($d);
fun outer($c: fact) -> integer: match let $q = n_loc($c); $q == 0; let $r = 7; return first $r;"""
st.load("c",S,"insert $a isa item, has n 1; $l isa loc (s: $a), has n 10; $k isa cls (s: $a), has n 20;")
for head in("$c isa cls;","$c isa fact;","$c isa loc;"):
    for f in("n_loc","n_loc_player","n_loc_via","n_loc_other"):
        t,b=st.s.query("c","read",f"match {head} $c has n $n; let $q = {f}($c); select $n, $q;"); print(head,f,[(r["n"]["value"],r["q"]["value"]) for r in rows(b)] if t==200 else b[:250])
    t,b=st.s.query("c","read",f"match {head} $c has n $n; let $q = outer($c); select $n, $q;"); print(head,"outer",[(r["n"]["value"],r["q"]["value"]) for r in rows(b)] if t==200 else b[:250])
