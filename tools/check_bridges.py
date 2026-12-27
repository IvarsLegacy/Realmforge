"""Build check: every bridge in src/scheduler.cpp names a form of conquerskyrim.esp that really carries the script,
and the ported script really has the method."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'esp'))
from esplib import Plugin, get
src = open(os.path.join(PROJ, 'src', 'scheduler.cpp'), encoding='utf-8').read()
bridges = re.findall(r'\{\s*0x([0-9A-Fa-f]+),\s*"(\w+)",\s*"(\w+)"\s*\}', src)
p = Plugin(os.path.join(PROJ, 'upstream', 'Conquest of Skyrim Current', 'conquerskyrim.esp'))
byid = {r[3]: r for r in p.records()}
bad = 0
for fid, script, method in bridges:
    r = byid.get(int(fid, 16)); v = get(r, b'VMAD') if r else None
    psc = os.path.join(PROJ, 'papyrus-cos', script + '.psc')
    has = os.path.exists(psc) and re.search(r'(?im)^\s*Function\s+' + method + r'\s*\(', open(psc, encoding='latin-1').read())
    if not (v and script.encode() in v and has):
        bad += 1; print('BAD bridge', fid, script, method, 'record' if r else 'no record', 'script' if v and script.encode() in v else 'no script', 'method' if has else 'no method')
print(f'bridges ok: {len(bridges) - bad}/{len(bridges)}')
sys.exit(1 if bad or not bridges else 0)
