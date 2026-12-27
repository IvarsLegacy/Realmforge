"""Every ported CoS script must keep the interface of the shipped .pex: other (unchanged, partly sourceless) scripts and
the plugin's VMAD call its functions and fill its properties. The released source does not always match the shipped
.pex (fault review 27.12.), so a recompile could silently drop a function or property.
Usage: python check_cos_api.py <dir with compiled ported .pex>   -> exit 1 on a lost/changed function or property"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pex_stubs import parse
PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHIPPED = [os.path.join(PROJ, 'upstream', 'Conquest of Skyrim Current', 'scripts'),
           os.path.join(PROJ, 'upstream', 'Conquest of Skyrim 0.3.9', 'scripts')]


# intentional type changes (fixes): (script, property) -> new type
ALLOWED_TYPE = {('cs_citymanagementownership', p): 'cs_govposition' for p in ('jarl', 'steward', 'housecarl', 'courtmage')}


def shipped(name):
    for d in SHIPPED:
        for f in glob.glob(os.path.join(d, '*.pex')):
            if os.path.basename(f).lower() == name.lower() + '.pex':
                return f


def sig(f):
    return (f['ret'] or '').lower(), [((t or '').lower()) for _, t in f['params']] if f['params'] and isinstance(f['params'][0], tuple) else [str(x).lower() for x in f['params']]


def main(outdir):
    bad = 0
    for psc in sorted(glob.glob(os.path.join(PROJ, 'papyrus-cos', '*.psc'))):
        name = os.path.basename(psc)[:-4]
        old, new = shipped(name), os.path.join(outdir, name + '.pex')
        if not old or not os.path.exists(new):
            print(f'{name}: no shipped or no compiled pex, skipped'); continue
        o, n = parse(old), parse(new)
        np = {p[0].lower(): p for p in n['props']}
        for p in o['props']:
            q = np.get(p[0].lower())
            if not q: print(f'{name}: property {p[0]} LOST'); bad += 1
            elif q[1].lower() != p[1].lower() and ALLOWED_TYPE.get((name.lower(), p[0].lower())) != q[1].lower(): print(f'{name}: property {p[0]} type {p[1]} -> {q[1]}'); bad += 1
        nf = {k.lower(): v for k, v in n['funcs'].items()}
        for fn, f in o['funcs'].items():
            g = nf.get(fn.lower())
            if g is None: print(f'{name}: function {fn} LOST'); bad += 1
            elif sig(g) != sig(f): print(f'{name}: function {fn} signature {sig(f)} -> {sig(g)}'); bad += 1
        if o['parent'].lower() != n['parent'].lower(): print(f'{name}: parent {o["parent"]} -> {n["parent"]}'); bad += 1
    print('cos api:', 'OK' if not bad else f'{bad} difference(s)')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main(sys.argv[1])
