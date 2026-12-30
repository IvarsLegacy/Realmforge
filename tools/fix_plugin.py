"""Aenderungen am Conquest-Plugin, die nicht im Creation Kit gemacht werden (im Build, auf dem Paket-Plugin).
Aufruf: fix_plugin.py <plugin.esp>

1. Leere Zufallslisten als Gesichts-/Koerpervorlage (0.1.1, Meldung "Reqtificator"):
   Truppen und Siedler holen ihr Aussehen ("Use Traits") aus fuenf Zufallslisten, die das Plugin leer laesst; die
   Skripte fuellen sie erst im Spiel (CS_FactionMajor: Revert, dann AddForm je erlaubter Rasse). Patcher wie
   Reqtificator (Requiem) oder Synthesis-Patcher loesen die Vorlage auf, finden keinen Eintrag und brechen ab
   ("Object reference not set to an instance of an object" bei CS_TroopFactionPlayer00Soldier).
   Jede dieser Listen bekommt einen Platzhalter auf Stufe 30000 (CS_RaceImperialMale2). Das Spiel waehlt nur
   Eintraege bis zur Spielerstufe, also nie den Platzhalter, solange das Skript echte Eintraege (Stufe 1)
   hineingelegt hat. Revert() setzt die Liste auf den Plugin-Stand zurueck, der Platzhalter bleibt also, schadet
   aber nicht. 30000 statt 65535, damit die Stufe auch als vorzeichenbehaftete Zahl positiv bleibt.

2. Skript-Eigenschaften ins Leere (0.1.1, Creation-Kit-Warnungen "Property ... pointing at an invalid object"):
   In Current hat Galvatron Formen (CS_SettlementWorkersQuest, Rezept-Ergebnisse, Bauteil-Truhen ...) und die
   Jarl-/Verwalter-/Huscarl-Aliase von CS_FactionGovernment geloescht, die Eigenschaften aber stehen lassen. Das Spiel
   liest dort None; die Skripte, die sie wirklich benutzten, sind in port_cos_fixes.py umgestellt. Hier wird der Wert
   auf "leer" gesetzt (FormID 0, Alias -1, gleiche Laenge), damit der CK nicht mehr warnt. Im Spiel aendert sich nichts.

3. Pflicht-Aliase ohne Fuellart (0.1.1, CK: "Alias N is non-optional and Forced to NONE. This quest cannot start"):
   9 Orts-Aliase in Quests, die nie gestartet werden: die alte Stadtverwaltung CS_CityManagement und ein Regiment
   (Start in Current auskommentiert) sowie die Stadt-Ereignisse Dieb/Hinrichtung/Religion/Protest (der Ereignis-Manager
   CS_CityEventManagerScript haengt an keinem Objekt, auch nicht in 0.3.9). Sie werden "optional" (FNAM-Bit 0x2,
   gleiche Laenge); da niemand die Quests startet, aendert sich im Spiel nichts.

4. Nicht persistente Patrouillen-Markierung (0.1.1, CK: "should be persistent but is not"):
   CS_PatrolIdleMarker 055619D1 (Wildnis 40,-14) ist mit der persistenten Markierung 055619CF verknuepft (Patrouillen-
   Schleife). Ist ihre Zelle nicht geladen, findet die Patrouille den Punkt nicht. Sie wird persistent und wandert,
   wie beim Speichern im CK, in die persistente Zelle von Tamriel (00000D74); die dann leeren Gruppen fallen weg.
"""
import struct, sys, zlib

PLACEHOLDER_EDID = b'CS_RaceImperialMale2'
LEVEL = 30000

path = sys.argv[1]
d = open(path, 'rb').read()
hsz = struct.unpack_from('<I', d, 4)[0]
hdr = d[24:24 + hsz]
nmast, o = 0, 0
while o < len(hdr):
    t = hdr[o:o + 4]; s = struct.unpack_from('<H', hdr, o + 4)[0]
    nmast += t == b'MAST'; o += 6 + s


def subs(raw):
    o = 0
    while o < len(raw):
        t = raw[o:o + 4]; s = struct.unpack_from('<H', raw, o + 4)[0]
        yield o, t, raw[o + 6:o + 6 + s]; o += 6 + s


