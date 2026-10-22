# Native Windows Fish startup for Rustty/tmuxx. The shared POSIX config remains
# in ../../fish/config.fish; its autoloading, hooks and scripted bindings need
# features that the native reader does not yet implement.

set -gx EDITOR hx
set -gx VISUAL hx
set -gx AZURE_OPENAI_BASE_URL https://openai-instance-g2.openai.azure.com/openai/v1

# Native PATH is a Fish list of Windows paths. Keep the inherited toolchain
# entries and add the same user tool directories as the common configuration.
for directory in "$HOME/.cargo/bin" "$HOME/.npm-global/bin"
    if test -d "$directory"; and not contains -- "$directory" $PATH
        set -gx PATH "$directory" $PATH
    end
end

# Listing shortcuts use the Cargo-installed eza on the native PATH.
function ls
    command eza $argv
end

# Match the long listing shortcut in the shared POSIX configuration.
function l
    command eza -abgl $argv
end

# Native Fish does not autoload the shared functions directory yet. Use the same
# Windows launcher as Git Bash, passing native paths and every argument through.
function codex-dev
    set -l launcher "$HOME/AppData/Local/Programs/CodexDev/codex-dev.ps1"
    if not test -f "$launcher"
        printf 'codex-dev: Installed launcher not found: %s\n' "$launcher" >&2
        return 1
    end
    command pwsh.exe -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "$launcher" $argv
end

# tmuxx supplies these checkout paths. This fallback also permits explicitly
# sourcing this adapter when FISH_DOTFILES_ROOT is set by another launcher.
if not set -q STARSHIP_CONFIG; and set -q FISH_DOTFILES_ROOT
    set -gx STARSHIP_CONFIG "$FISH_DOTFILES_ROOT/etc/config/starship.toml"
end
set -gx STARSHIP_SHELL fish

# The launcher resolves the executable once. An explicitly sourced adapter can
# discover the installed command without depending on an MSYS path conversion.
if not test -n "$STARSHIP_EXE"
    set -gx STARSHIP_EXE (type -p starship.exe)
end

if status is-interactive
    # This selects input syntax only: startup, state and evaluation stay Fish.
    fish_input_mode bash

    if test -n "$STARSHIP_EXE"
        function fish_prompt
            # Capture status and every pipeline status together, before any
            # prompt command can replace them. Fish restores them after drawing.
            set -l prompt_state $status $pipestatus
            set -l width
            if test -n "$COLUMNS"
                set width --terminal-width=$COLUMNS
            end
            command "$STARSHIP_EXE" prompt --path="$PWD" --status=$prompt_state[1] --pipestatus="$prompt_state[2..-1]" --jobs=(count (jobs -p)) --keymap=insert $width
            or printf 'fish> '
        end
    end
end

# Call Starship directly: its standard `init fish` currently emits MSYS paths
# and uses psub, event hooks and scripted bindings. Right/transient prompts,
# vi-mode prompt changes, duration tracking and repository background hooks are
# intentionally absent until the native reader has those integration points.
