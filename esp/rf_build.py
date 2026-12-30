"""Realmforge - Realmforge.esp builder (ESL, master Skyrim.esm only; only new records, no vanilla record is changed).
0x800 SPEL lesser power "Realm"        0x801 MGEF script effect RF_RealmPowerEffect (opens the realm window)
0x802 QUST RF_Scheduler (start game enabled, RF_SchedulerScript: one game-time wake-up for the DLL scheduler)
0x803 QUST RF_MCM (start game enabled, RF_MCM extends SKI_ConfigBase: settings menu; the DLL calls OnGameReload after loads)
0x804 QUST RF_Dragons (dragon garrison, RF_DragonsScript)  0x805 SPEL lesser power "Command Dragons"  0x806 MGEF its effect
0x80A-0x80D MESG dragon menus  0x810-0x818 PACK orbit of dragon slot 0-8 around its post marker (alias 12-20)
The fixed IDs are used by Realmforge.dll (0x800 power). Pattern: BondedSteeds\\esp\\bs_build.py.
Usage: python rf_build.py [out.esp]"""
import os, struct, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # esplib.py lies next to this script
from esplib import Plugin, zs, vmad

# vanilla records come from the unchanged test copy (handbook 3: Skyrim's own files only from the original archives/masters)
SKYRIM = r'Y:\Testkopien\Skyrim-Testkopie-Claude\Skyrim Special Edition\Data\Skyrim.esm'
if not os.path.exists(SKYRIM):
    SKYRIM = r'C:\Steam\steamapps\common\Skyrim Special Edition\Data\Skyrim.esm'


def vanilla(fids):
    d = open(SKYRIM, 'rb').read(); hs = struct.unpack_from('<I', d, 4)[0]; out = {}
    want_groups = (b'MGEF', b'SPEL', b'PACK')
    def walk(a, b):
        i = a
        while i < b:
            sig = d[i:i+4]; sz = struct.unpack_from('<I', d, i+4)[0]
            if sig == b'GRUP':
                if struct.unpack_from('<i', d, i+12)[0] != 0 or d[i+8:i+12] in want_groups: walk(i+24, i+sz)
                i += sz; continue
            fl, fid = struct.unpack_from('<II', d, i+8)
            if fid in fids:
                b2 = d[i+24:i+24+sz]
                if fl & 0x40000: b2 = zlib.decompress(b2[4:])
                q = 0; ss = []
                while q < len(b2):
                    s = b2[q:q+4]; n = struct.unpack_from('<H', b2, q+4)[0]; ss.append([s, b2[q+6:q+6+n]]); q += 6 + n
                out[fid] = ss
            i += 24 + sz
    walk(24 + hs, len(d)); return out


def empty(path):
    sub = lambda s, v: s + struct.pack('<H', len(v)) + v
    # header 1.70: plain SE 1.5.97 does not load 1.71
    body = sub(b'HEDR', struct.pack('<fiI', 1.70, 0, 0x800)) + sub(b'CNAM', b'LencevioX\0') + sub(b'MAST', b'Skyrim.esm\0') + sub(b'DATA', b'\0' * 8)
    open(path, 'wb').write(b'TES4' + struct.pack('<IIIIHH', len(body), 0x200, 0, 0, 44, 0) + body)


tmp = os.path.join(HERE, '_empty.esp'); empty(tmp)
p = Plugin(tmp)
OWN = p.own << 24
F = lambda low: OWN | low
# same vanilla bases as Bonded Steeds' Call Horse: 0x109110 script-effect MGEF, 0xAA01D lesser power
V = vanilla({0x109110, 0xAA01D, 0x46B90})

# ---- effect: copy of the vanilla script effect, no magic school, base cost 0, own script
mg = [[k, v] for k, v in V[0x109110] if k not in (b'EDID', b'VMAD', b'FULL', b'DNAM', b'CTDA', b'CIS1', b'CIS2', b'MDOB')]
data = bytearray(next(v for k, v in mg if k == b'DATA'))
struct.pack_into('<I', data, 8, 0); struct.pack_into('<i', data, 12, -1); struct.pack_into('<I', data, 40, 0)
struct.pack_into('<f', data, 4, 0.0)
mg = [[k, bytes(data) if k == b'DATA' else v] for k, v in mg]
mgef = p.add_record('MGEF', 'RF_RealmPowerEffect', [
    [b'VMAD', vmad([('RF_RealmPowerEffect', [])])],
    [b'FULL', zs('Realm')]] + mg + [[b'DNAM', zs('Opens the window of your realm.')]], fid=F(0x801))[3]

# ---- lesser power: manual cost 0, fire and forget, self
sp = []
for k, v in V[0xAA01D]:
    if k in (b'EDID', b'FULL', b'CTDA', b'CIS1', b'CIS2', b'DESC'): continue
    if k == b'EFID': v = struct.pack('<I', mgef)
    if k == b'EFIT': v = struct.pack('<fII', 0.0, 0, 0)
    if k == b'SPIT':
        v = bytearray(v); struct.pack_into('<II', v, 0, 0, struct.unpack_from('<I', v, 4)[0] | 0x1)
        struct.pack_into('<I', v, 8, 3); struct.pack_into('<I', v, 16, 1); struct.pack_into('<I', v, 20, 0); v = bytes(v)
    sp.append([k, v])
p.add_record('SPEL', 'RF_RealmPower', [[b'FULL', zs('Realm')]] + sp
             + [[b'DESC', zs('Opens the window of your realm: found it, see your treasury and territories.')]], fid=F(0x800))

