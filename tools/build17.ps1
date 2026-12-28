# Realmforge: untested beta for Skyrim 1.7. Builds Realmforge.dll from the same source against CommonLibSSE-NG 22.x
# (build17\xmake.lua) and packs package\Realmforge-<version>-Skyrim-1.7-beta.zip = the release package with this DLL.
# Run tools\build.ps1 first (it makes package\Realmforge-release).
#   powershell -ExecutionPolicy Bypass -File tools\build17.ps1 [-CommonLib <checkout>] [-XmakeDir <folder>]
param([string]$CommonLib = $(if ($env:COMMONLIB_PATH) { $env:COMMONLIB_PATH } else { 'C:\SkyrimMods\lib\commonlibsse-ng-alandtse' }),
      [string]$XmakeDir = 'C:\SkyrimMods\tools\xmake')
$ErrorActionPreference = 'Stop'
$proj = (Resolve-Path "$PSScriptRoot\..").Path
$version = '0.1.0'
if (-not (Test-Path "$CommonLib\xmake.lua")) { throw "CommonLibSSE-NG (alandtse, 22.x) missing: $CommonLib" }
if (Test-Path $XmakeDir) { $env:PATH = "$XmakeDir;$env:PATH" }
if (-not $env:CURL_CA_BUNDLE -and (Test-Path 'G:\HeartboundVoice\ca-bundle.pem')) { $env:CURL_CA_BUNDLE = 'G:\HeartboundVoice\ca-bundle.pem' }
$work = Join-Path $env:TEMP 'Realmforge-build17'
New-Item -ItemType Directory -Force "$work\src" | Out-Null
Copy-Item "$proj\build17\xmake.lua" "$work\xmake.lua" -Force
Remove-Item "$work\src\*" -Force -ErrorAction SilentlyContinue
Copy-Item "$proj\src\*" "$work\src" -Force
$env:COMMONLIB_PATH = $CommonLib -replace '\\', '/'
$env:XSE_TES5_MODS_PATH = "$work\install"        # the library installs after every build: keep it out of the game
$env:XMAKE_COLORTERM = 'nocolor'
$log = "$work\build.log"
Push-Location $work
try {
    $ErrorActionPreference = 'Continue'
    xmake f -P . -p windows -a x64 -m release --skyrim_vr=n -y *> $log
    xmake -P . -y *>> $log
    $code = $LASTEXITCODE
} finally { Pop-Location; $ErrorActionPreference = 'Stop' }
if ($code) { Get-Content $log | Where-Object { $_ -match 'error' } | Select-Object -First 30; throw 'BUILD 1.7 FAILED' }
$dll = "$work\build\windows\x64\release\Realmforge.dll"

$rpkg = "$proj\package\Realmforge-release"
if (-not (Test-Path "$rpkg\SKSE\Plugins\Realmforge.dll")) { throw 'run tools\build.ps1 first (package\Realmforge-release missing)' }
$bpkg = "$proj\package\Realmforge-release-1.7"
if (Test-Path $bpkg) { Remove-Item -Recurse -Force $bpkg }
robocopy $rpkg $bpkg /E /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw 'COPY 1.7 package FAILED' }
Copy-Item $dll "$bpkg\SKSE\Plugins\Realmforge.dll" -Force
$bzip = "$proj\package\Realmforge-$version-Skyrim-1.7-beta.zip"
if (Test-Path $bzip) { Remove-Item $bzip }
& 'C:\Program Files\7-Zip\7z.exe' a -tzip -mx=5 $bzip "$bpkg\*" | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'ZIP 1.7 FAILED' }
Get-Item $dll, $bzip | Select-Object FullName, Length, LastWriteTime
