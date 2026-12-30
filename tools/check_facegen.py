"""Build-Pruefung: Jede eigene Figur, die im Spiel ein Gesicht zeigt, braucht FaceGen.
Folgt Vorlagen (TPLT mit "Use Traits") und Zufallslisten (LVLN) bis zu der Figur, die das Gesicht liefert,
und meldet jede solche Figur ohne FaceGen-Datei. Anlass: schwarze Siedler-Gesichter (Nexus-Meldung 29.12.),
weil den CS_Race*-Gesichtsvorlagen FaceGen fehlte.
Aufruf: check_facegen.py <plugin.esp> <facegeom-ordner> [<facetint-ordner>]   Exit 1 bei fehlendem FaceGen.
"""
import struct, sys, zlib, os, collections

esp, fgdir = sys.argv[1], sys.argv[2]
tintdir = sys.argv[3] if len(sys.argv) > 3 else None
d = open(esp, 'rb').read()
hsz = struct.unpack_from('<I', d, 4)[0]
hdr = d[24:24 + hsz]
masters = []
o = 0
while o < len(hdr):
    t = hdr[o:o + 4]; s = struct.unpack_from('<H', hdr, o + 4)[0]
    if t == b'MAST': masters.append(hdr[o + 6:o + 6 + s].rstrip(b'\0').decode())
    o += 6 + s
nm = len(masters)

def subs(data):
    o = 0
    while o < len(data):
        t = data[o:o + 4]; s = struct.unpack_from('<H', data, o + 4)[0]
        yield t, data[o + 6:o + 6 + s]; o += 6 + s

npcs, lvln = {}, {}
def walk(off, end):
    while off < end:
        t = d[off:off + 4]; sz = struct.unpack_from('<I', d, off + 4)[0]
        if t == b'GRUP':
            walk(off + 24, off + sz); off += sz; continue
        fl, fid = struct.unpack_from('<II', d, off + 8)
        data = d[off + 24:off + 24 + sz]
        if t in (b'NPC_', b'LVLN'):
            raw = zlib.decompress(data[4:]) if fl & 0x40000 else data
            rec = {'edid': '', 'tplt': None, 'acbs': 0, 'tflags': 0, 'entries': [], 'race': None,
                   'hasface': False, 'hasnam9': False, 'hasqnam': False, 'hdpt': 0, 'ftst': None}
            for st, sd in subs(raw):
                if st == b'EDID': rec['edid'] = sd.rstrip(b'\0').decode('latin1')
                elif st == b'TPLT': rec['tplt'] = struct.unpack('<I', sd)[0]
                elif st == b'ACBS':
                    rec['acbs'] = struct.unpack_from('<I', sd)[0]; rec['tflags'] = struct.unpack_from('<H', sd, 18)[0]
                elif st == b'LVLO': rec['entries'].append(struct.unpack_from('<I', sd, 4)[0])
                elif st == b'RNAM': rec['race'] = struct.unpack('<I', sd)[0]
                elif st == b'NAM9': rec['hasnam9'] = True
                elif st == b'QNAM': rec['hasqnam'] = True
                elif st == b'PNAM': rec['hdpt'] += 1
                elif st == b'FTST': rec['ftst'] = struct.unpack('<I', sd)[0]
            (npcs if t == b'NPC_' else lvln)[fid] = rec
        off += 24 + sz
walk(hsz + 24, len(d))

own = lambda fid: fid >> 24 == nm
files = {f.lower() for f in os.listdir(fgdir)}
hasfg = lambda fid: ('%08x.nif' % (fid & 0xFFFFFF)) in files

def leaves(fid, seen=()):
    """Liste der NPCs, die tatsaechlich das Gesicht liefern."""
    if fid in seen: return []
    if fid in lvln:
        out = []
        for e in lvln[fid]['entries']: out += leaves(e, seen + (fid,))
        return out
    if fid in npcs:
        r = npcs[fid]
        if r['tplt'] and r['tflags'] & 1:   # Use Traits
            return leaves(r['tplt'], seen + (fid,))
        return [fid]
    return [fid]  # fremder Master (Vanilla) -> nicht unser Problem

bad = collections.defaultdict(set)
for fid, r in npcs.items():
    if not own(fid): continue
    for lf in set(leaves(fid)):
        if not own(lf): continue
        lr = npcs.get(lf)
        if lr is None: continue
        if not hasfg(lf):
            bad[lf].add(fid)

# Figuren ohne sichtbares Gesicht: Lager- und Hilfsfiguren (ManakinRace, nie sichtbar) und Tier-Truppen (kein FaceGen).
NO_FACE = {'CS_CraftingSelection', 'CS_StorageEquipmentFaction', 'CS_StorageEquipmentGuards', 'CS_StorageEquipmentWorkers',
           'CS_StorageFoodConsumption', 'CS_StorageFoodFaction', 'CS_StorageFoodReservesActor', 'CS_StorageMaterialsFaction',
           'CS_StorageTax', 'CS_StorageTransferActor', 'CS_StorageTreasury', 'CS_StorageWage',
           'CS_TroopFactionPlayer12Skeever', 'CS_TroopFactionPlayer13Wolf', 'CS_TroopFactionPlayer14SabreCat',
           'CS_TroopFactionPlayer15FrostbiteSpider', 'CS_TroopFactionPlayer16Bear', 'CS_TroopFactionPlayer17Troll',
           'CS_TroopFactionPlayer19Mammoth',
           # Rasse CS_DraugrRace (05506471) hat kein "FaceGen Head" (DATA-Flags 0x12208900), keine Kopfteile:
           # das Spiel nutzt hier kein FaceGen, und der CK exportiert dafuer auch keins.
           'CS_EncDraugr01Melee1HHeadM00', 'CS_EncDraugr01Melee1HHeadM01'}
missing = sorted(npcs[f]['edid'] for f in bad if npcs[f]['edid'] not in NO_FACE)
tints = set()
if tintdir:
    tints = {f.lower() for f in os.listdir(tintdir)}
    for f in os.listdir(fgdir):
        if f.lower().replace('.nif', '.dds') not in tints: missing.append('FaceTint fehlt zu ' + f)
print('check_facegen: %d NPC_, %d FaceGen-Dateien, %d Figuren ohne Gesicht ausgenommen, fehlend: %d' % (
    len(npcs), len(files), len(NO_FACE), len(missing)))
for m in missing: print('  FEHLT:', m)
sys.exit(1 if missing else 0)
