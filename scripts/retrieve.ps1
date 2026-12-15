param([Parameter(Mandatory)][string]$Kind,[Parameter(Mandatory)][string]$Reference)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if(Test-Path dist){throw 'dist already exists'}
New-Item -ItemType Directory dist | Out-Null
if($Kind -eq 'actions-run'){
  if($Reference -notmatch '^\d+$'){throw 'Run ID must be numeric'}
  $json=gh api "repos/$env:GITHUB_REPOSITORY/actions/runs/$Reference"
  if($LASTEXITCODE -ne 0){throw 'Cannot verify original run'}
  $r=$json | ConvertFrom-Json
  if($r.path -notmatch '^\.github/workflows/build\.yml(?:@.*)?$' -or $r.status -ne 'completed' -or $r.event -ne 'workflow_dispatch' -or $r.head_repository.full_name -ne $env:GITHUB_REPOSITORY){throw 'Run is not a completed same-repository full-build workflow'}
  gh run download $Reference --repo $env:GITHUB_REPOSITORY --name compass-portableapps --dir dist
  if($LASTEXITCODE -ne 0){throw 'Artifact unavailable or expired'}
  # Remove old installer outputs only from newly downloaded scratch folder.
  Get-ChildItem dist -File | Where-Object {$_.Name -like '*.paf.exe*' -or $_.Name -eq 'output-set.json'} | Remove-Item -Force
}elseif($Kind -eq 'release-tag'){
  if($Reference -notmatch '^portable-(rc|prod)-m[01]e[01]-portableapps-(custom-nsis|official|both)-full-v\d{8}\.\d{4}-b\d+r\d+$'){throw 'Not a full PortableApps release tag'}
  $json=gh release view $Reference --repo $env:GITHUB_REPOSITORY --json body,isDraft
  if($LASTEXITCODE -ne 0){throw 'Cannot verify release'}
  $r=$json | ConvertFrom-Json
  if($r.isDraft -or $r.body -notmatch '<!-- portable-release-publisher:managed:v2 -->'){throw 'Not a published publisher-managed release'}
  gh release download $Reference --repo $env:GITHUB_REPOSITORY --pattern '*.zip' --pattern 'SHA256SUMS.txt' --dir dist
  if($LASTEXITCODE -ne 0){throw 'Release ZIP/checksum unavailable'}
}else{throw 'Unknown reference type'}
