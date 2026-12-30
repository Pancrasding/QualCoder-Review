"""Install QC Review from this unpacked directory. Requires Codex CLI and Python 3.10+."""
from pathlib import Path
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
PLUGIN = ROOT / "plugins" / "qc-review"


def main():
    if sys.version_info < (3, 10):
        raise SystemExit("Use Python 3.10 or newer.")
    cli = shutil.which("codex")
    if not cli:
        raise SystemExit("Install Codex CLI and put codex on PATH first.")
    config = PLUGIN / ".mcp.json"
    data = {"mcpServers": {"qc-review": {
        "command": sys.executable, "args": ["-I", "-B", str(PLUGIN / "bridge.py")]}}}
    if config.exists():
        if json.loads(config.read_text(encoding="utf-8")) != data:
            raise SystemExit("Existing local .mcp.json differs. Check it or extract into a new folder.")
    else:
        with config.open("x", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    subprocess.run([cli, "plugin", "marketplace", "add", str(ROOT)], check=True)
    subprocess.run([cli, "plugin", "add", "qc-review@qc-local"], check=True)
    # Check that the effective transport actually points at this copy.
    state = json.loads(subprocess.check_output([cli, "mcp", "get", "qc-review", "--json"]))
    if not state.get("enabled") or state.get("transport", {}).get("args") != data["mcpServers"]["qc-review"]["args"]:
        raise SystemExit("Check for an existing qc-local marketplace or a conflicting MCP configuration.")
    print("QC Review enabled. Keep this folder. Open a new Codex conversation.")


if __name__ == "__main__":
    main()
