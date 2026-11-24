param(
    [ValidateSet('Global', 'Local')][string]$Scope = 'Local',
    [string]$ProjectPath = (Get-Location).Path,
    [string]$HomePath = $HOME,
    [string]$ExpectedSourcePath,
    [switch]$Status,
    [switch]$WhatIf
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'skill-link.ps1')
try {
    $repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
    $expected = if ($ExpectedSourcePath) { [IO.Path]::GetFullPath($ExpectedSourcePath) } else { $repo }
    $base = if ($Scope -eq 'Global') { $HomePath } else { $ProjectPath }
    $base = [IO.Path]::GetFullPath($base)
    $parent = Join-Path $base '.agents/skills'
    $target = Join-Path $parent 'korean-official-writing'
    $markerPath = Join-Path $parent '.korean-official-writing-install.txt'
    if ($Status) { Show-Status $target $Scope $markerPath $repo; exit 0 }
    $link = Get-LinkInfo $target
    $marker = Get-Marker $markerPath
    if ($null -eq $link -and $null -eq $marker) { Write-Output '미설치 상태입니다. 변경하지 않았습니다.'; exit 0 }
    if ($null -eq $link -or $link.Kind -eq 'Other') { throw '링크가 아닌 대상 또는 고아 설치 기록을 보호합니다.' }
    if ($null -eq $marker -or $marker.Kind -ne $link.Kind -or
        -not (Same-Path $marker.Target $target) -or
        -not (Same-Path $marker.Source $link.Source) -or
        -not (Same-Path $expected $link.Source)) {
        throw '설치 기록, 링크 원본 또는 예상 원본이 일치하지 않아 제거하지 않습니다.'
    }
    if ($WhatIf) { Write-Output "예정: 링크와 설치 기록만 제거 — $target"; exit 0 }
    [IO.Directory]::Delete($target)
    Remove-Item -LiteralPath $markerPath -Force
    Write-Output "링크 제거 완료: $target (원본 보존: $($link.Source))"
} catch { Write-Error "제거 실패: $_"; exit 1 }
