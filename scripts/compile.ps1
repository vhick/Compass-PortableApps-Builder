$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$stage=Join-Path $PWD 'work/CompassPortable.vl'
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
$csc=Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
if(!(Test-Path $csc)){throw '.NET Framework 4.x C# compiler missing'}
$launcher=Join-Path $stage 'CompassPortable.exe';$ico=Join-Path $info 'appicon.ico'
& $csc /nologo /target:winexe /platform:x64 /optimize+ /r:System.Management.dll /r:System.Windows.Forms.dll "/win32icon:$ico" "/out:$launcher" launcher/Launcher.cs
if($LASTEXITCODE -ne 0 -or !(Test-Path $launcher)){throw 'Launcher compilation failed'}
$sigBrowser=Get-AuthenticodeSignature -FilePath $exe
$sigSetup=Get-AuthenticodeSignature -FilePath (Join-Path (Join-Path $PWD 'work') $r.asset)
if($sigBrowser.Status -eq 'HashMismatch' -or $sigSetup.Status -eq 'HashMismatch'){throw 'Upstream Authenticode hash mismatch'}
$r | Add-Member -NotePropertyName authenticode -NotePropertyValue ([ordered]@{browser=[string]$sigBrowser.Status;mini_installer=[string]$sigSetup.Status;launcher='unsigned-independent'}) -Force
$tool=[ordered]@{compiler=(Get-Item $csc).VersionInfo.FileVersion;compiler_sha256=(Get-FileHash $csc -Algorithm SHA256).Hash.ToLowerInvariant();python=(& python --version);runner=$env:ImageVersion;launcher_sha256=(Get-FileHash $launcher -Algorithm SHA256).Hash.ToLowerInvariant()}
$r | Add-Member -NotePropertyName toolchain -NotePropertyValue $tool -Force
$r | ConvertTo-Json -Depth 12 | Set-Content work/record.json -Encoding utf8NoBOM
