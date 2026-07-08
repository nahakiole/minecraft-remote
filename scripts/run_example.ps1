$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Example = if ($args.Count -gt 0) { $args[0] } else { "inspect_state.py" }
$Remaining = if ($args.Count -gt 1) { $args[1..($args.Count - 1)] } else { @() }

if (-not $Example.EndsWith(".py")) {
    $Example = "$Example.py"
}

uv run python "examples/$Example" @Remaining
