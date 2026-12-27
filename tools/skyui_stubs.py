"""SkyUI SDK sources for compiling RF_MCM (SKI_ConfigBase etc.). Copied from the SkyUI SDK (papyrus-deps of the
Skyrim Mining Company project) into a build folder; never shipped, the player's SkyUI / MCM Replacer has the real scripts.
Do NOT generate these from .pex: .pex keeps no 'autoReadonly', so constants such as TOP_TO_BOTTOM would turn into
plain properties that do not exist in the game (RF_MCM failed with "Failed to find variable ::TOP_TO_BOTTOM_var").
Usage: python skyui_stubs.py <out_dir> [sdk_dir]"""
import os, shutil, sys
out = sys.argv[1]
sdk = sys.argv[2] if len(sys.argv) > 2 else r'C:\SkyrimMods\projects\SkyrimMiningCompany\tools\papyrus-deps'
os.makedirs(out, exist_ok=True)
for f in os.listdir(out):
    if f.endswith('.psc'): os.remove(os.path.join(out, f))
n = 0
for f in os.listdir(sdk):
    if f.upper().startswith('SKI_') and f.lower().endswith('.psc'):
        shutil.copy2(os.path.join(sdk, f), os.path.join(out, f)); n += 1
if not os.path.exists(os.path.join(out, 'SKI_ConfigBase.psc')): sys.exit('SkyUI SDK not found: ' + sdk)
print('skyui sdk', n, 'files')