# pass 1: records, empty lists, which lists serve as traits templates, placeholder form id
recs = {}
forms, aliases = set(), {}  # own forms that exist (not deleted), aliases per quest
def scan(off, end):
    while off < end:
        t = d[off:off + 4]; sz = struct.unpack_from('<I', d, off + 4)[0]
        if t == b'GRUP': scan(off + 24, off + sz); off += sz; continue
        fl, fid = struct.unpack_from('<II', d, off + 8)
        data = d[off + 24:off + 24 + sz]
        if not fl & 0x20:
            forms.add(fid)
        if t in (b'NPC_', b'LVLN', b'QUST'):
            recs[fid] = (t, zlib.decompress(data[4:]) if fl & 0x40000 else data)
        if t == b'QUST':
            aliases[fid] = {struct.unpack('<I', sd[:4])[0] for _, st, sd in subs(recs[fid][1]) if st in (b'ALST', b'ALLS')}
        off += 24 + sz
scan(24 + hsz, len(d))
edid = {f: next((sd.rstrip(b'\0') for _, st, sd in subs(r) if st == b'EDID'), b'') for f, (t, r) in recs.items()}
placeholder = next(f for f, e in edid.items() if e == PLACEHOLDER_EDID and recs[f][0] == b'NPC_')
empty = {f for f, (t, r) in recs.items() if t == b'LVLN' and not any(st == b'LVLO' for _, st, _ in subs(r))}
targets = set()
for f, (t, r) in recs.items():
    if t != b'NPC_': continue
    acbs = next((sd for _, st, sd in subs(r) if st == b'ACBS'), None)
    tplt = next((struct.unpack('<I', sd)[0] for _, st, sd in subs(r) if st == b'TPLT'), None)
    if tplt in empty and acbs and struct.unpack_from('<H', acbs, 18)[0] & 1:
        targets.add(tplt)


def fill(raw):
    out = bytearray()
    for _, st, sd in subs(raw):
        if st == b'LLCT': continue
        out += st + struct.pack('<H', len(sd)) + sd
    out += b'LLCT' + struct.pack('<H', 1) + b'\x01'
    out += b'LVLO' + struct.pack('<H', 12) + struct.pack('<HHIHH', LEVEL, 0, placeholder, 1, 0)
    return bytes(out)


def dangling(f, al):
    if f == 0: return False
    if f >> 24 == nmast and f not in forms: return True
    return al >= 0 and f in aliases and al not in aliases[f]


nulled = []
def clean_vmad(rec, sd):
    """Null object properties of the script section that point at a missing form or alias (same length)."""
    b = bytearray(sd); ver, fmt, cnt = struct.unpack_from('<hhH', b, 0); o = 6
    def ws(o): return o + 2 + struct.unpack_from('<H', b, o)[0]
    def obj(o):
        if fmt == 1: f, al = struct.unpack_from('<Ih', b, o)
        else: _, al, f = struct.unpack_from('<hhI', b, o)
        if dangling(f, al):
            struct.pack_into('<IhH' if fmt == 1 else '<hhI', b, o, *((0, -1, 0) if fmt == 1 else (0, -1, 0)))
            nulled.append('%s %08X' % (rec, f))
        return o + 8
    for _ in range(cnt):
        o = ws(o) + 1; pc = struct.unpack_from('<H', b, o)[0]; o += 2
        for _ in range(pc):
            o = ws(o); pt = b[o]; o += 1 + (ver >= 4)
            if pt == 0: pass  # None, no data
            elif pt == 1: o = obj(o)
            elif pt == 2: o = ws(o)
            elif pt in (3, 4): o += 4
            elif pt == 5: o += 1
            elif pt == 11:
                n = struct.unpack_from('<I', b, o)[0]; o += 4
                for _ in range(n): o = obj(o)
            elif pt == 12:
                n = struct.unpack_from('<I', b, o)[0]; o += 4
                for _ in range(n): o = ws(o)
            elif pt in (13, 14): o += 4 + 4 * struct.unpack_from('<I', b, o)[0]
            elif pt == 15: o += 4 + struct.unpack_from('<I', b, o)[0]
            else: sys.exit('fix_plugin: unbekannter Eigenschaftstyp %d in %s' % (pt, rec))
    return bytes(b)


