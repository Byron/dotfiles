These are my dotfiles, with enough automation to setup a new mac/account with the essentials,
and to keep it up to day.

### Fish, Codex skills, and tmuxx (Linux or macOS)

```sh
bash bin/install-shell.sh
tmuxx source-file "${XDG_CONFIG_HOME:-$HOME/.config}/tmuxx/tmux.conf"
```

This links fish's scripts and Starship configuration into the config directory,
and custom skills into `~/.agents/skills`, which Codex discovers automatically.
Existing files are backed up beside their replacements. Fish's history and
universal variables remain local to the machine.

New tmuxx panes run `~/.cargo/bin/fish --interactive-language=bash`; existing
panes keep their shells. Cargo binaries are added to fish's PATH before Starship
is initialized. The account's login shell is unchanged.

This tmuxx build requires an explicit configuration file when starting a daemon:
use `tmuxx -f ~/.config/tmuxx/tmux.conf ...`, or set
`tmuxx-config-file = ~/.config/tmuxx/tmux.conf` in the launching Rustty client.
Use your `XDG_CONFIG_HOME` path instead if it differs from `~/.config`.


### Bootstrapping

```
curl -sS https://raw.githubusercontent.com/Byron/dotfiles/master/bootstrap.sh | bash
```

### Windows fish (Rustty/tmuxx)

From PowerShell in this checkout, run:

```powershell
./bin/install-fish.ps1
```

This defaults to `../fish-shell/target/msys2/release/fish.exe`; pass `-FishExe`
to select another MSYS2 build. It asks fish for its configuration directory,
backs up existing configuration, and connects the startup config, functions,
completions, and snippets to this checkout. Future edits apply to new shells.
Universal variables stay local. Open a new Rustty/tmuxx pane after installing;
the existing shell launch command, including `--interactive-language=bash`,
can stay as configured.

On Windows, `codex-dev` uses the same PowerShell launcher as Git Bash:
`~/AppData/Local/Programs/CodexDev/codex-dev.ps1`. That launcher manages the
development executable and authentication instead of using macOS Keychain.
It selects the Azure profile. `codex` runs the installed CLI with its normal
configuration; `codex-azure` remains an explicit Azure wrapper.
