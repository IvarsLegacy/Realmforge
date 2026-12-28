"""Realmforge: own war camp tents and banners instead of the third-party ones Conquest of Skyrim used.

Conquest of Skyrim pointed at tents by Simdrew (12 colours) and heraldry banners by Incaendo, which Galvatron could not
release. The plugin keeps its model paths; this script fills every one of them with our own files, so nothing else changes:

  tents    meshes\\conquest of skyrim\\tents\\imperial\\<colour> tents\\*.nif
           = Skyrim's own imperial tents (architecture\\tents), only the diffuse texture points to our recoloured copy.
  banners  meshes\\conquest of skyrim\\banners\\incaendo_bannerNN.nif, *bannerlmid01.nif, hold_banner00.nif
           = Skyrim's own banner (clutter\\banners\\genericbannerred01.nif) with our own heraldry (or Markarth's banner).
  Galvatron's holdable banners, map flags and empty banners stay; they only get their texture paths moved to ours.

Our textures: textures\\realmforge\\banners\\rf_bannerNN.dds (62 designs drawn here from simple heraldry on Skyrim's
banner cloth) and textures\\realmforge\\tents\\<colour>\\*.dds (Skyrim's tent canvas, recoloured).
Everything is written to assets-own\\ (Data layout); build.ps1 copies it into the package.

    py -3.11 tools\\own_assets.py            build all
    py -3.11 tools\\own_assets.py --sheet    also write assets-own-preview.jpg (all banners and tents)
Reads Skyrim's archives read-only. Needs numpy and Pillow (py -3.11 has them) and texconv.
"""
import glob, math, os, re, shutil, subprocess, sys, tempfile

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(HERE, '..'))
COS = os.path.join(PROJ, 'upstream', 'Conquest of Skyrim Current')
OUT = os.path.join(PROJ, 'assets-own')
GAME_DATA = os.environ.get('RF_VANILLA_DATA', r'C:\Steam\steamapps\common\Skyrim Special Edition\Data')
TEXCONV = os.environ.get('RF_TEXCONV', r'C:\DynDOLOD\Edit Scripts\Texconvx64.exe')
sys.path.insert(0, HERE)
import bsa          # noqa: E402  (read-only BSA reader)
import nifpatch     # noqa: E402  (changes texture paths only, every other byte stays)

BANNER_DIR = 'textures\\realmforge\\banners\\'
TENT_DIR = 'textures\\realmforge\\tents\\'
VAN_BANNER_NIF = 'meshes\\clutter\\banners\\genericbannerred01.nif'
VAN_BANNER_N = 'textures\\clutter\\GenericBanner01_n.dds'
VAN_TENTS = {'smallimperialtent.nif': ('meshes\\architecture\\tents\\smallimperialtent.nif', 'smallimperialtent'),
             'largeimperialtent01.nif': ('meshes\\architecture\\tents\\largeimperialtent01.nif', 'largeimperialtent')}
# The three Dragonborn banners of the original are player banners 60-62 (CS_PlayerBannerFlag60-62).
SPECIAL = {'blackdragonbornsbannerlmid01.nif': 60, 'purplesbannerlmid01.nif': 61, 'whitedragonbornsbannerlmid01.nif': 62}
SPECIAL_TEX = {'blackdragonbornsbanner01.dds': 60, 'dragonbornempiresbanner01.dds': 61, '2whitedragonbornsbanner01.dds': 62}

_arcs = None


def vanilla(rel):
    global _arcs
    rel = rel.lower()
    if _arcs is None:
        _arcs = [bsa.BSA(f) for f in sorted(glob.glob(os.path.join(GAME_DATA, 'Skyrim - *.bsa')))]
    for a in _arcs:
        if rel in a.files:
            return a.read(rel)
    raise SystemExit('not in the vanilla archives: ' + rel)


def vanilla_rgba(rel):
    tmp = tempfile.mkdtemp()
    src = os.path.join(tmp, os.path.basename(rel)); open(src, 'wb').write(vanilla(rel))
    subprocess.run([TEXCONV, '-nologo', '-ft', 'png', '-y', '-o', tmp, src], check=True, capture_output=True)
    a = np.asarray(Image.open(os.path.splitext(src)[0] + '.png').convert('RGBA'), np.float32) / 255.0
    shutil.rmtree(tmp)
    return a


