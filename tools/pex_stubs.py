"""Interface stubs from compiled Papyrus (.pex) for compiling the ported CoS scripts.

The released Conquest of Skyrim source does not match the shipped .pex in places (scripts missing, one commented out,
older signatures). What runs in the game are the .pex, so the ported scripts are compiled against interfaces read
from them: Scriptname/extends, properties, and the functions/events of the empty state, bodies empty.
Parameter defaults are not stored in .pex: they come from the released source when the signature matches there,
otherwise every parameter gets the type's zero value as default (only matters for omitted arguments).
Stubs are only an import path for the compiler, never shipped.
Aufruf: python tools/pex_stubs.py <out_dir>
"""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.dirname(HERE)
UP = os.path.join(PROJ, 'upstream')
PEX_DIRS = [os.path.join(UP, 'Conquest of Skyrim 0.3.9', 'scripts'), os.path.join(UP, 'Conquest of Skyrim Current', 'scripts')]  # later wins
SRC_DIRS = [os.path.join(UP, 'Conquest of Skyrim 0.3.9', 'scripts', 'source'), os.path.join(UP, 'Conquest of Skyrim Current', 'scripts', 'Source')]
VANILLA = r'C:\Steam\steamapps\common\Skyrim Special Edition\Data\Source\Scripts'

# opcode -> fixed argument count; -1 marks the call opcodes with a trailing variable argument list
OPS = {0: 0, 1: 3, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3, 9: 3, 10: 2, 11: 2, 12: 2, 13: 2, 14: 2, 15: 3, 16: 3,
       17: 3, 18: 3, 19: 3, 20: 1, 21: 2, 22: 2, 23: 3, 24: 2, 25: 3, 26: 1, 27: 3, 28: 3, 29: 3, 30: 2, 31: 2,
       32: 3, 33: 3, 34: 4, 35: 4}
VARARG = {23, 24, 25}


class P:
    def __init__(self, b): self.b, self.o = b, 0
    def u8(self): v = self.b[self.o]; self.o += 1; return v
    def u16(self): v = struct.unpack_from('>H', self.b, self.o)[0]; self.o += 2; return v
    def u32(self): v = struct.unpack_from('>I', self.b, self.o)[0]; self.o += 4; return v
    def u64(self): self.o += 8
    def ws(self): n = self.u16(); v = self.b[self.o:self.o + n].decode('cp1252', 'replace'); self.o += n; return v


def parse(path):
    p = P(open(path, 'rb').read())
    if p.u32() != 0xFA57C0DE: raise ValueError('not a pex')
    p.u8(); p.u8(); p.u16(); p.u64(); p.ws(); p.ws(); p.ws()
    st = [p.ws() for _ in range(p.u16())]
    s = lambda: st[p.u16()]
    if p.u8():
        p.u64()
        for _ in range(p.u16()):
            p.u16(); p.u16(); p.u16(); p.u8(); n = p.u16(); p.o += 2 * n
    for _ in range(p.u16()): p.u16(); p.u8()

    def data():
        t = p.u8()
        if t in (1, 2): return st[p.u16()]
        if t in (3, 4): p.u32(); return None
        if t == 5: p.u8(); return None
        return None

    def func():
        ret = s(); p.u16(); p.u32(); flags = p.u8()
        params = [(s(), s()) for _ in range(p.u16())]
        for _ in range(p.u16()): p.u16(); p.u16()
        for _ in range(p.u16()):
            op = p.u8()
            for _ in range(OPS[op]): data()
            if op in VARARG:
                t = p.u8(); n = struct.unpack_from('>i', p.b, p.o)[0]; p.o += 4
                for _ in range(n): data()
        return dict(ret=ret, flags=flags, params=params)

    objs = []
    for _ in range(p.u16()):
        name = s(); p.u32(); parent = s(); p.u16(); uflags = p.u32(); p.u16()
        for _ in range(p.u16()): p.u16(); p.u16(); p.u32(); data()
        props = []
        for _ in range(p.u16()):
            pn = s(); pt = s(); p.u16(); pu = p.u32(); fl = p.u8()
            if fl & 4: p.u16()
            else:
                if fl & 1: func()
                if fl & 2: func()
            props.append((pn, pt, pu, fl))
        funcs = {}
        for _ in range(p.u16()):
            sn = s()
            for _ in range(p.u16()):
                fn = s(); f = func()
                if sn == '': funcs[fn] = f
        objs.append(dict(name=name, parent=parent, uflags=uflags, props=props, funcs=funcs))
    return objs[0]


ZERO = {'int': '0', 'float': '0.0', 'bool': 'false', 'string': '""'}


OBJS = {}


def src_defaults(name, dirs=None):
    """function name (lower) -> list of default strings (or None) from the released source"""
    out = {}
    for d in (dirs or SRC_DIRS):
        f = os.path.join(d, name + '.psc')
        if not os.path.exists(f): continue
        txt = re.sub(r'\{[^}]*\}|;/.*?/;|;[^\n]*', '', open(f, encoding='cp1252', errors='replace').read(), flags=re.S)
        txt = re.sub(r'\\\s*\n', ' ', txt)
        for m in re.finditer(r'(?im)^\s*(?:[\w\[\]]+\s+)?(?:Function|Event)\s+(\w+)\s*\(([^)]*)\)', txt):
            ds = []
            for prm in [x for x in m.group(2).split(',') if x.strip()]:
                ds.append(prm.split('=', 1)[1].strip() if '=' in prm else None)
            out[m.group(1).lower()] = ds
    return out


