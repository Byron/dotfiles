# Install a shared startup dispatcher for native Windows and MSYS Fish.
[CmdletBinding()]
param(
    [string]$DotfilesRoot = (Join-Path $PSScriptRoot '..'),
    [string]$ConfigDirectory = '',
    [string]$FishExe = ''
)

$ErrorActionPreference = 'Stop'
$DotfilesRoot = (Resolve-Path -LiteralPath $DotfilesRoot).Path
$source = (Resolve-Path -LiteralPath (Join-Path $DotfilesRoot 'etc/config/fish')).Path
$nativeSource = (Resolve-Path -LiteralPath (Join-Path $DotfilesRoot 'etc/config/native-windows/fish/config.fish')).Path

if (!$ConfigDirectory) {
    # An optional POSIX executable can still identify a different MSYS home.
    # Do not use Git's cygpath: its mount table may differ from this Fish runtime.
    if ($FishExe) {
        $FishExe = (Resolve-Path -LiteralPath $FishExe).Path
        $reported = & $FishExe --no-config -c 'printf "%s\n" "$__fish_config_dir"'
        if ($LASTEXITCODE -ne 0) { throw 'Could not query the Fish configuration directory.' }
        $reported = ($reported -join "`n").Trim()
        if ($reported -match '^/cygdrive/([a-zA-Z])/(.*)$' -or $reported -match '^/([a-zA-Z])/(.*)$') {
            $ConfigDirectory = $Matches[1] + ':/' + $Matches[2]
        } elseif ($reported -match '^[a-zA-Z]:[/\\]') {
            $ConfigDirectory = $reported
        } elseif ($reported) {
            throw 'This MSYS mount needs an explicit Windows -ConfigDirectory path.'
        }
    }
    if (!$ConfigDirectory) { $ConfigDirectory = Join-Path $env:USERPROFILE '.config/fish' }
}
$destination = [IO.Path]::GetFullPath($ConfigDirectory)

function Quote-FishLiteral([string]$Value) {
    if ($Value -match '[\x00-\x1f\x7f]') { throw 'Configuration paths cannot contain control characters.' }
    return "'" + $Value.Replace('\', '/').Replace("'", "\'") + "'"
}

# Both runtimes accept C:/... source paths. The predicate describes the running
# Fish backend, independent of inherited MSYSTEM, SHELL or input language.
$loader = @(
    '# Managed by dotfiles/bin/install-fish.ps1; edit configuration in the checkout.'
    'if status is-native-windows 2>/dev/null'
    ('    set -gx FISH_DOTFILES_ROOT ' + (Quote-FishLiteral $DotfilesRoot))
    ('    set -gx STARSHIP_CONFIG ' + (Quote-FishLiteral (Join-Path $DotfilesRoot 'etc/config/starship.toml')))
    ('    source ' + (Quote-FishLiteral $nativeSource))
    'else'
    ('    source ' + (Quote-FishLiteral (Join-Path $source 'config.fish')))
    'end'
) -join "`n"
$loader += "`n"

New-Item -ItemType Directory -Path $destination -Force | Out-Null
$backup = Join-Path $destination ('backup-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N').Substring(0, 8))

function Backup-Existing([string]$Path) {
    if (Test-Path -LiteralPath $Path) {
        # Only move these known children of the resolved fish config directory.
        if ([IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($Path)) -ne $destination) {
            throw "Refusing to move a path outside $destination"
        }
        New-Item -ItemType Directory -Path $backup -Force | Out-Null
        Move-Item -LiteralPath $Path -Destination (Join-Path $backup (Split-Path $Path -Leaf))
    }
}

# Junctions work without Windows symlink privileges and include newly added files.
# Leave fish_variables and other mutable state in the user's config directory.
foreach ($name in @('conf.d', 'functions', 'completions')) {
    $target = Join-Path $source $name
    $link = Join-Path $destination $name
    $existing = Get-Item -LiteralPath $link -Force -ErrorAction SilentlyContinue
    if ($existing -and $existing.LinkType -eq 'Junction' -and $existing.Target -eq $target) {
        continue
    }
    Backup-Existing $link
    New-Item -ItemType Junction -Path $link -Target $target | Out-Null
}

$config = Join-Path $destination 'config.fish'
if (-not (Test-Path -LiteralPath $config) -or [IO.File]::ReadAllText($config) -ne $loader) {
    Backup-Existing $config
    [IO.File]::WriteAllText($config, $loader, [Text.UTF8Encoding]::new($false))
}

Write-Output "Installed fish configuration in $destination"
if (Test-Path -LiteralPath $backup) {
    Write-Output "Previous configuration saved in $backup"
}
Write-Output 'Open a new Rustty/tmuxx pane to load it.'
