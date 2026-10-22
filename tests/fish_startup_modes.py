"""Check one generated Fish loader with native and POSIX release executables.

Usage: python tests/fish_startup_modes.py NATIVE_FISH POSIX_FISH [DOTFILES_ROOT]

The actual shared configuration and its autoload directories are read through
private junctions. HOME, Fish state, and any GnuPG startup state stay temporary.
An older POSIX executable may not know the native predicate; the loader must
silently select its POSIX branch in that case too.
"""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native_fish", type=Path)
    parser.add_argument("posix_fish", type=Path)
    parser.add_argument("dotfiles", type=Path, nargs="?", default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("this fixture needs Windows PowerShell and a native/MSYS Fish pair")
    dotfiles = args.dotfiles.resolve()
    with tempfile.TemporaryDirectory(prefix="fish-startup-modes-") as temporary:
        root = Path(temporary)
        config_home = root / ".config"
        gnupg_home = root / "gnupg"
        gnupg_home.mkdir()
        install = [
            "pwsh.exe", "-NoLogo", "-NoProfile", "-File", str(dotfiles / "bin/install-fish.ps1"),
            "-DotfilesRoot", str(dotfiles), "-ConfigDirectory", str(config_home / "fish"),
        ]
        subprocess.run(install, check=True, capture_output=True, timeout=20,
                       creationflags=subprocess.CREATE_NO_WINDOW)
        env = dict(os.environ, HOME=temporary, USERPROFILE=temporary,
                   FISH_NATIVE_CONFIG_HOME=str(config_home), XDG_DATA_HOME=str(root / "data"),
                   XDG_CACHE_HOME=str(root / "cache"), GNUPGHOME=str(gnupg_home),
                   STARSHIP_CACHE=str(root / "starship-cache"))
        for name in ("FISH_DOTFILES_ROOT", "STARSHIP_CONFIG", "TMUX", "TMUXX_ENDPOINT",
                     "GPG_AGENT_INFO", "GPG_TTY", "SSH_AUTH_SOCK", "XDG_CONFIG_HOME"):
            env.pop(name, None)

        def run(executable, source, interactive=False, **overrides):
            result = subprocess.run(
                [str(executable.resolve()), *(["-i"] if interactive else []), "-c", source],
                env=dict(env, **overrides), cwd=root,
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=20, creationflags=subprocess.CREATE_NO_WINDOW,
            )
            output = result.stdout.decode("utf-8", errors="replace").replace("\r", "")
            errors = result.stderr.decode("utf-8", errors="replace")
            assert result.returncode == 0, (result.returncode, output, errors)
            assert "is-native-windows: invalid" not in errors, errors
            return output

        # Native command mode skips automatic startup; tmuxx covers its actual
        # interactive startup. Explicitly source this same loader for dispatch.
        loader_path = (config_home / "fish/config.fish").as_posix().replace("'", "\\'")
        try:
            native = run(
                args.native_fish,
                f"source '{loader_path}';"
                "status is-native-windows; printf 'NATIVE_BACKEND:%s\\n' $status;"
                "printf 'NATIVE_EDITORS:%s|%s\\n' $EDITOR $VISUAL;"
                "printf 'NATIVE_ROOT:%s\\n' $FISH_DOTFILES_ROOT;"
                "functions -q ls; printf 'NATIVE_LS:%s\\n' $status",
                MSYSTEM="MINGW64", SHELL=r"C:\Program Files\Git\usr\bin\bash.exe",
            )
            assert "NATIVE_BACKEND:0\n" in native, native
            assert "NATIVE_EDITORS:hx|hx\n" in native, native
            assert "NATIVE_ROOT:" + dotfiles.as_posix() + "\n" in native, native
            assert "NATIVE_LS:0\n" in native, native

            posix = run(
                args.posix_fish,
                "if status is-native-windows 2>/dev/null; echo WRONG_BACKEND;"
                "else; echo POSIX_BACKEND; end;"
                "printf 'POSIX_EDITORS:%s|%s\\n' $EDITOR $VISUAL;"
                "set -q FISH_DOTFILES_ROOT; printf 'POSIX_NATIVE_ROOT:%s\\n' $status;"
                "functions -q g; printf 'POSIX_CONF_D:%s\\n' $status;"
                "git_main_branch >/dev/null 2>/dev/null;"
                "functions -q git_main_branch; printf 'POSIX_FUNCTION:%s\\n' $status;"
                "functions --details git_main_branch;"
                "echo POSIX_COMPLETIONS_BEGIN; complete -C 'dua --thr'; echo POSIX_DONE",
                MSYSTEM="native-windows", SHELL=str(args.native_fish.resolve()),
            )
            for expected in ("POSIX_BACKEND", "POSIX_EDITORS:hx|hx", "POSIX_NATIVE_ROOT:1",
                             "POSIX_CONF_D:0", "POSIX_FUNCTION:0", "POSIX_DONE"):
                assert expected in posix.splitlines(), (expected, posix)
            assert "WRONG_BACKEND" not in posix, posix
            assert any(line.replace("\\", "/").endswith("/git_main_branch.fish")
                       for line in posix.splitlines()), posix
            assert any(line.startswith("--threads\t") for line in posix.splitlines()), posix
            interactive = run(
                args.posix_fish,
                "functions -q fish_prompt fish_right_prompt __starship_set_job_count;"
                "printf 'POSIX_STARSHIP_FUNCTIONS:%s\\n' $status;"
                "printf 'POSIX_STARSHIP_SHELL:%s\\n' $STARSHIP_SHELL;"
                "printf 'POSIX_STARSHIP_CONFIG:%s\\n' $STARSHIP_CONFIG;"
                "functions -q __abbr_multicd; printf 'POSIX_INTERACTIVE_CONFIG:%s\\n' $status",
                interactive=True, TERM="xterm-256color",
                MSYSTEM="native-windows", SHELL=str(args.native_fish.resolve()),
            )
            for expected in ("POSIX_STARSHIP_FUNCTIONS:0", "POSIX_STARSHIP_SHELL:fish",
                             "POSIX_INTERACTIVE_CONFIG:0"):
                assert expected in interactive.splitlines(), (expected, interactive)
            assert any(line.startswith("POSIX_STARSHIP_CONFIG:")
                       and line.replace("\\", "/").endswith("/etc/config/starship.toml")
                       for line in interactive.splitlines()), interactive
            print("PASS shared Fish startup: native backend independent of MSYS/SHELL, "
                  "POSIX interactive config/Starship, conf.d, function/completion autoload "
                  "through shared junctions")
        finally:
            # Shared POSIX config may start a private GnuPG agent. Stop only
            # processes associated with the explicitly temporary homedir.
            gpgconf = shutil.which("gpgconf")
            if gpgconf:
                subprocess.run([gpgconf, "--homedir", str(gnupg_home), "--kill", "all"],
                               env=env, cwd=root, stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               timeout=10, creationflags=subprocess.CREATE_NO_WINDOW)


if __name__ == "__main__":
    main()