def is_native_vanilla(name):
    f = os.path.join(VANILLA, name + '.psc')
    return os.path.exists(f) and re.search(r'(?im)^\s*ScriptName\s+\w+.*\bNative\b', open(f, encoding='cp1252', errors='replace').read())


def vanilla_parent(name):
    f = os.path.join(VANILLA, name + '.psc')
    if not os.path.exists(f): return None
    m = re.search(r'(?im)^\s*ScriptName\s+\w+\s+extends\s+(\w+)', open(f, encoding='cp1252', errors='replace').read())
    return m.group(1) if m else None


def own_defaults(o, fn):
    inh = inherited_defaults(o['parent'], fn)
    if inh is not None: return inh
    return src_defaults(o['name']).get(fn.lower())


def inherited_defaults(parent, fn, depth=0):
    """an override must repeat the parent's defaults exactly"""
    while parent and depth < 30:
        depth += 1
        po = OBJS.get(parent.lower())
        if po:
            for k in po['funcs']:
                if k.lower() == fn.lower():
                    d = own_defaults(po, k)
                    return d if d is not None else [None] * len(po['funcs'][k]['params'])
            parent = po['parent']; continue
        d = src_defaults(parent, [VANILLA]).get(fn.lower())
        if d is not None: return d
        parent = vanilla_parent(parent)
    return None


def stub(o):
    name = o['name']; out = []
    head = f'Scriptname {name}' + (f' extends {o["parent"]}' if o['parent'] else '')
    if o['uflags'] & 1: head += ' Hidden'
    if o['uflags'] & 2: head += ' Conditional'
    out.append(head + '\n')
    for pn, pt, pu, fl in o['props']:
        out.append(f'{pt} Property {pn} Auto' + (' Hidden' if pu & 1 else '') + (' Conditional' if pu & 2 else '') + '\n')
    defaults = src_defaults(name)
    for fn, f in o['funcs'].items():
        if fn.lower().startswith('::') or fn.lower() in ('gotostate', 'getstate'): continue
        inh = inherited_defaults(o['parent'], fn)
        if inh is not None and len(inh) == len(f['params']):
            prms = [f'{pt} {pn}' + (f' = {inh[i]}' if inh[i] is not None else '') for i, (pn, pt) in enumerate(f['params'])]
            glob = ' global' if f['flags'] & 1 else ''
            ret = f['ret'] if f['ret'].lower() != 'none' else ''
            kw = 'Event' if fn.lower().startswith('on') and not ret and not glob else 'Function'
            out.append(f'{(ret + " ") if ret and kw == "Function" else ""}{kw} {fn}({", ".join(prms)}){glob}\nEnd{kw}\n')
            continue
        src = defaults.get(fn.lower())
        prms = []
        for i, (pn, pt) in enumerate(f['params']):
            d = src[i] if src and len(src) == len(f['params']) else ZERO.get(pt.lower(), 'None')
            if src and len(src) == len(f['params']) and d is None:
                prms.append(f'{pt} {pn}')
            else:
                prms.append(f'{pt} {pn} = {d if d is not None else ZERO.get(pt.lower(), "None")}')
        # Papyrus: once a parameter has a default, all following need one
        seen = False
        for i, x in enumerate(prms):
            if '=' in x: seen = True
            elif seen: prms[i] = x + ' = ' + ZERO.get(f['params'][i][1].lower(), 'None')
        glob = ' global' if f['flags'] & 1 else ''
        ret = f['ret'] if f['ret'].lower() != 'none' else ''
        if fn.lower().startswith('on') and not ret and not glob:
            out.append(f'Event {fn}({", ".join(prms)})\nEndEvent\n')
        else:
            out.append(f'{(ret + " ") if ret else ""}Function {fn}({", ".join(prms)}){glob}\nEndFunction\n')
    return ''.join(out)


def main(outdir):
    os.makedirs(outdir, exist_ok=True)
    for f in os.listdir(outdir):
        if f.endswith('.psc'): os.remove(os.path.join(outdir, f))
    pex = {}
    for d in PEX_DIRS:
        for f in os.listdir(d):
            if f.lower().endswith('.pex'): pex[f[:-4].lower()] = os.path.join(d, f)
    n = bad = 0
    for k, path in sorted(pex.items()):
        try: OBJS[k] = parse(path)
        except Exception as e:
            bad += 1; print('skip', os.path.basename(path), e)
    for k, o in sorted(OBJS.items()):
        if is_native_vanilla(o['name']): continue
        open(os.path.join(outdir, o['name'] + '.psc'), 'w', encoding='cp1252', errors='replace').write(stub(o)); n += 1
    print(f'{n} stubs, {bad} unreadable')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
