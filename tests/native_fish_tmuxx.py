"""Validate native Fish installation and Starship in a private tmuxx owner.

Usage: python tests/native_fish_tmuxx.py FISH_EXE TMUXX_EXE [DOTFILES_ROOT]
Requires native Windows, PowerShell, and the installed native Starship executable.
Existing Rustty settings, tmuxx servers and shell history are not modified.
"""

import argparse
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
import time
import uuid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fish", type=Path)
    parser.add_argument("tmuxx", type=Path)
    parser.add_argument("dotfiles", type=Path, nargs="?", default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("this test requires native Windows and tmuxx ConPTY")
    dotfiles = args.dotfiles.resolve()
    starship = shutil.which("starship.exe")
    if not starship:
        parser.error("starship.exe must be installed and on PATH")
    label = "native-dotfiles-" + uuid.uuid4().hex
    base = [str(args.tmuxx.resolve()), "-L", label]
    with tempfile.TemporaryDirectory(prefix="native-fish-dotfiles-") as temporary:
        root = Path(temporary)
        fish_config_home = root / "config"
        cache = root / "starship-cache"
        cache.mkdir()
        next_directory = root / "next directory"
        next_directory.mkdir()
        tmux_config = root / "tmuxx.conf"
        rustty_config = root / "rustty.txt"
        rustty_config.write_text("renderer = auto\n", encoding="utf-8")
        install = ["pwsh.exe", "-NoLogo", "-NoProfile", "-File",
                   str(dotfiles / "bin/install-native-fish.ps1"),
                   "-DotfilesRoot", str(dotfiles), "-FishExe", str(args.fish.resolve()),
                   "-StarshipExe", starship, "-RusttyConfig", str(rustty_config),
                   "-TmuxxConfig", str(tmux_config),
                   "-FishConfigHome", str(fish_config_home)]
        subprocess.run(install, check=True, capture_output=True, timeout=20,
                       creationflags=subprocess.CREATE_NO_WINDOW)
        loader = fish_config_home / "fish" / "config.fish"
        links = [fish_config_home / "fish" / name for name in ("conf.d", "functions", "completions")]

        def installed_state():
            for link in links:
                assert link.lstat().st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT, link
                assert link.resolve() == (dotfiles / "etc/config/fish" / link.name).resolve(), link
            return (
                rustty_config.read_bytes(), tmux_config.read_bytes(),
                loader.read_bytes(), loader.stat().st_mtime_ns,
                [(str(link.resolve()), link.lstat().st_ino, link.lstat().st_mtime_ns) for link in links],
                sorted(path.name for path in loader.parent.glob("backup-*")),
            )

        first = installed_state()
        subprocess.run(install, check=True, capture_output=True, timeout=20,
                       creationflags=subprocess.CREATE_NO_WINDOW)
        assert first == installed_state(), "reinstallation changed loader/junctions/configuration"
        loader_text = loader.read_text(encoding="utf-8")
        assert "status is-native-windows" in loader_text
        assert (dotfiles / "etc/config/native-windows/fish/config.fish").as_posix() in loader_text
        assert (dotfiles / "etc/config/fish/config.fish").as_posix() in loader_text
        assert rustty_config.read_text(encoding="utf-8").startswith("renderer = auto\n")
        assert "tmuxx-config-file = " in rustty_config.read_text(encoding="utf-8")
        with tmux_config.open("a", encoding="utf-8") as file:
            file.write("set -gw remain-on-exit on\n")
        env = dict(
            os.environ,
            XDG_CONFIG_HOME=str(root / "wrong-config"),
            XDG_DATA_HOME=str(root / "data"),
            XDG_CACHE_HOME=str(root / "cache"),
            STARSHIP_CACHE=str(cache),
            STARSHIP_LOG="error",
            TERM="xterm-256color",
            MSYSTEM="MINGW64",
            SHELL=r"C:\Program Files\Git\usr\bin\bash.exe",
        )
        for name in ("TMUX", "TMUXX_ENDPOINT"):
            env.pop(name, None)
        # Backend identity must not follow inherited MSYS/Bash environment data.
        probe = subprocess.run(
            [str(args.fish.resolve()), "--no-config", "-c", "status is-native-windows"],
            env=env, cwd=root, stdin=subprocess.DEVNULL, capture_output=True,
            timeout=10, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        assert probe.returncode == 0, (probe.stdout, probe.stderr)

        def run(*arguments, check=True):
            return subprocess.run(
                base + list(arguments), env=env, cwd=root,
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, timeout=10, check=check,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )

        def call(*arguments):
            return run(*arguments).stdout.decode("utf-8").replace("\r", "")

        def capture(escaped=False):
            return call("capture-pane", "-p", *(["-e"] if escaped else []),
                        "-t", pane, "-S", "-", "-E", "-")

        def wait_for(predicate, description):
            deadline = time.monotonic() + 15
            text = ""
            while time.monotonic() < deadline:
                text = capture()
                if predicate(text):
                    return text
                if "Unable to determine HOME_DIR" in text:
                    raise AssertionError("Starship cannot query the Windows home folder in this execution context:\n" + text)
                time.sleep(0.04)
            raise AssertionError(f"{description}:\n{text[-9000:]}")

        def prompt():
            return wait_for(lambda text: text.rstrip().endswith("❯"), "missing Starship prompt")

        def send(source):
            call("send-keys", "-t", pane, "-l", source)
            call("send-keys", "-t", pane, "Enter")

        def expect(line):
            wait_for(lambda text: line in text.splitlines(), f"missing {line!r}")
            prompt()

        owner = subprocess.Popen(
            base + ["-D", "-f", str(tmux_config)], env=env, cwd=root,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        pane = None
        try:
            deadline = time.monotonic() + 10
            while run("show-options", "-gwqv", "remain-on-exit", check=False).returncode:
                if owner.poll() is not None:
                    raise AssertionError(owner.stderr.read().decode("utf-8", errors="replace"))
                if time.monotonic() > deadline:
                    raise AssertionError("private tmuxx owner did not become ready")
                time.sleep(0.04)
            pane = call("new-session", "-dP", "-s", "adapter", "-x", "140", "-y", "45",
                        "-F", "#{pane_id}").strip()
            assert pane.startswith("%"), pane
            assert call("show-options", "-gqv", "default-shell").strip() == str(args.fish.resolve())
            assert call("show-options", "-gqv", "default-command").strip() == ""
            initial = prompt()
            assert root.name in initial, initial
            assert "fish>" not in initial, initial
            assert re.search(r"\x1b\[[0-9;:]*m", capture(escaped=True))

            send("adapter_loaded='yes'; echo ADAPTER_BASH:$adapter_loaded")
            expect("ADAPTER_BASH:yes")
            send("printf 'ADAPTER_ENV:%s|%s|%s\\n' \"$EDITOR\" \"$VISUAL\" \"$STARSHIP_SHELL\"")
            expect("ADAPTER_ENV:hx|hx|fish")
            send("printf 'ADAPTER_CONFIG:%s\\n' \"$STARSHIP_CONFIG\"")
            expect("ADAPTER_CONFIG:" + (dotfiles / "etc/config/starship.toml").as_posix())
            send("printf 'ADAPTER_NATIVE_CONFIG:%s\\n' \"$FISH_NATIVE_CONFIG_HOME\"")
            expect("ADAPTER_NATIVE_CONFIG:" + str(fish_config_home))
            send("set -q XDG_CONFIG_HOME; printf 'ADAPTER_XDG:%s\\n' \"$status\"")
            expect("ADAPTER_XDG:1")
            send("status is-native-windows; printf 'ADAPTER_NATIVE:%s\\n' \"$status\"")
            expect("ADAPTER_NATIVE:0")
            send("printf 'ADAPTER_SHELL:%s\\n' \"$SHELL\"")
            expect("ADAPTER_SHELL:" + str(args.fish.resolve()))
            send("false")
            prompt()
            send("printf 'ADAPTER_STATUS:%s\\n' \"$status\"")
            expect("ADAPTER_STATUS:1")
            send("false | true")
            prompt()
            send("printf 'ADAPTER_PIPELINE:%s\\n' \"$pipestatus\"")
            expect("ADAPTER_PIPELINE:1 0")
            send(f"cd '{next_directory.as_posix()}'")
            changed = prompt()
            assert "next directory" in changed.rstrip().splitlines()[-2], changed
            send("printf 'ADAPTER_CWD:%s\\n' \"$PWD\"")
            expect("ADAPTER_CWD:" + str(next_directory))
            final = capture(escaped=True)
            assert "native Windows Fish does not yet support" not in final, final
            assert "Starship disabled" not in final, final
            assert "panicked" not in final, final
            send("exit 0")
            deadline = time.monotonic() + 10
            while call("display-message", "-pt", pane, "#{pane_dead}|#{pane_dead_status}").strip() != "1|0":
                if time.monotonic() > deadline:
                    raise AssertionError("native shell did not exit cleanly")
                time.sleep(0.04)
            print("PASS native Fish installer/tmuxx launch: shared loader/junction idempotence, backend identity, Starship config/ANSI/cwd, Bash startup, status and pipeline preservation")
        finally:
            if owner.poll() is None:
                try:
                    run("kill-server", check=False)
                except (OSError, subprocess.SubprocessError):
                    pass
            try:
                owner.wait(timeout=10)
            except subprocess.TimeoutExpired:
                owner.kill()
                owner.wait(timeout=10)


if __name__ == "__main__":
    main()
