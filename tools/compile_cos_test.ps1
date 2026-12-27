# Probe-Kompilierung der portierten CoS-Skripte (ohne Paket). Ausgabe nach build\cos-test.
$proj = Split-Path -Parent $PSScriptRoot
$game = 'C:\Steam\steamapps\common\Skyrim Special Edition'
$out = "$proj\build\cos-test"
if (Test-Path $out) { Remove-Item -Recurse -Force $out }
New-Item -ItemType Directory -Force $out | Out-Null
python "$proj\tools\pex_stubs.py" "$proj\build\cos-stubs" | Out-Null
$imp = "$proj\papyrus-cos;$proj\papyrus;$proj\build\cos-stubs;$game\Data\Source\Scripts;$game\Data\Scripts\Source"
& "$game\Papyrus Compiler\PapyrusCompiler.exe" "$proj\papyrus-cos" -all -f="TESV_Papyrus_Flags.flg" -i="$imp" -o="$out" 2>&1 | Out-File "$out\compile.log" -Encoding utf8
Get-Content "$out\compile.log" | Select-String -Pattern '\(\d+,\d+\):|Batch compile|Failed on' | Select -First 40 | % Line