# ---- scheduler quest (PLAN.md 6c): start game enabled, RF_SchedulerScript holds ONE game-time wake-up for the DLL.
# Quest VMAD without fragments: script part only (as the CK writes it, checked against CoS CS_FactionWarHolds).
qv = vmad([('RF_SchedulerScript', [])])
p.add_record('QUST', 'RF_Scheduler', [
    [b'VMAD', qv],
    [b'FULL', zs('Realmforge Scheduler')],
    [b'DNAM', struct.pack('<HBBII', 0x0001, 10, 0, 0, 0)],
    [b'ANAM', struct.pack('<I', 0)]], fid=F(0x802))

# ---- MCM quest: start game enabled, RF_MCM (SkyUI config). No player alias: the DLL dispatches OnGameReload on load.
p.add_record('QUST', 'RF_MCM', [
    [b'VMAD', vmad([('RF_MCM', [])])],
    [b'FULL', zs('Realmforge MCM')],
    [b'DNAM', struct.pack('<HBBII', 0x0001, 10, 0, 0, 0)],
    [b'ANAM', struct.pack('<I', 0)]], fid=F(0x803))

# ---- dragon garrison (RF_DragonsScript) ------------------------------------------------------------------------------
DQ = F(0x804)

def power(spell_low, effect_low, edid, name, script, mdesc, sdesc):
    mg2 = [[k, v] for k, v in mg]  # same effect data as the Realm power (no school, cost 0)
    e = p.add_record('MGEF', edid + 'Effect', [[b'VMAD', vmad([(script, [])])], [b'FULL', zs(name)]] + mg2
                     + [[b'DNAM', zs(mdesc)]], fid=F(effect_low))[3]
    s2 = []
    for k, v in sp:
        if k == b'EFID': v = struct.pack('<I', e)
        s2.append([k, v])
    p.add_record('SPEL', edid, [[b'FULL', zs(name)]] + s2 + [[b'DESC', zs(sdesc)]], fid=F(spell_low))

power(0x805, 0x806, 'RF_DragonPower', 'Command Dragons', 'RF_DragonPowerEffect',
      'Take a dragon you tamed with Bend Will into your realm, station your dragons in your cities or release them.',
      'Take a dragon you tamed with Bend Will into your realm, station your dragons in your cities or release them.')

def mesg(low, edid, text, buttons):
    p.add_record('MESG', edid, [[b'DESC', zs(text)], [b'INAM', struct.pack('<I', 0)], [b'QNAM', struct.pack('<I', DQ)],
                                [b'DNAM', struct.pack('<I', 1)]] + [[b'ITXT', zs(b_)] for b_ in buttons], fid=F(low))

mesg(0x80A, 'RF_DragonRecruitMsg', "<Alias=Candidate> bows to your Thu'um.\n\nTake this dragon into the service of your realm? "
     "It will guard one of your cities and fight your enemies there.", ['Take it into service', 'Not now'])
mesg(0x80B, 'RF_DragonMenuMsg', 'Dragons of your realm: %.0f of 9.\n\nTo station a dragon, stand in one of your cities.',
     ['Station a dragon here', 'Release a dragon', 'Close'])
mesg(0x80C, 'RF_DragonPickMsg', '<Alias=Choice>\n<Alias=ChoiceLoc>', ['Choose this dragon', 'Next dragon', 'Back'])
mesg(0x80D, 'RF_DragonReleaseMsg', 'Release <Alias=Choice> from your service? It flies off and does not come back.',
     ['Release', 'Keep it'])

# orbit packages: copy of MQCallDragonOrbitPlayer (template "Orbit"), target = the slot's post marker alias, no conditions
for i in range(9):
    pk = []
    for k, v in V[0x46B90]:
        if k in (b'EDID', b'CTDA', b'CIS1', b'CIS2'): continue
        if k == b'QNAM': v = struct.pack('<I', DQ)
        if k == b'PLDT': v = struct.pack('<IIi', 8, 12 + i, 50)  # 8 = alias (reference)
        pk.append([k, v])
    p.add_record('PACK', 'RF_DragonGuard%d' % i, pk, fid=F(0x810 + i))

def ref_alias(aid, name, flags=0x2, pack=None):
    f = [[b'ALST', struct.pack('<I', aid)], [b'ALID', zs(name)], [b'FNAM', struct.pack('<I', flags)]]
    if pack: f.append([b'ALPC', struct.pack('<I', pack)])
    return f + [[b'VTCK', struct.pack('<I', 0)], [b'ALED', b'']]

def loc_alias(aid, name, flags=0x2):
    return [[b'ALLS', struct.pack('<I', aid)], [b'ALID', zs(name)], [b'FNAM', struct.pack('<I', flags)], [b'ALED', b'']]

# 0x100 = stores text: the menus name these aliases (<Alias=...>); without it the box shows "[...]" or does not open
al = ref_alias(0, 'Candidate', 0x102) + ref_alias(1, 'Choice', 0x102) + loc_alias(2, 'ChoiceLoc', 0x102)
for i in range(9): al += ref_alias(3 + i, 'Dragon%d' % i, pack=F(0x810 + i))
for i in range(9): al += ref_alias(12 + i, 'Post%d' % i)
p.add_record('QUST', 'RF_Dragons', [
    [b'VMAD', vmad([('RF_DragonsScript', [])])],
    [b'FULL', zs('Realmforge Dragons')],
    [b'DNAM', struct.pack('<HBBII', 0x0001, 60, 0, 0, 0)],
    [b'ANAM', struct.pack('<I', 21)]] + al, fid=DQ)

p.next_id = 0x819
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'Realmforge.esp')
p.save(out, esl=True)
os.remove(tmp)
q = Plugin(out)
print('ok', out, sorted(set(bytes(r[1][0:4]).decode() for r in q.records())), 'foreign:', [hex(r[3]) for r in q.records() if not q.is_own(r[3])])
