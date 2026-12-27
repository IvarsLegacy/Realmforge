"""Interface stubs of SkyUI's SKI_ConfigBase / SKI_QuestBase from the installed .pex, for compiling RF_MCM.
Never shipped (the player's SkyUI or MCM Replacer provides the real scripts). Usage: python skyui_stubs.py <out_dir>"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pex_stubs as P

D = r'C:\Steam\steamapps\common\Skyrim Special Edition\Data\Scripts'
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
names = ['SKI_ConfigBase', 'SKI_QuestBase']
for n in names:
    P.OBJS[n.lower()] = P.parse(os.path.join(D, n + '.pex'))
import re
for n in names:
    t = P.stub(P.OBJS[n.lower()])
    # .pex keeps no defaults; the compiler wants a child's defaults equal to the parent's -> drop them all (RF_MCM passes every argument)
    t = re.sub(r'(\b(?:Int|Float|Bool|String)(?:\[\])?\s+\w+)\s*=\s*(?:"[^"]*"|[^,)]+)', r'\1', t)
    open(os.path.join(out, n + '.psc'), 'w', encoding='cp1252').write(t)
print('skyui stubs ok')
