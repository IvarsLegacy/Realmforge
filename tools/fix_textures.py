"""Texturen, die Galvatrons Modelle nennen, die es aber nie gab (im Spiel lila), auf Skyrims eigene umstellen.
Laeuft im Build auf dem fertigen Paketordner, nach den eigenen Zelten und Bannern. Aendert nur Texturpfade
(nifpatch, jedes andere Byte bleibt). Aufruf: fix_textures.py <paket-ordner>

- Saegen und Spitzhacken je Material (18): Skyrims Saege bzw. Spitzhacke. Die Werkzeuge sehen dadurch je Material
  gleich aus, statt lila.
- Material-Flaechen der Ausruestungskisten (5): Skyrims Barren des naechsten Materials.
- Kommode (Tippfehler "commo") und SMIM-Apfel: Skyrims eigene.
- Absolute Pfade von Galvatrons Rechner (z. B. "f:\\steam library f\\...\\textures\\..."): ab "textures\\".
check_textures.py prueft danach, dass nichts mehr fehlt.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nifpatch

INGOT = {'daedric': 'ingotebony01', 'dragon': 'ingotsilver01', 'ebony': 'ingotebony01', 'elven': 'ingotmoonstone01',
         'glass': 'ingotquicksilver01'}


def fix(path):
    k = path.replace('/', '\\')
    low = k.lower()
    if ':' in low and '\\textures\\' in low:
        k = k[low.rindex('\\textures\\') + 1:]; low = k.lower()
    m = re.fullmatch(r'textures\\conquest of skyrim\\equipment\\lumber\\saw01_\w+\.dds', low)
    if m: return 'textures\\clutter\\common\\Saw01.dds'
    m = re.fullmatch(r'textures\\conquest of skyrim\\equipment\\mining\\pickaxe01_\w+\.dds', low)
    if m: return 'textures\\clutter\\common\\PickAxe01.dds'
    m = re.fullmatch(r'textures\\conquest of skyrim\\materials\\(\w+)\.dds', low)
    if m and m.group(1) in INGOT: return 'textures\\clutter\\%s.dds' % INGOT[m.group(1)]
    if low == 'textures\\clutter\\commo\\dresser01.dds': return 'textures\\clutter\\common\\Dresser01.dds'
    if low == 'textures\\smim\\clutter\\food\\apple01_semi-circle-uv.dds': return 'textures\\clutter\\food\\Apple01.dds'
    if low == 'textures\\smim\\clutter\\food\\apple01_semi-circle-uv_n.dds': return 'textures\\clutter\\food\\Apple01_n.dds'
    return k


def main(pkg):
    n_files = n_paths = 0
    for dp, _, fn in os.walk(os.path.join(pkg, 'meshes')):
        for f in fn:
            if not f.lower().endswith('.nif'): continue
            p = os.path.join(dp, f)
            try:
                nif = nifpatch.read(p); sets = nif.texsets()
            except Exception:
                continue  # not readable by nifpatch: check_textures lists these with --list
            changed = False
            for i, paths in sets:
                new = [fix(t) if t else t for t in paths]
                if new != paths:
                    nif.set_textures(i, new); changed = True
                    n_paths += sum(a != b for a, b in zip(new, paths))
            if changed:
                nif.write(p); n_files += 1
    print('fix_textures: %d Pfade in %d Modellen umgestellt' % (n_paths, n_files))


if __name__ == '__main__':
    main(sys.argv[1])
