# Realmforge: builds everything and puts a Vortex-ready archive into package\.
#   1. DLL (SE + AE, xmake)   2. Papyrus scripts   3. Realmforge.esp (ESL)   4. package\Realmforge-<version>.zip
# Nothing is copied into the game folder (the library's install step goes to install-tmp\).
$ErrorActionPreference = 'Stop'
$proj = (Resolve-Path "$PSScriptRoot\..").Path
$version = '0.0.1'         # local test archive (Vortex staging keeps this name)
$releaseVersion = '0.1.3'  # public archive
$game = 'C:\Steam\steamapps\common\Skyrim Special Edition'
$env:PATH = "C:\SkyrimMods\tools\xmake;$env:PATH"
if (-not $env:CURL_CA_BUNDLE -and (Test-Path 'G:\HeartboundVoice\ca-bundle.pem')) { $env:CURL_CA_BUNDLE = 'G:\HeartboundVoice\ca-bundle.pem' }
$env:XSE_TES5_MODS_PATH = "$proj\install-tmp"

Push-Location $proj
try {
    # 1. DLL
    xmake f -p windows -a x64 -m release --skyrim_se=y --skyrim_ae=y --skyrim_vr=n -y *> build.log
    xmake -y *>> build.log
    if ($LASTEXITCODE -ne 0) { Get-Content build.log | Where-Object { $_ -match 'error' } | Select-Object -First 30; throw 'DLL BUILD FAILED' }
    $dll = "$proj\build\windows\x64\release\Realmforge.dll"
    $bytes = [IO.File]::ReadAllText($dll, [Text.Encoding]::ASCII)
    if (-not ($bytes.Contains('versionlib-{}') -and $bytes.Contains('version-{}'))) { throw 'DLL is not SE+AE (version-{} / versionlib-{} missing)' }

    # 2. Papyrus
    New-Item -ItemType Directory -Force "$proj\build-papyrus" | Out-Null
    python "$proj\tools\skyui_stubs.py" "$proj\build\skyui-stubs"  # SKI_ConfigBase interface from the installed SkyUI pex (RF_MCM)
    if ($LASTEXITCODE -ne 0) { throw 'SKYUI STUBS FAILED' }
    & "$game\Papyrus Compiler\PapyrusCompiler.exe" "$proj\papyrus" -all -f="TESV_Papyrus_Flags.flg" `
        -i="$proj\papyrus;$proj\build\skyui-stubs;$game\Data\Source\Scripts" -o="$proj\build-papyrus" *> "$proj\build-papyrus\compile.log"
    if (-not (Select-String -Path "$proj\build-papyrus\compile.log" -Pattern '0 failed' -Quiet)) { Get-Content "$proj\build-papyrus\compile.log" -Tail 20; throw 'PAPYRUS FAILED' }

    # 2b. ported Conquest of Skyrim scripts (papyrus-cos\, CoS-derived: NOT GPL, own package below)
    python "$proj\tools\port_cos.py"
    if ($LASTEXITCODE -ne 0) { throw 'PORT FAILED' }
    python "$proj\tools\check_bridges.py"
    if ($LASTEXITCODE -ne 0) { throw 'BRIDGE CHECK FAILED' }
    if (Test-Path "$proj\build-papyrus-cos") { Remove-Item -Recurse -Force "$proj\build-papyrus-cos" }
    New-Item -ItemType Directory -Force "$proj\build-papyrus-cos" | Out-Null
    # compile against interfaces read from the shipped .pex: the released CoS source does not match them everywhere
    python "$proj\tools\pex_stubs.py" "$proj\build\cos-stubs"
    if ($LASTEXITCODE -ne 0) { throw 'PEX STUBS FAILED' }
    $cosImp = "$proj\papyrus-cos;$proj\papyrus;$proj\build\cos-stubs;$game\Data\Source\Scripts;$game\Data\Scripts\Source"
    & "$game\Papyrus Compiler\PapyrusCompiler.exe" "$proj\papyrus-cos" -all -f="TESV_Papyrus_Flags.flg" `
        -i="$cosImp" -o="$proj\build-papyrus-cos" *> "$proj\build-papyrus-cos\compile.log"
    if (-not (Select-String -Path "$proj\build-papyrus-cos\compile.log" -Pattern '0 failed' -Quiet)) { Get-Content "$proj\build-papyrus-cos\compile.log" -Tail 20; throw 'PAPYRUS (CoS port) FAILED' }
    # the released CoS source does not always match the shipped .pex: no recompiled script may lose a function/property
    python "$proj\tools\check_cos_api.py" "$proj\build-papyrus-cos"
    if ($LASTEXITCODE -ne 0) { throw 'COS API CHANGED' }

    # 3. plugin
    python "$proj\esp\rf_build.py" "$proj\esp\Realmforge.esp"
    if ($LASTEXITCODE -ne 0) { throw 'ESP BUILD FAILED' }

    # 4. package (Data layout)
    $pkg = "$proj\package\Realmforge"
    if (Test-Path $pkg) { Remove-Item -Recurse -Force $pkg }
    New-Item -ItemType Directory -Force "$pkg\SKSE\Plugins", "$pkg\Scripts", "$pkg\Source\Scripts", "$pkg\PrismaUI\views\Realmforge" | Out-Null
    Copy-Item "$proj\esp\Realmforge.esp" $pkg
    Copy-Item $dll, "$proj\Realmforge.ini" "$pkg\SKSE\Plugins\"
    Copy-Item "$proj\build-papyrus\*.pex" "$pkg\Scripts\"
    Copy-Item "$proj\papyrus\*.psc" "$pkg\Source\Scripts\"
    Copy-Item "$proj\view\Realmforge\*.html" "$pkg\PrismaUI\views\Realmforge\"
    robocopy "$proj\data\Polyglot" "$pkg\SKSE\Plugins\Polyglot" /E /XF TRANSLATION_TEMPLATE.txt /NFL /NDL /NJH /NJS /NP | Out-Null  # translations (Polyglot)
    if ($LASTEXITCODE -ge 8) { throw 'COPY Polyglot FAILED' }
    robocopy "$proj\data\Interface" "$pkg\Interface" /E /NFL /NDL /NJH /NJS /NP | Out-Null  # MCM labels ($ keys)
    if ($LASTEXITCODE -ge 8) { throw 'COPY Interface FAILED' }
    # in-game guide for Mod Atlas (optional mod; the file does nothing without it). Checked: valid JSON, unique ids, one overview.
    py -3.11 "$proj\tools\check_modatlas.py" "$proj\data\ModAtlas\lenceviox-realmforge.json"
    if ($LASTEXITCODE -ne 0) { throw 'MOD ATLAS PACK INVALID' }
    New-Item -ItemType Directory -Force "$pkg\SKSE\Plugins\SkyrimTutorials\Packs" | Out-Null
    Copy-Item "$proj\data\ModAtlas\lenceviox-realmforge.json" "$pkg\SKSE\Plugins\SkyrimTutorials\Packs\"
    Copy-Item "$proj\LICENSE" "$pkg\Realmforge - LICENSE.txt"
    Copy-Item "$proj\README.md" "$pkg\Realmforge - README.txt"
    # 4b. the whole ported Conquest of Skyrim goes INTO the Realmforge package (the old CoS mod gets removed, 25.12.:
    #     an overlay would leave every file it does not replace). Base: upstream Patreon "Current", then our changed
    #     scripts on top. The tents (Simdrew) and banners (Incaendo) are NOT in it; own replacements come in 4b2.
    $cos = "$proj\upstream\Conquest of Skyrim Current"
    $third = @("$cos\meshes\conquest of skyrim\tents", "$cos\meshes\conquest of skyrim\banners",
               "$cos\textures\conquest of skyrim\tents", "$cos\textures\conquest of skyrim\banners")
    robocopy $cos $pkg /E /XD $third /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw 'COPY CoS FAILED' }
    # 0.1.1: placeholders in the five leveled lists that troops and settlers use as traits templates and that the
    #        scripts only fill in game (patchers such as Reqtificator stopped on them), see tools\fix_plugin.py
    py -3.11 "$proj\tools\fix_plugin.py" "$pkg\conquerskyrim.esp"
    if ($LASTEXITCODE -ne 0) { throw 'FIX PLUGIN FAILED' }
    # Current is an UPDATE over 0.3.9: 11 scripts exist only in 0.3.9 (UILib_1, used by 5 CoS scripts; catapult and
    # CWCampaignObj fragments). The old install had them from the 0.3.9 mod, so they come along (26.12.).
    $old = "$proj\upstream\Conquest of Skyrim 0.3.9"
    $only039 = @('cs_tif__0508664f', 'cwcatapultscript', 'pf__0202c5ea', 'pf__0504e9b1', 'qf_cwcampaignobj_00026f45', 'uilib_1')
    foreach ($s in $only039) {
        if (Test-Path "$pkg\scripts\$s.pex") { throw "$s already in Current, list is stale" }
        Copy-Item "$old\scripts\$s.pex" "$pkg\scripts\"
        if ($s -ne 'cs_tif__0508664f') { Copy-Item "$old\scripts\source\$s.psc" "$pkg\scripts\Source\" }
    }
    # 4b2. own tents and banners (28.12., user: no third-party mods as requirement). Fills every model path the
    #      plugin has for them: Skyrim's own tents and banner, recoloured, plus our heraldry; Galvatron's holdable
    #      banners and map flags with their texture paths moved to ours. See tools\own_assets.py.
    py -3.11 "$proj\tools\own_assets.py"
    if ($LASTEXITCODE -ne 0) { throw 'OWN ASSETS FAILED' }
    robocopy "$proj\assets-own" $pkg /E /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw 'COPY own assets FAILED' }
    # 4b2b. 0.1.1: textures the original models name but that never existed (purple in game) -> Skyrim's own;
    #       absolute paths from the author's machine -> relative. Then every texture of every model must exist.
    py -3.11 "$proj\tools\fix_textures.py" $pkg
    if ($LASTEXITCODE -ne 0) { throw 'FIX TEXTURES FAILED' }
    py -3.11 "$proj\tools\check_textures.py" $pkg
    if ($LASTEXITCODE -ne 0) { throw 'TEXTURE CHECK FAILED' }
    # 4b3. faces exported anew in the Creation Kit (28.12., Ctrl+F4 against vanilla heads, art-src\facegen-neu): 89 NPCs.
    #      They replace Galvatron's set; 88 of his files belong to no NPC of the plugin (73 of them are the faces of
    #      the 0.3.9 presets CS_DBSoldier*, which Current replaced by CS_Race* without exporting FaceGen).
    foreach ($fg in @(@("meshes\actors\character\FaceGenData\FaceGeom", "FaceGeom"), @("textures\actors\character\FaceGenData\FaceTint", "FaceTint"))) {
        $dst = "$pkg\$($fg[0])\conquerskyrim.esp"
        if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
        New-Item -ItemType Directory -Force $dst | Out-Null
        Copy-Item "$proj\art-src\facegen-neu\$($fg[1])\Realmforge - Conquest.esp\*" $dst
        # 0.1.1: the 82 CS_Race* face presets, exported with "facegen_ck_gui.py start --presets" (settlers, farmers,
        #        hunters, bards ... take their faces from the presets; without FaceGen they were black). The CK skipped
        #        them until the stale "Use Traits" template flag (no TPLT since Current) was cleared in the helper copy.
        Copy-Item "$proj\art-src\facegen-vorlagen\$($fg[1])\Realmforge - Conquest.esp\*" $dst
        if ((Get-ChildItem $dst -File).Count -ne 171) { throw "FaceGen $($fg[1]): not 171 files (89 + 82)" }
    }
    # every own NPC that shows a face (also through templates and leveled lists) must have FaceGen
    py -3.11 "$proj\tools\check_facegen.py" "$pkg\conquerskyrim.esp" "$pkg\meshes\actors\character\FaceGenData\FaceGeom\conquerskyrim.esp" "$pkg\textures\actors\character\FaceGenData\FaceTint\conquerskyrim.esp"
    if ($LASTEXITCODE -ne 0) { throw 'FACEGEN CHECK FAILED' }
    Copy-Item "$proj\build-papyrus-cos\*.pex" "$pkg\scripts\" -Force
    Copy-Item "$proj\papyrus-cos\*.psc" "$pkg\scripts\Source\" -Force
    Copy-Item "$proj\papyrus-cos\README-CoS-Port.txt" "$pkg\Conquest of Skyrim - Rights and Changes.txt"
    foreach ($f in Get-ChildItem "$proj\build-papyrus-cos\*.pex") {
        if ((Get-FileHash $f.FullName).Hash -ne (Get-FileHash "$pkg\scripts\$($f.Name)").Hash) { throw "ported script $($f.Name) not in package" }
    }
    $zip = "$proj\package\Realmforge-$version.zip"
    if (Test-Path $zip) { Remove-Item $zip }
    & 'C:\Program Files\7-Zip\7z.exe' a -tzip -mx=3 $zip "$pkg\*" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'ZIP FAILED' }

    # 4a. RELEASE archive: the Conquest plugin under its own name. The DLL and the scripts find it under both names
    #     (pch.h CoSPlugin, Realmforge.CoSForm). The archive above keeps conquerskyrim.esp for the local test game,
    #     whose DynDOLOD.esp has conquerskyrim.esp as a master (27.12.); after a DynDOLOD rebuild it can switch.
    $relName = 'Realmforge - Conquest.esp'
    $rpkg = "$proj\package\Realmforge-release"
    if (Test-Path $rpkg) { Remove-Item -Recurse -Force $rpkg }
    robocopy $pkg $rpkg /E /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw 'COPY release FAILED' }
    Rename-Item "$rpkg\conquerskyrim.esp" $relName
    # header 1.71 (newer Creation Kit) is not loaded by Skyrim 1.5.97 without BEES (test copy 28.12.: plugin missing,
    # with 1.70 loaded and all bridges found). The plugin uses no extended ESL range, so 1.70 is exact.
    $b = [IO.File]::ReadAllBytes("$rpkg\$relName")
    if ([Text.Encoding]::ASCII.GetString($b, 24, 4) -ne 'HEDR') { throw 'no HEDR' }
    [BitConverter]::GetBytes([single]1.7).CopyTo($b, 30); [IO.File]::WriteAllBytes("$rpkg\$relName", $b)
    foreach ($fg in @("meshes\actors\character\FaceGenData\FaceGeom", "textures\actors\character\FaceGenData\FaceTint")) {
        Rename-Item "$rpkg\$fg\conquerskyrim.esp" $relName
    }
    Rename-Item "$rpkg\seq\conquerskyrim.seq" ([IO.Path]::ChangeExtension($relName, '.seq'))  # start-game-enabled quests
    if (Get-ChildItem -Recurse $rpkg -Filter '*conquerskyrim*') { throw 'old plugin name left in the release package' }
    $rzip = "$proj\package\Realmforge-$releaseVersion.zip"
    if (Test-Path $rzip) { Remove-Item $rzip }
    & 'C:\Program Files\7-Zip\7z.exe' a -tzip -mx=5 $rzip "$rpkg\*" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'RELEASE ZIP FAILED' }

    # 4c. no third-party pack any more (28.12.): the own tents and banners in 4b2 replace Simdrew's and Incaendo's.
    #     No file of the packages may name or be one of their textures.
    foreach ($p in @($pkg, $rpkg)) {
        if (Get-ChildItem -Recurse $p -Directory | Where-Object { $_.Name -match '^incaendo$' }) { throw "incaendo folder in $p" }
        if (Test-Path "$p\textures\conquest of skyrim\tents") { throw "third-party tent textures in $p" }
    }
    Get-Item $zip, $rzip | Select-Object FullName, Length, LastWriteTime
} finally { Pop-Location }
