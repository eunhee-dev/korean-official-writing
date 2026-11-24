# 설치·제거 스크립트의 공통 읽기 전용 검사 함수.
Set-StrictMode -Version Latest

function Get-LinkInfo([string]$Path) {
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
    if ($null -eq $item) { return $null }
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0 -or
        $item.LinkType -notin @('SymbolicLink', 'Junction')) {
        return @{ Kind = 'Other'; Source = $null }
    }
    $raw = [string]@($item.Target)[0]
    if (-not [IO.Path]::IsPathRooted($raw)) { $raw = Join-Path (Split-Path $Path -Parent) $raw }
    return @{ Kind = [string]$item.LinkType; Source = [IO.Path]::GetFullPath($raw) }
}

function Same-Path([string]$A, [string]$B) {
    return [string]::Equals([IO.Path]::GetFullPath($A).TrimEnd('\'),
        [IO.Path]::GetFullPath($B).TrimEnd('\'), [StringComparison]::OrdinalIgnoreCase)
}

function Get-Marker([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
    $lines = @(Get-Content -LiteralPath $Path -Encoding utf8)
    if ($lines.Count -ne 4 -or $lines[0] -ne 'korean-official-writing-link-v1') {
        throw "설치 기록 형식이 올바르지 않습니다: $Path"
    }
    return @{ Source = $lines[1]; Kind = $lines[2]; Target = $lines[3] }
}

function Test-SkillSource([string]$Source) {
    foreach ($file in @('SKILL.md', 'references/style-guide.md', 'references/examples.md', 'references/sources.md')) {
        if (-not (Test-Path -LiteralPath (Join-Path $Source $file) -PathType Leaf)) {
            throw "필수 Skill 파일에 접근할 수 없습니다: $file"
        }
    }
    $skill = Get-Content -LiteralPath (Join-Path $Source 'SKILL.md') -Raw -Encoding utf8
    if ($skill -notmatch '(?s)\A---\s*\n(?<header>.*?)\n---') {
        throw 'SKILL.md의 YAML frontmatter가 없습니다.'
    }
    $header = $Matches.header
    if ($header -notmatch '(?m)^name:\s*korean-official-writing\s*$' -or
        $header -notmatch '(?m)^description:\s*\S') {
        throw 'SKILL.md의 name/description 메타데이터가 올바르지 않습니다.'
    }
}

function Show-Status([string]$Target, [string]$Scope, [string]$MarkerPath, [string]$Repo) {
    Write-Output "범위: $Scope"
    Write-Output "설치 경로: $Target"
    $link = Get-LinkInfo $Target
    if ($null -eq $link) {
        if (Test-Path -LiteralPath $MarkerPath) { Write-Output '상태: 링크 없이 설치 기록만 남음 (수동 확인 필요)' }
        else { Write-Output '상태: 미설치' }
        return
    }
    if ($link.Kind -eq 'Other') { Write-Output '상태: 일반 파일 또는 디렉터리 (보호됨)'; return }
    Write-Output "방식: $($link.Kind)"
    Write-Output "원본 경로: $($link.Source)"
    $marker = Get-Marker $MarkerPath
    $managed = $null -ne $marker -and (Same-Path $marker.Source $link.Source) -and
        (Same-Path $marker.Target $Target) -and $marker.Kind -eq $link.Kind
    Write-Output "설치 기록 일치: $managed"
    if (-not (Test-Path -LiteralPath $link.Source -PathType Container)) {
        Write-Output '상태: 링크 대상 없음 (원본 저장소 이동 여부 확인)'; return
    }
    try { Test-SkillSource $Target; Write-Output '상태: 파일·메타데이터 검사 통과' }
    catch { Write-Output "상태: 검사 실패 — $_"; return }
    $versionFile = Join-Path $link.Source 'VERSION'
    if (Test-Path -LiteralPath $versionFile -PathType Leaf) {
        Write-Output "원본 버전: $((Get-Content -LiteralPath $versionFile -Raw).Trim())"
    } else { Write-Output '원본 버전: 확인 불가' }
    if (-not (Same-Path $link.Source $Repo)) { Write-Output '주의: 현재 스크립트 저장소와 원본이 다릅니다.' }
    Write-Output 'Codex CLI 인식: 별도 확인 필요 (/skills 또는 $korean-official-writing)'
}