FILL = {b'ALFR', b'ALUA', b'ALFA', b'ALEQ', b'ALFE', b'ALCO', b'ALNA', b'ALFL', b'ALFD', b'CTDA', b'ALRT'}
optional = []
def clean(raw, rec):
    out = bytearray(raw); alias = None
    for o, st, sd in subs(raw):
        if st == b'VMAD':
            out[o + 6:o + 6 + len(sd)] = clean_vmad(rec, sd)
        if rec.startswith('QUST'):
            if st in (b'ALST', b'ALLS'): alias = {'id': struct.unpack('<I', sd[:4])[0], 'fill': False, 'fnam': None}
            elif alias is not None:
                if st == b'FNAM': alias['fnam'] = o + 6
                elif st in FILL: alias['fill'] = True
                elif st == b'ALED':
                    f = alias['fnam']
                    if f is not None and not alias['fill'] and not out[f] & 2:
                        out[f] |= 2; optional.append('%s Alias %d' % (rec, alias['id']))
                    alias = None
    return bytes(out)


PERSIST = {0x055619D1: 0x00000D74}  # ref -> persistent cell it moves to
moved, persisted = {}, []
def find_moved(off, end):
    while off < end:
        t = d[off:off + 4]; sz = struct.unpack_from('<I', d, off + 4)[0]
        if t == b'GRUP': find_moved(off + 24, off + sz); off += sz; continue
        fl, fid = struct.unpack_from('<II', d, off + 8)
        if t == b'REFR' and fid in PERSIST:
            if fl & 0x400: sys.exit('fix_plugin: %08X ist schon persistent' % fid)
            rec = bytearray(d[off:off + 24 + sz]); struct.pack_into('<I', rec, 8, fl | 0x400)
            moved.setdefault(PERSIST[fid], []).append(bytes(rec)); persisted.append('%08X' % fid)
        off += 24 + sz
find_moved(24 + hsz, len(d))


changed = []
def walk(off, end):
    out = bytearray()
    while off < end:
        t = d[off:off + 4]; sz = struct.unpack_from('<I', d, off + 4)[0]
        if t == b'GRUP':
            inner = walk(off + 24, off + sz)
            label, gtype = struct.unpack_from('<Ii', d, off + 8)
            if gtype == 8 and label in moved:  # persistent children of that cell
                inner += b''.join(moved.pop(label))
            if not inner and sz > 24:
                off += sz; continue  # became empty: only held the moved reference
            h = bytearray(d[off:off + 24]); struct.pack_into('<I', h, 4, 24 + len(inner))
            out += h + inner; off += sz; continue
        h = bytearray(d[off:off + 24]); data = d[off + 24:off + 24 + sz]
        fl, fid = struct.unpack_from('<II', h, 8)
        if t == b'REFR' and fid in PERSIST:
            off += 24 + sz; continue
        if t == b'LVLN' and fid in targets:
            new = fill(recs[fid][1])
            data = struct.pack('<I', len(new)) + zlib.compress(new) if fl & 0x40000 else new
            struct.pack_into('<I', h, 4, len(data)); changed.append(edid[fid].decode())
        elif b'VMAD' in data or fl & 0x40000 or t == b'QUST':
            raw = zlib.decompress(data[4:]) if fl & 0x40000 else data
            if t == b'QUST' or any(st == b'VMAD' for _, st, _ in subs(raw)):
                new = clean(raw, '%s %08X' % (t.decode(), fid))
                if new != raw:
                    data = struct.pack('<I', len(new)) + zlib.compress(new) if fl & 0x40000 else new
                    struct.pack_into('<I', h, 4, len(data))
        out += h + data; off += 24 + sz
    return bytes(out)


body = walk(24 + hsz, len(d))
open(path, 'wb').write(d[:24 + hsz] + body)
print('fix_plugin: Platzhalter %08X in %d leeren Vorlagen-Listen: %s' % (placeholder, len(changed), ', '.join(sorted(changed))))
if len(changed) != 5: sys.exit('fix_plugin: erwartet 5 Listen')
print('fix_plugin: %d Skript-Eigenschaften ins Leere auf leer gesetzt' % len(nulled))
if not 50 <= len(nulled) <= 120: sys.exit('fix_plugin: unerwartete Zahl leerer Eigenschaften: %d' % len(nulled))
print('fix_plugin: %d Pflicht-Aliase ohne Fuellart optional: %s' % (len(optional), ', '.join(optional)))
if len(optional) != 9: sys.exit('fix_plugin: erwartet 9 Aliase ohne Fuellart')
print('fix_plugin: persistent gemacht: %s' % ', '.join(persisted))
if len(persisted) != len(PERSIST) or moved: sys.exit('fix_plugin: persistente Zelle nicht gefunden: %s' % moved)
