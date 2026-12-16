"""wrap.py IN.tql OUT.tql NAME...: turn stream functions into 'shared' ones mechanically. Each named function f is
renamed f_raw and a wrapper f is added: match { let outs in f_raw(args); } or { let outs in f(args); }. The second
branch adds no answers; it only makes f recursive, so that the engine tables (shares) its calls. All callers,
including the raw bodies, call the wrapper."""
import re,sys
s=open(sys.argv[1]).read(); extra=[]
for n in sys.argv[3:]:
    m=re.search(r'^fun '+n+r'\((.*?)\)\s*->\s*\{(.*?)\}\s*:',s,re.M|re.S); assert m,n
    args = ', '.join(re.findall(r'\$\w+', m[1])); types = [t.strip() for t in m[2].split(',')]
    # value outputs must be copied per branch (TL-P-3: one variable cannot take two function results)
    val = [t in ('integer', 'boolean', 'string', 'double', 'datetime-tz') for t in types]
    def branch(f, v): return ('let ' + ', '.join(f'${v}{i}' if x else f'$o{i}' for i, x in enumerate(val)) + f' in {f}({args});'
                              + ''.join(f' let $o{i} = ${v}{i};' for i, x in enumerate(val) if x))
    outs = ', '.join(f'$o{i}' for i in range(len(types)))
    s = s[:m.start()] + s[m.start():m.end()].replace('fun ' + n + '(', 'fun ' + n + '_raw(') + s[m.end():]
    extra.append(f"fun {n}({m[1]}) -> {{{m[2]}}}:\n  match {{ {branch(n + '_raw', 'p')} }} or {{ {branch(n, 'q')} }};\n  return {{ {outs} }};\n")
open(sys.argv[2],'w').write(s.rstrip()+'\n\n'+'\n'.join(extra))
