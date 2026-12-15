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
$profileRel=if($variant -eq "m0e0"){"Data/Profile"}else{"Data/ExperimentalProfiles/$variant/Profile"}
function Run-Smoke([string]$folder){
  Write-Host "Smoke launch: $folder (variant $variant)"
  $p=Start-Process -FilePath (Join-Path $folder 'CompassPortable.exe') -ArgumentList '--portable-smoke' -PassThru
  if(!$p.WaitForExit(120000)) { throw 'Browser/launcher smoke timed out; disposable runner will clean up' }
  if($p.ExitCode -ne 0){$log=Join-Path $folder 'Data/launcher-errors.log';if(Test-Path $log){Get-Content $log | Out-Host};throw "Smoke exit $($p.ExitCode)"}
  Write-Host "Smoke launcher exited successfully: $folder"
  if($variant -ne "m0e0" -and (Test-Path (Join-Path $folder "Data/Profile"))){throw "Experimental launch touched default profile"}
  foreach($f in @("$profileRel/Local State","$profileRel/Default/Preferences")){if(!(Test-Path (Join-Path $folder $f))){throw "Profile initialization missing: $f"}}
}
Copy-Item -LiteralPath $stage -Destination $test -Recurse -Force
$appBefore=Snapshot @((Join-Path $test 'App'))
Run-Smoke $test
if((Snapshot @((Join-Path $test 'App'))) -cne $appBefore){throw 'Browser wrote inside immutable App payload'}
$empty=Join-Path $test "$profileRel/portable-empty-test/nested";New-Item -ItemType Directory -Path $empty -Force | Out-Null
$marker=Join-Path $test "$profileRel/portable-marker.txt";Set-Content -LiteralPath $marker 'persisted smoke marker'
Move-Item -LiteralPath $test -Destination $relocated
Run-Smoke $relocated
if(!(Test-Path (Join-Path $relocated "$profileRel/portable-empty-test/nested")) -or (Get-Content (Join-Path $relocated "$profileRel/portable-marker.txt") -Raw).Trim() -ne 'persisted smoke marker'){throw 'Profile relocation lost sentinel'}
if((Snapshot $hostRoots) -cne $before){throw 'Known host browser directory changed; manual source audit needed'}
[ordered]@{passed=$true;flag_variant=$variant;headless_execution=$true;profile_initialized=$true;folder_relocation=$true;empty_directory_preserved=$true;known_host_directory_snapshot=$true;network_guard='headless wildcard diagnostic only';online_feed_isolation='not run';cross_drive='not run';installer_upgrade='not run';platform_updater='not run'} | ConvertTo-Json | Set-Content work/smoke.json -Encoding utf8NoBOM