def save_dds(rel, rgba, fmt):
    dst = os.path.join(OUT, os.path.dirname(rel)); os.makedirs(dst, exist_ok=True)
    tmp = tempfile.mkdtemp(); tga = os.path.join(tmp, os.path.splitext(os.path.basename(rel))[0] + '.tga')
    im = Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')
    (im if fmt == 'BC3_UNORM' else im.convert('RGB')).save(tga)
    r = subprocess.run([TEXCONV, '-nologo', '-f', fmt, '-m', '0', '-y', '-o', dst, tga], capture_output=True, text=True)
    shutil.rmtree(tmp)
    if r.returncode != 0:
        raise SystemExit('texconv: ' + r.stdout + r.stderr)


def write_nif(rel_mesh, nif):
    p = os.path.join(OUT, rel_mesh); os.makedirs(os.path.dirname(p), exist_ok=True); nif.write(p)


# ---------------------------------------------------------------- heraldry
TINCT = {  # name: rgb (dyed cloth, not paint)
    'gules': (0.58, 0.09, 0.08), 'azure': (0.12, 0.24, 0.55), 'vert': (0.13, 0.38, 0.17), 'sable': (0.07, 0.07, 0.08),
    'purpure': (0.38, 0.14, 0.45), 'or': (0.85, 0.66, 0.18), 'argent': (0.86, 0.85, 0.80), 'tenne': (0.72, 0.36, 0.10),
    'sanguine': (0.36, 0.08, 0.10), 'brun': (0.36, 0.24, 0.14), 'celeste': (0.40, 0.62, 0.78)}
COLOURS = ['gules', 'azure', 'vert', 'sable', 'purpure', 'tenne', 'sanguine', 'brun', 'celeste']
METALS = ['or', 'argent']
FIELDS = ['plain', 'pale', 'fess', 'quarterly', 'bend', 'chevron', 'cross', 'saltire', 'chief', 'bordure', 'pile', 'paly']
CHARGES = [None, 'roundel', 'lozenge', 'mullet', 'crescent', 'tower', 'sword', 'crown']


