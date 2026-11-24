param(
    [ValidateSet('Global', 'Local')][string]$Scope = 'Local',
    [string]$ProjectPath = (Get-Location).Path,
    [string]$HomePath = $HOME,
    [switch]$Status,
    [switch]$WhatIf
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'skill-link.ps1')
try {
    $repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
    $base = if ($Scope -eq 'Global') { $HomePath } else { $ProjectPath }
    $base = [IO.Path]::GetFullPath($base)
    if (-not (Test-Path -LiteralPath $base -PathType Container)) { throw "기준 디렉터리가 없습니다: $base" }
    $parent = Join-Path $base '.agents/skills'
    $target = Join-Path $parent 'korean-official-writing'
    $markerPath = Join-Path $parent '.korean-official-writing-install.txt'
    $otherBase = if ($Scope -eq 'Global') { $ProjectPath } else { $HomePath }
    if (Test-Path -LiteralPath $otherBase -PathType Container) {
        $otherTarget = Join-Path ([IO.Path]::GetFullPath($otherBase)) '.agents/skills/korean-official-writing'
        if (-not (Same-Path $otherTarget $target) -and $null -ne (Get-LinkInfo $otherTarget)) {
            Write-Warning "다른 범위에도 같은 Skill 이름이 있습니다: $otherTarget"
        }
    }
    if ($Status) { Show-Status $target $Scope $markerPath $repo; exit 0 }
    Test-SkillSource $repo
    $link = Get-LinkInfo $target
    $marker = Get-Marker $markerPath
    if ($null -ne $link) {
        if ($link.Kind -eq 'Other') { throw "기존 일반 파일·디렉터리를 보호합니다: $target" }
        if (-not (Same-Path $link.Source $repo)) { throw "다른 원본을 가리키는 링크가 있습니다: $($link.Source)" }
        if ($null -eq $marker -or -not (Same-Path $marker.Source $repo) -or
            -not (Same-Path $marker.Target $target) -or $marker.Kind -ne $link.Kind) {
            throw "같은 원본의 링크이지만 설치 기록이 없어 인수하지 않습니다: $target"
        }
        Write-Output '이미 설치되어 있습니다. 변경하지 않았습니다.'
        Show-Status $target $Scope $markerPath $repo
        exit 0
    }
    if ($null -ne $marker) { throw "링크 없이 설치 기록만 남아 있습니다. 수동 확인이 필요합니다: $markerPath" }
    if ($WhatIf) { Write-Output "예정: $target -> $repo (SymbolicLink, 실패하면 Junction)"; exit 0 }
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
    $kind = 'SymbolicLink'
    try {
        if ($env:KOW_TEST_SYMLINK_FAILURE -eq '1') { throw '테스트용 Symbolic Link 실패' }
        New-Item -ItemType SymbolicLink -Path $target -Target $repo -ErrorAction Stop | Out-Null
    }
    catch {
        $reason = $_.Exception.Message
        if ($null -ne (Get-LinkInfo $target)) { throw "Symbolic Link 실패 후 대상이 생성되어 중단합니다: $reason" }
        try { New-Item -ItemType Junction -Path $target -Target $repo -ErrorAction Stop | Out-Null; $kind = 'Junction' }
        catch { throw "Symbolic Link 실패: $reason / Junction 실패: $($_.Exception.Message). 디렉터리 권한 또는 보안 정책을 확인하세요." }
    }
    try {
        @('korean-official-writing-link-v1', $repo, $kind, $target) -join "`n" |
            Set-Content -LiteralPath $markerPath -Encoding utf8 -NoNewline -ErrorAction Stop
        Test-SkillSource $target
    } catch {
        [IO.Directory]::Delete($target)
        if (Test-Path -LiteralPath $markerPath) { Remove-Item -LiteralPath $markerPath -Force }
        throw
    }
    Show-Status $target $Scope $markerPath $repo
} catch { Write-Error "설치 실패: $_"; exit 1 }
