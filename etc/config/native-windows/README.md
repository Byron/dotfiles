# Native Fish in Rustty/tmuxx

From PowerShell in this dotfiles checkout:

```powershell
./bin/install-native-fish.ps1 -ApplyToRunningServer
```

The default shell is the native release at
`../fish-shell/target/x86_64-pc-windows-msvc/release/fish.exe`.
Build it from the fish-shell checkout when updating the shell:

```powershell
cargo build --locked --release --bin fish --target x86_64-pc-windows-msvc
```

The installer generates `%APPDATA%/tmuxx/native-fish.conf` and points Rustty's
`%APPDATA%/rustty/rustty.txt` at it using `tmuxx-config-file`. Existing files are
backed up when changed; other Rustty settings are preserved. Optional `-FishExe`,
`-StarshipExe`, `-RusttyConfig`, `-TmuxxConfig` and `-TmuxxExe` parameters select
different paths. Rerun the installer if either checkout moves.

tmuxx launches Fish directly, with an empty `default-command`: no Bash/MSYS2,
PowerShell, or extra Fish launcher process is involved. `SHELL` points at that
release executable. `XDG_CONFIG_HOME` points at this directory, so Fish reads
`fish/config.fish` directly from the checkout. Programs launched from these panes
inherit that configuration root too. Interactive startup selects Bash-style Fish
input; `fish_input_mode fish` changes subsequent input back to Fish syntax.

`-ApplyToRunningServer` uses the tmuxx server selected by the current
`TMUXX_ENDPOINT`, or the default local server when unset. Run it from the Rustty
environment you want to update. It sources the generated config, changing new
panes without restarting existing shells. Existing pane commands, session-specific
shell settings, and explicit per-pane commands remain as configured. Without the
switch, only files change; source the generated file on the running server or
restart Rustty and its tmuxx owner to use it.

Reload Rustty configuration with Ctrl+Shift+comma after installation, including
when using `-ApplyToRunningServer`, so any later owner started by the running
Rustty process also loads the new file.

The startup adapter calls the selected native Starship executable directly and
uses the shared `../starship.toml`, including its Git branch/status/metrics
settings. `STARSHIP_CONFIG` and `STARSHIP_EXE` are resolved by the installer;
theme edits apply to subsequent prompts. Exit status, pipeline status, working
directory and the owned job count are passed to Starship.

With `eza` installed by Cargo, `ls` runs `eza` and `l` runs `eza -abgl`
(all entries, binary file sizes, group and long view), matching the shared `l`
shortcut. Both forward arguments unchanged, for example `ls -a` or
`l "C:/path with spaces"`. Open a new pane or run
`source "$XDG_CONFIG_HOME/fish/config.fish"` to load startup changes in an existing
native shell.

This is a separate native startup file. The full POSIX `../fish/config.fish`,
autoloaded functions, `conf.d` snippets and scripted key bindings still require
features absent from native Fish. Starship's regular `init fish` script also
uses unsupported hooks and can emit MSYS paths. The adapter currently supplies
the normal left prompt; right/transient prompts, vi-mode prompt changes, command
duration and repository background hooks remain unavailable. The MSYS2 installer
and configuration are separate and unchanged.

Validate installation and the real Starship prompt in an isolated tmuxx server:

```powershell
python tests/native_fish_tmuxx.py ../fish-shell/target/x86_64-pc-windows-msvc/release/fish.exe ../ghostty/target/release/Rustty/tmuxx.exe
```