def designs():
    """62 distinct banners: field colour, metal, division, charge. Deterministic, so every build gives the same set."""
    out = []; seen = set(); k = 0
    while len(out) < 62:
        c = COLOURS[k % len(COLOURS)]
        m = METALS[(k // len(COLOURS)) % 2]
        f = FIELDS[(k * 5 + k // 9) % len(FIELDS)]
        ch = CHARGES[(k * 3 + k // 12) % len(CHARGES)]
        if f == 'plain' and ch is None:
            ch = 'mullet'
        key = (c, m, f, ch)
        if key not in seen:
            seen.add(key); out.append(key)
        k += 1
    # the three former Dragonborn banners keep their colour idea: black, purple, white
    out[59] = ('sable', 'argent', 'bordure', 'crown')
    out[60] = ('purpure', 'or', 'plain', 'crown')
    out[61] = ('argent', 'sable', 'saltire', 'crown')
    return out


def star(cx, cy, r, n=5, inner=0.42, rot=-90):
    pts = []
    for i in range(2 * n):
        a = math.radians(rot + i * 180.0 / n); rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def draw_design(d, w, h, x0):
    """mask image: 0 = field colour, 1 = metal (and charge in the contrasting tincture)."""
    c, m, f, ch = d
    im = Image.new('L', (w, h), 0); g = ImageDraw.Draw(im)
    x1 = w; cw = x1 - x0; cx = x0 + cw / 2.0
    top, bot = int(h * 0.04), int(h * 0.86)          # visible face of the banner (the bottom is tattered)
    fh = bot - top; cy = top + fh * 0.42
    if f == 'pale':
        g.rectangle([x0 + cw / 2, 0, x1, h], fill=255)
    elif f == 'fess':
        g.rectangle([x0, top + fh * 0.5, x1, h], fill=255)
    elif f == 'quarterly':
        g.rectangle([x0 + cw / 2, 0, x1, top + fh * 0.45], fill=255); g.rectangle([x0, top + fh * 0.45, x0 + cw / 2, h], fill=255)
    elif f == 'bend':
        g.polygon([(x0, top + fh * 0.05), (x0 + cw * 0.22, top), (x1, top + fh * 0.72), (x1, top + fh * 0.85)], fill=255)
    elif f == 'chevron':
        g.polygon([(x0, top + fh * 0.78), (cx, top + fh * 0.38), (x1, top + fh * 0.78), (x1, top + fh * 0.92),
                   (cx, top + fh * 0.52), (x0, top + fh * 0.92)], fill=255)
    elif f == 'cross':
        g.rectangle([cx - cw * 0.09, 0, cx + cw * 0.09, h], fill=255); g.rectangle([x0, cy - cw * 0.09, x1, cy + cw * 0.09], fill=255)
    elif f == 'saltire':
        g.line([(x0, top), (x1, top + fh * 0.84)], fill=255, width=int(cw * 0.16))
        g.line([(x1, top), (x0, top + fh * 0.84)], fill=255, width=int(cw * 0.16))
    elif f == 'chief':
        g.rectangle([x0, 0, x1, top + fh * 0.22], fill=255)
    elif f == 'bordure':
        g.rectangle([x0, 0, x1, h], fill=255); b = cw * 0.11
        g.rectangle([x0 + b, top + b, x1 - b, h], fill=0)
    elif f == 'pile':
        g.polygon([(x0 + cw * 0.12, 0), (x1 - cw * 0.12, 0), (cx, top + fh * 0.75)], fill=255)
    elif f == 'paly':
        for i in range(1, 6, 2):
            g.rectangle([x0 + cw * i / 6, 0, x0 + cw * (i + 1) / 6, h], fill=255)
    # charge: drawn in the tincture opposite to what lies under its centre
    if ch:
        cm = Image.new('L', (w, h), 0); q = ImageDraw.Draw(cm); r = cw * 0.24
        if ch == 'roundel':
            q.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
        elif ch == 'lozenge':
            q.polygon([(cx, cy - r * 1.35), (cx + r * 0.85, cy), (cx, cy + r * 1.35), (cx - r * 0.85, cy)], fill=255)
        elif ch == 'mullet':
            q.polygon(star(cx, cy, r * 1.25), fill=255)
        elif ch == 'crescent':
            q.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255); q.ellipse([cx - r * 0.8, cy - r * 1.25, cx + r * 0.8, cy + r * 0.35], fill=0)
        elif ch == 'tower':
            q.rectangle([cx - r * 0.6, cy - r * 0.7, cx + r * 0.6, cy + r * 1.1], fill=255)
            for i in range(3):
                q.rectangle([cx - r * 0.75 + i * r * 0.55, cy - r * 1.1, cx - r * 0.35 + i * r * 0.55, cy - r * 0.6], fill=255)
            q.rectangle([cx - r * 0.18, cy + r * 0.45, cx + r * 0.18, cy + r * 1.1], fill=0)
        elif ch == 'sword':
            q.polygon([(cx, cy - r * 1.6), (cx + r * 0.13, cy - r * 1.35), (cx + r * 0.13, cy + r * 0.7), (cx - r * 0.13, cy + r * 0.7),
                       (cx - r * 0.13, cy - r * 1.35)], fill=255)
            q.rectangle([cx - r * 0.6, cy + r * 0.7, cx + r * 0.6, cy + r * 0.86], fill=255)
            q.rectangle([cx - r * 0.09, cy + r * 0.86, cx + r * 0.09, cy + r * 1.3], fill=255)
            q.ellipse([cx - r * 0.17, cy + r * 1.28, cx + r * 0.17, cy + r * 1.6], fill=255)
        elif ch == 'crown':
            q.polygon([(cx - r, cy + r * 0.6), (cx - r, cy - r * 0.5), (cx - r * 0.5, cy), (cx, cy - r * 0.8), (cx + r * 0.5, cy),
                       (cx + r, cy - r * 0.5), (cx + r, cy + r * 0.6)], fill=255)
        under = im.getpixel((int(cx), int(cy))) > 127
        a = np.asarray(im, np.float32) / 255; b = np.asarray(cm, np.float32) / 255
        res = np.where(b > 0.5, 0.0 if under else 1.0, a)
        return res
    return np.asarray(im, np.float32) / 255


def make_banners():
    cloth = vanilla_rgba('textures\\clutter\\genericbanner01.dds')        # 512x1024, alpha = tattered holes
    h, w = cloth.shape[:2]; x0 = int(w * 45 / 512)                       # left strip: hem/rope, keep Skyrim's own
    lum = cloth[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    shade = np.clip(lum / max(lum[:, x0:].mean(), 1e-3), 0.25, 1.9)[..., None]
    rng = np.random.default_rng(7)
    ds = designs()
    for i, d in enumerate(ds, 1):
        mask = draw_design(d, w, h, x0)
        soft = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(__import__('PIL.ImageFilter', fromlist=['x']).GaussianBlur(1.2)), np.float32)[..., None] / 255
        col = np.array(TINCT[d[0]], np.float32) * (1 - soft) + np.array(TINCT[d[1]], np.float32) * soft
        rgb = np.clip(col * shade * 0.95, 0, 1)
        dirt = (rng.random((h // 64, w // 64)) * 0.10).astype(np.float32)
        dirt = np.asarray(Image.fromarray((dirt * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32)[..., None] / 255
        rgb = rgb * (1 - dirt)
        out = cloth.copy(); out[:, x0:, :3] = rgb[:, x0:]
        out[..., 3] = 1.0   # Skyrim's alpha here is a soft wear map, not a hole mask: in game it shows as grey spots (test 28.12.)
        save_dds(BANNER_DIR + 'rf_banner%02d.dds' % i, out, 'BC3_UNORM')
    return ds


# ---------------------------------------------------------------- tents
TENT_COLOURS = {  # Conquest of Skyrim's 12 tent colours (folder name: target canvas colour)
    'aqua': (0.22, 0.55, 0.55), 'black': (0.11, 0.11, 0.12), 'blue': (0.16, 0.26, 0.52), 'brown': (0.36, 0.24, 0.14),
    'dark green': (0.12, 0.27, 0.14), 'green': (0.25, 0.46, 0.20), 'orange': (0.74, 0.40, 0.12), 'pink': (0.74, 0.42, 0.52),
    'purple': (0.36, 0.17, 0.44), 'red': (0.56, 0.11, 0.09), 'white': (0.82, 0.80, 0.74), 'yellow': (0.80, 0.66, 0.22)}


def canvas_mask(rgb):
    """1 on the tent's tan canvas, 0 on grey wood, iron, rope and the silver dragon."""
    mx = rgb.max(-1); mn = rgb.min(-1); sat = (mx - mn) / np.maximum(mx, 1e-3)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    warm = np.clip((r - b) * 6.0, 0, 1) * np.clip((g - b + 0.02) * 6.0, 0, 1)
    m = np.clip((sat - 0.12) * 6.0, 0, 1) * warm * np.clip((mx - 0.12) * 5.0, 0, 1)
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(__import__('PIL.ImageFilter', fromlist=['x']).GaussianBlur(2)), np.float32) / 255


def make_tents():
    for base in ('smallimperialtent', 'largeimperialtent'):
        src = vanilla_rgba('textures\\architecture\\tents\\%s.dds' % base)
        rgb = src[..., :3]; m = canvas_mask(rgb)[..., None]
        lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
        ref = float((lum * m[..., 0]).sum() / max(m.sum(), 1))
        shade = (lum / max(ref, 1e-3))[..., None]
        for name, col in TENT_COLOURS.items():
            tint = np.clip(np.array(col, np.float32) * shade, 0, 1)
            out = src.copy(); out[..., :3] = rgb * (1 - m) + tint * m
            save_dds(TENT_DIR + '%s\\%s.dds' % (name, base), out, 'BC1_UNORM')


# ---------------------------------------------------------------- meshes
def mesh_paths(sub):
    root = os.path.join(COS, 'meshes', 'conquest of skyrim', sub)
    return [os.path.relpath(os.path.join(dp, f), os.path.join(COS)) for dp, _, fs in os.walk(root) for f in fs if f.lower().endswith('.nif')]


def make_meshes():
    # tents: only the imperial ones are used by the plugin (CS_Tent*/CS_PlacementTent*)
    van = {k: nifpatch.Nif(vanilla(v[0])) for k, v in VAN_TENTS.items()}
    for colour in TENT_COLOURS:
        for fname, (vpath, tex) in VAN_TENTS.items():
            n = nifpatch.Nif(van[fname].data)
            (i, paths), = n.texsets()
            paths = list(paths); paths[0] = TENT_DIR + '%s\\%s.dds' % (colour, tex)
            n.set_textures(i, paths)
            write_nif('meshes\\conquest of skyrim\\tents\\imperial\\%s tents\\%s' % (colour, fname), n)
    # banners
    vb = vanilla(VAN_BANNER_NIF)
    for rel in mesh_paths('banners'):
        f = os.path.basename(rel).lower()
        m = re.fullmatch(r'incaendo_banner(\d+)\.nif', f)
        if m or f in SPECIAL or f == 'hold_banner00.nif':
            n = nifpatch.Nif(vb); (i, paths), = n.texsets(); paths = list(paths)
            if f == 'hold_banner00.nif':
                paths[0] = 'textures\\clutter\\CityBannerMarkarth01.dds'          # Skyrim's own Markarth banner
            else:
                paths[0] = BANNER_DIR + 'rf_banner%02d.dds' % (int(m.group(1)) if m else SPECIAL[f])
            paths[1] = VAN_BANNER_N
            n.set_textures(i, paths); write_nif(rel, n)
    # Galvatron's own meshes (holdable banners, empty banners, map flags): move third-party texture paths to ours
    for rel in mesh_paths('banners') + mesh_paths('map'):
        f = os.path.basename(rel).lower()
        if re.fullmatch(r'incaendo_banner\d+\.nif', f) or f in SPECIAL or f == 'hold_banner00.nif':
            continue
        n = nifpatch.Nif(open(os.path.join(COS, rel), 'rb').read()); changed = False
        for i, paths in n.texsets():
            new = []
            for p in paths:
                q = p.lower(); mm = re.fullmatch(r'textures\\incaendo\\banners\\incaendo_banner(\d+)\.dds', q)
                if mm:
                    p = BANNER_DIR + 'rf_banner%02d.dds' % int(mm.group(1)); changed = True
                elif q.startswith('textures\\conquest of skyrim\\banners\\'):
                    b = q.rsplit('\\', 1)[1]
                    if b in SPECIAL_TEX:
                        p = BANNER_DIR + 'rf_banner%02d.dds' % SPECIAL_TEX[b]
                    elif b == 'sbanner01_n.dds':
                        p = 'textures\\architecture\\solitude\\SBanner01_n.dds'
                    elif b == 'mrkbanner01.dds':
                        p = 'textures\\clutter\\CityBannerMarkarth01.dds'
                    else:
                        raise SystemExit('unknown third-party texture in %s: %s' % (rel, p))
                    changed = True
                elif q.startswith('textures\\incaendo') or 'tents' in q:
                    raise SystemExit('unknown third-party texture in %s: %s' % (rel, p))
                new.append(p)
            n.set_textures(i, new)
        if changed or 'banners' in rel.lower():      # banners\ is not copied from upstream any more: write every file
            write_nif(rel, n)


def check():
    """every texture any of our meshes names exists: in assets-own or in Skyrim's archives."""
    have = {os.path.relpath(os.path.join(dp, f), OUT).lower() for dp, _, fs in os.walk(OUT) for f in fs}
    bad = []; n = 0
    for rel in [r for r in have if r.endswith('.nif')]:
        nif = nifpatch.Nif(open(os.path.join(OUT, rel), 'rb').read()); n += 1
        for _, paths in nif.texsets():
            for p in paths:
                q = p.lower()
                if not q or q in have:
                    continue
                if 'incaendo' in q or 'conquest of skyrim' in q:
                    bad.append((rel, p)); continue
                try:
                    vanilla(q)
                except SystemExit:
                    bad.append((rel, p))
    if bad:
        for b in bad[:20]: print('MISSING', b)
        raise SystemExit('%d missing textures' % len(bad))
    print('check: %d meshes, all textures found' % n)


def sheet():
    tmp = tempfile.mkdtemp(); tiles = []
    for i in range(1, 63):
        p = os.path.join(OUT, BANNER_DIR, 'rf_banner%02d.dds' % i)
        subprocess.run([TEXCONV, '-nologo', '-ft', 'png', '-y', '-o', tmp, p], check=True, capture_output=True)
        im = Image.open(os.path.join(tmp, 'rf_banner%02d.png' % i)).convert('RGBA').resize((64, 128))
        bg = Image.new('RGBA', im.size, (40, 40, 40, 255)); bg.alpha_composite(im); tiles.append(bg.convert('RGB'))
    for c in TENT_COLOURS:
        p = os.path.join(OUT, TENT_DIR, c, 'largeimperialtent.dds')
        subprocess.run([TEXCONV, '-nologo', '-ft', 'png', '-y', '-o', tmp, p], check=True, capture_output=True)
        tiles.append(Image.open(os.path.join(tmp, 'largeimperialtent.png')).convert('RGB').resize((128, 128)).crop((0, 0, 64, 128)))
    cols = 16; rows = (len(tiles) + cols - 1) // cols
    s = Image.new('RGB', (cols * 66, rows * 130), (20, 20, 20))
    for k, t in enumerate(tiles):
        s.paste(t, ((k % cols) * 66, (k // cols) * 130))
    s.save(os.path.join(PROJ, 'assets-own-preview.jpg'), quality=88); shutil.rmtree(tmp)


if __name__ == '__main__':
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    make_banners(); make_tents(); make_meshes(); check()
    if '--sheet' in sys.argv:
        sheet()
    print('assets-own ready')
