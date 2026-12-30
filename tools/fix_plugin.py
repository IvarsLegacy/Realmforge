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
def scan(off, end):
    while off < end:
        t = d[off:off + 4]; sz = struct.unpack_from('<I', d, off + 4)[0]
        if t == b'GRUP': scan(off + 24, off + sz); off += sz; continue
        fl, fid = struct.unpack_from('<II', d, off + 8)
        data = d[off + 24:off + 24 + sz]
        if t in (b'NPC_', b'LVLN'):
            recs[fid] = (t, zlib.decompress(data[4:]) if fl & 0x40000 else data)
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


changed = []
def walk(off, end):
    out = bytearray()
    while off < end:
        t = d[off:off + 4]; sz = struct.unpack_from('<I', d, off + 4)[0]
        if t == b'GRUP':
            inner = walk(off + 24, off + sz)
            h = bytearray(d[off:off + 24]); struct.pack_into('<I', h, 4, 24 + len(inner))
            out += h + inner; off += sz; continue
        h = bytearray(d[off:off + 24]); data = d[off + 24:off + 24 + sz]
        fl, fid = struct.unpack_from('<II', h, 8)
        if t == b'LVLN' and fid in targets:
            new = fill(recs[fid][1])
            data = struct.pack('<I', len(new)) + zlib.compress(new) if fl & 0x40000 else new
            struct.pack_into('<I', h, 4, len(data)); changed.append(edid[fid].decode())
        out += h + data; off += 24 + sz
    return bytes(out)


body = walk(24 + hsz, len(d))
open(path, 'wb').write(d[:24 + hsz] + body)
print('fix_plugin: Platzhalter %08X in %d leeren Vorlagen-Listen: %s' % (placeholder, len(changed), ', '.join(sorted(changed))))
if len(changed) != 5: sys.exit('fix_plugin: erwartet 5 Listen')
