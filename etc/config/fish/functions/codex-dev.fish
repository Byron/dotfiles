function codex-dev --description 'Run development Codex using the Windows launcher or Azure OpenAI'
    switch (uname -s)
        case 'MSYS*' 'MINGW*' 'CYGWIN*'
            # Use the same launcher as Git Bash; it owns Windows authentication.
            set -l launcher "$HOME/AppData/Local/Programs/CodexDev/codex-dev.ps1"
            if not test -f "$launcher"
                printf 'codex-dev: Installed launcher not found: %s\n' "$launcher" >&2
                return 1
            end
            set -l windows_launcher (cygpath -w -- "$launcher"); or return
            command pwsh.exe -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "$windows_launcher" $argv
            return $status
    end

    __codex_with_azure_key "$HOME/.cargo/bin/codex-dev/bin/codex" --profile azure $argv
end
