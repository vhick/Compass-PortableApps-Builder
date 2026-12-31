param([switch]$PreflightOnly)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path -LiteralPath (Split-Path $PSScriptRoot -Parent)).ProviderPath
Set-Location -LiteralPath $repo
# Windows Framework csc must receive a fully resolved native file path, not launcher/Launcher.cs.
$sourceCandidate=Join-Path $repo 'launcher\Launcher.cs'
if(!(Test-Path -LiteralPath $sourceCandidate -PathType Leaf)){throw "LAUNCHER_SOURCE_MISSING: $sourceCandidate. Extract and commit the complete builder kit."}
$source=(Resolve-Path -LiteralPath $sourceCandidate).ProviderPath
$csc=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if(!(Test-Path -LiteralPath $csc -PathType Leaf)){throw '.NET Framework 4.x C# compiler missing'}
$csc=(Resolve-Path -LiteralPath $csc).ProviderPath
Write-Host "Launcher source: $source"
Write-Host "C# compiler: $csc"
$commonArgs=@('/nologo','/target:winexe','/platform:x64','/optimize+','/r:System.Windows.Forms.dll')
if($PreflightOnly){
  # Compile the actual source before acquiring a large upstream payload. No browser execution.
  $temp=Join-Path ([IO.Path]::GetTempPath()) ('CompassCompileCheck-'+[Guid]::NewGuid().ToString('N'))
  New-Item -ItemType Directory -Path $temp | Out-Null
  try {
    $probe=Join-Path $temp 'CompassPortable.exe'
    $probeArgs=$commonArgs+@("/out:$probe",$source)
    & $csc @probeArgs
    if($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $probe -PathType Leaf)){throw 'LAUNCHER_PREFLIGHT_COMPILE_FAILED'}
    Write-Host 'Launcher source compile preflight passed.'
    $ownershipSource=(Resolve-Path -LiteralPath (Join-Path $repo 'tests\OwnershipTests.cs')).ProviderPath
    $ownershipProbe=Join-Path $temp 'OwnershipTests.exe'
    $ownershipArgs=@('/nologo','/target:exe','/platform:x64','/r:System.Windows.Forms.dll','/main:OwnershipTests',"/out:$ownershipProbe",$source,$ownershipSource)
    & $csc @ownershipArgs
    if($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $ownershipProbe -PathType Leaf)){throw 'OWNERSHIP_TEST_COMPILE_FAILED'}
    & $ownershipProbe
    if($LASTEXITCODE -ne 0){throw 'OWNERSHIP_TEST_FAILED'}
  } finally {Remove-Item -LiteralPath $temp -Recurse -Force}
  return
}
$stage=Join-Path $repo 'work\CompassPortable.vl' 
$r=Get-Content work/record.json -Raw | ConvertFrom-Json
$exe=Join-Path $stage $r.exe
$info=Join-Path $stage 'App/AppInfo'
Add-Type -AssemblyName System.Drawing
$icon=[Drawing.Icon]::ExtractAssociatedIcon($exe)
if(!$icon){throw 'No upstream application icon'}
try {
  $stream=[IO.File]::Create((Join-Path $info 'appicon.ico'));try{$icon.Save($stream)}finally{$stream.Dispose()}
  foreach($size in @(16,32,128)) {
    $bmp=[Drawing.Bitmap]::new($size,$size);$g=[Drawing.Graphics]::FromImage($bmp)
    try{$g.Clear([Drawing.Color]::Transparent);$g.DrawIcon($icon,[Drawing.Rectangle]::new(0,0,$size,$size));$bmp.Save((Join-Path $info "appicon_$size.png"),[Drawing.Imaging.ImageFormat]::Png)}finally{$g.Dispose();$bmp.Dispose()}
  }
}finally{$icon.Dispose()}
$launcher=Join-Path $stage 'CompassPortable.exe';$ico=Join-Path $info 'appicon.ico'
$compileArgs=$commonArgs+@("/win32icon:$ico","/out:$launcher",$source)
& $csc @compileArgs
if($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $launcher -PathType Leaf)){throw 'LAUNCHER_FINAL_COMPILE_FAILED'}
$desc=(Get-Item -LiteralPath $launcher).VersionInfo.FileDescription
if($desc -cne "Compass Portable (VL) Launcher $($r.revision)"){throw "Unexpected launcher revision in $desc"}
Write-Host "Verified $desc"
$sigBrowser=Get-AuthenticodeSignature -FilePath $exe
$sigSetup=Get-AuthenticodeSignature -FilePath (Join-Path (Join-Path $PWD 'work') $r.asset)
if($sigBrowser.Status -eq 'HashMismatch' -or $sigSetup.Status -eq 'HashMismatch'){throw 'Upstream Authenticode hash mismatch'}
$r | Add-Member -NotePropertyName authenticode -NotePropertyValue ([ordered]@{browser=[string]$sigBrowser.Status;mini_installer=[string]$sigSetup.Status;launcher='unsigned-independent'}) -Force
$tool=[ordered]@{compiler=(Get-Item $csc).VersionInfo.FileVersion;compiler_sha256=(Get-FileHash $csc -Algorithm SHA256).Hash.ToLowerInvariant();python=(& python --version);runner=$env:ImageVersion;launcher_sha256=(Get-FileHash $launcher -Algorithm SHA256).Hash.ToLowerInvariant()}
$r | Add-Member -NotePropertyName toolchain -NotePropertyValue $tool -Force
$r | ConvertTo-Json -Depth 12 | Set-Content work/record.json -Encoding utf8NoBOM
