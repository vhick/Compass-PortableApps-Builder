$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$stage=Join-Path $PWD 'work/CompassPortable.vl'
$test=Join-Path $PWD 'work/Smoke copy with spaces'
$relocated=Join-Path $PWD 'work/Relocated browser'
function Snapshot([string[]]$roots){
  $s=[ordered]@{}
  foreach($r in $roots){
    if(Test-Path -LiteralPath $r){
      $s[$r]='directory'
      foreach($x in @(Get-ChildItem -LiteralPath $r -Force -Recurse -ErrorAction Stop | Sort-Object FullName)){
        if($x.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Unexpected reparse point: $($x.FullName)"}
        $s[$x.FullName]=if($x.PSIsContainer){'directory'}else{(Get-FileHash -LiteralPath $x.FullName -Algorithm SHA256).Hash}
      }
    }
  }
  return ($s | ConvertTo-Json -Compress)
}
$hostRoots=@("$env:LOCALAPPDATA\Compass","$env:APPDATA\Compass","$env:ProgramData\Compass","$env:LOCALAPPDATA\Chromium","$env:APPDATA\Chromium")
$before=Snapshot $hostRoots
$r=Get-Content work/record.json -Raw | ConvertFrom-Json
$variant="m$([int]$r.optional_flags.disable_machine_id)e$([int]$r.optional_flags.disable_encryption_win)"
$profileRel="Data/Profile"
function Run-Smoke([string]$folder){
  Write-Host "Smoke launch: $folder (variant $variant)"
  $p=Start-Process -FilePath (Join-Path $folder 'CompassPortable.exe') -ArgumentList '--portable-smoke' -PassThru
  if(!$p.WaitForExit(120000)) { throw 'Browser/launcher smoke timed out; disposable runner will clean up' }
  if($p.ExitCode -ne 0){$log=Join-Path $folder 'Data/launcher-errors.log';if(Test-Path $log){Get-Content $log | Out-Host};throw "Smoke exit $($p.ExitCode)"}
  Write-Host "Smoke launcher exited successfully: $folder"
  if(Test-Path (Join-Path $folder "Data/ExperimentalProfiles")){throw "Unexpected extra profile tree"}
  foreach($f in @("$profileRel/Local State","$profileRel/Default/Preferences")){if(!(Test-Path (Join-Path $folder $f))){throw "Profile initialization missing: $f"}}
}
Copy-Item -LiteralPath $stage -Destination $test -Recurse -Force
$appBefore=Snapshot @((Join-Path $test 'App'))
Run-Smoke $test
if((Snapshot @((Join-Path $test 'App'))) -cne $appBefore){throw 'Browser wrote inside immutable App payload'}
$empty=Join-Path $test "$profileRel/portable-empty-test/nested";New-Item -ItemType Directory -Path $empty -Force | Out-Null
$marker=Join-Path $test "$profileRel/portable-marker.txt";Set-Content -LiteralPath $marker 'persisted smoke marker'
Move-Item -LiteralPath $test -Destination $relocated
# Exercise the final icon-bearing launcher against a populated profile. These
# files are only in the disposable second copy, never in the distributable ZIP.
$longDir=Join-Path $relocated "$profileRel/portable-long-test"
foreach($letter in 'A','B','C') { $longDir=Join-Path $longDir ($letter * 95) }
if($longDir.Length -le 300){throw 'Long path fixture too short'}
$deepEmpty=Join-Path $longDir 'empty/nested'
$deepMarker=Join-Path $longDir 'saved.txt'
[IO.Directory]::CreateDirectory($deepEmpty) | Out-Null
[IO.File]::WriteAllText($deepMarker,'preserve long path')
# Force two backups without changing the browser's actual arguments.
# All files here are disposable and outside the package staging directory.
$profileDir=Join-Path $relocated $profileRel
$backupRoot=Join-Path $relocated 'Data/Checkpoints'
$flags=Join-Path $relocated 'Data/profile-flags.txt'
$prior=if($variant -ceq 'm0e0'){'m1e0'}else{'m0e0'}
$cacheProbe=Join-Path $profileDir 'PortableCache/compass-check/omit-me.txt'
[IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($cacheProbe)) | Out-Null
[IO.File]::WriteAllText($cacheProbe,'temporary')
$deepRelative=[IO.Path]::GetRelativePath($profileDir,$longDir)
function Verify-Backup([string]$expectedState) {
  $dirs=@(Get-ChildItem -LiteralPath $backupRoot -Directory -Force)
  if($dirs.Count -ne 1 -or $dirs[0].Name -cnotmatch '^vl-[0-9]{8}\.[0-9]{4}-[a-f0-9]{12}$'){throw 'Expected one managed checkpoint'}
  $backup=$dirs[0].FullName
  if(![IO.File]::Exists($backup+'.sha256')){throw 'Backup receipt missing'}
  if([IO.Directory]::Exists((Join-Path $backup 'PortableCache'))){throw 'Unnecessary cache in backup'}
  if((Get-FileHash -LiteralPath (Join-Path $backup 'Local State') -Algorithm SHA256).Hash -cne $expectedState){throw 'Backup state differs from pre-launch profile'}
  $deep=Join-Path $backup $deepRelative
  if(![IO.Directory]::Exists((Join-Path $deep 'empty/nested')) -or [IO.File]::ReadAllText((Join-Path $deep 'saved.txt')) -cne 'preserve long path'){throw 'Long paths or empty folders lost in backup'}
  return $backup
}
$stateBefore=(Get-FileHash -LiteralPath (Join-Path $profileDir 'Local State') -Algorithm SHA256).Hash
[IO.File]::AppendAllText($flags,$prior+[Environment]::NewLine)
Run-Smoke $relocated
if(![IO.Directory]::Exists($deepEmpty) -or [IO.File]::ReadAllText($deepMarker) -cne 'preserve long path'){throw 'Long profile path regression'}
$first=Verify-Backup $stateBefore
$stateBefore=(Get-FileHash -LiteralPath (Join-Path $profileDir 'Local State') -Algorithm SHA256).Hash
[IO.File]::AppendAllText($flags,$prior+[Environment]::NewLine)
Run-Smoke $relocated
$second=Verify-Backup $stateBefore
if($first -ceq $second -or [IO.Directory]::Exists($first) -or [IO.File]::Exists($first+'.sha256')){throw 'Previous verified backup was not rotated'}
Run-Smoke $relocated
if((Verify-Backup $stateBefore) -cne $second){throw 'Repeat launch duplicated a checkpoint'}
if(@([IO.File]::ReadAllLines($flags))[-1] -cne $variant){throw 'Final flag record differs from the selected workflow options'}
Write-Host 'Verified two cache-free checkpoints, one retained backup, and unchanged restart.'
Write-Host "Final launcher passed populated profile smoke with a $($longDir.Length)-character directory."
if(!(Test-Path (Join-Path $relocated "$profileRel/portable-empty-test/nested")) -or (Get-Content (Join-Path $relocated "$profileRel/portable-marker.txt") -Raw).Trim() -ne 'persisted smoke marker'){throw 'Profile relocation lost sentinel'}
if((Snapshot $hostRoots) -cne $before){throw 'Known host browser directory changed; manual source audit needed'}
[ordered]@{
  passed=$true
  flag_variant=$variant
  headless_execution=$true
  profile_initialized=$true
  folder_relocation=$true
  long_profile_path_chars=$longDir.Length
  empty_directory_preserved=$true
  checkpoint_rotation=$true
  portable_cache_excluded=$true
  managed_backups_retained=1
  known_host_directory_snapshot=$true
  network_guard='headless wildcard diagnostic only'
  online_feed_isolation='not run'
  cross_drive='not run'
  installer_upgrade='not run'
  platform_updater='not run'
} | ConvertTo-Json | Set-Content work/smoke.json -Encoding utf8NoBOM
