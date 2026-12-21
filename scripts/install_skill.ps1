param(
    [ValidateSet("all", "antigravity", "claude", "codex", "agents")]
    [string]$Target = "all",
    [ValidateSet("copy", "junction")]
    [string]$Mode = "copy"
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$SkillName = "ieee-paper-writing"
$SourceDir = Join-Path $RepoRoot $SkillName

if (-not (Test-Path (Join-Path $SourceDir "SKILL.md"))) {
    throw "Skill source not found at $SourceDir"
}

$Targets = @{
    antigravity = Join-Path $env:USERPROFILE ".gemini\config\skills\$SkillName"
    claude      = Join-Path $env:USERPROFILE ".claude\skills\$SkillName"
    codex       = Join-Path $env:USERPROFILE ".codex\skills\$SkillName"
    agents      = Join-Path $env:USERPROFILE ".agents\skills\$SkillName"
}

$Selected = if ($Target -eq "all") { @("antigravity", "claude", "codex") } else { @($Target) }

foreach ($name in $Selected) {
    $dest = $Targets[$name]
    $parent = Split-Path -Parent $dest
    if (-not (Test-Path $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    if (Test-Path $dest) {
        $item = Get-Item $dest -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            cmd /c rmdir "$dest" | Out-Null
        } else {
            Remove-Item -Path $dest -Recurse -Force
        }
    }

    if ($Mode -eq "junction") {
        New-Item -ItemType Junction -Path $dest -Target $SourceDir | Out-Null
        Write-Host "[OK] Linked ($name): $dest -> $SourceDir"
    } else {
        Copy-Item -Path $SourceDir -Destination $dest -Recurse -Force
        Get-ChildItem -Path $dest -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
            Remove-Item -Recurse -Force
        Write-Host "[OK] Copied ($name): $dest"
    }
}

Write-Host "`nVerification:"
foreach ($name in $Selected) {
    $skillMd = Join-Path $Targets[$name] "SKILL.md"
    $runner  = Join-Path $Targets[$name] "scripts\run_all_checks.py"
    $ok = (Test-Path $skillMd) -and (Test-Path $runner)
    Write-Host ("  {0,-12} : {1} ({2})" -f $name, ($(if ($ok) { "INSTALLED" } else { "MISSING" })), $Targets[$name])
}
