"""Prueft, ob jede Textur, die ein Modell im Paket nennt, im Paket oder in Skyrims eigenen BSA-Archiven liegt.
Fehlende Texturen zeigt das Spiel lila an. Aufruf: check_textures.py <paket-ordner> [--list]
Exit 1, wenn eine Textur fehlt, die nicht in KNOWN steht. Im Build nach fix_textures.py.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nifpatch, bsa

pkg = sys.argv[1]
D = r'C:\Steam\steamapps\common\Skyrim Special Edition\Data'
vanilla = set()
for b in os.listdir(D):
    lb = b.lower()
    if lb.endswith('.bsa') and lb.startswith(('skyrim - ', 'dawnguard', 'dragonborn', 'hearthfires', 'update')):
        vanilla |= set(bsa.BSA(os.path.join(D, b)).files)
have = set()
for dp, _, fn in os.walk(pkg):
    for f in fn:
        have.add(os.path.relpath(os.path.join(dp, f), pkg).lower().replace('/', '\\'))

# Parallax maps of the battering ram: Skyrim has no such files. Only read with a parallax shader; open point
# (look at the ram in game). Everything else missing fails the build.
KNOWN = {'textures\\architecture\\windhelm\\whlogend_p.dds', 'textures\\architecture\\windhelm\\whwoodbaseinterior01_p.dds'}
missing = {}
absolute = {}
bad_nif = []
for dp, _, fn in os.walk(os.path.join(pkg, 'meshes')):
    for f in fn:
        if not f.lower().endswith('.nif'): continue
        p = os.path.join(dp, f)
        try:
            nif = nifpatch.read(p)
            sets = nif.texsets()
        except Exception as ex:
            bad_nif.append((p, str(ex)[:60])); continue
        for _, paths in sets:
            for t in paths:
                if not t: continue
                k = t.lower().replace('/', '\\').lstrip('\\')
                if ':' in k and '\\textures\\' in k:   # absolute path from the author's machine
                    absolute.setdefault(os.path.relpath(p, pkg), set()).add(t)
                    k = k[k.rindex('\\textures\\') + 1:]
                if k.startswith('data\\'): k = k[5:]
                if not k.startswith('textures\\'): k = 'textures\\' + k
                if k not in have and k not in vanilla:
                    missing.setdefault(k, set()).add(os.path.relpath(p, pkg))

print('check_textures: %d Texturen fehlen, %d Modelle nicht lesbar, %d Modelle mit absoluten Pfaden' % (
    len(missing), len(bad_nif), len(absolute)))
for m in sorted(absolute): print('  ABSOLUT', m)
for k in sorted(missing):
    print('  FEHLT', k, '<-', ', '.join(sorted(missing[k])[:3]), '...' if len(missing[k]) > 3 else '')
if '--list' in sys.argv:
    for p, e in bad_nif: print('  NICHT LESBAR', p, e)
sys.exit(1 if set(missing) - KNOWN else 0)
