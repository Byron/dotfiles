"""Add the wall-clock 'record' command to a disposable GitButler source tree."""
from pathlib import Path
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("snapshot", type=Path)
args = parser.parse_args()
file = args.snapshot / "crates/but-gpui/src/dev.rs"
source = file.read_text()
marker = '                    "perf" => {'
if source.count(marker) != 1 or '"record" =>' in source:
    raise SystemExit("Check the dev-script dispatch loop and existing record support first.")
block = Path(__file__).with_name("record.rs").read_text()
file.write_text(source.replace(marker, block + marker))
