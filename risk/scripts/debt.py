"""Part E.5: list every `# shortcut: <limit> | upgrade: <path>` marker -> reports/debt.md (generated with git grep)."""
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "reports" / "debt.md"


def main() -> str:
    out = subprocess.run(["git", "grep", "-n", "# shortcut:", "--", "*.py"], capture_output=True, text=True,
                         cwd=Path(__file__).resolve().parent.parent).stdout.strip().splitlines()
    rows = []
    for line in out:
        loc, _, rest = line.partition(":# shortcut:") if ":# shortcut:" in line else line.partition("# shortcut:")
        loc = loc.split(":")[0] + ":" + loc.split(":")[1] if loc.count(":") >= 1 else loc
        limit, _, upgrade = rest.partition("| upgrade:")
        rows.append(f"| `{loc.strip()}` | {limit.strip()} | {upgrade.strip()} |")
    md = "# Sổ nợ kỹ thuật (`risk/`)\n\nSinh bằng `python -m scripts.debt` từ các dấu `# shortcut:` trong code.\n\n" \
         "| Vị trí | Giới hạn hiện tại | Hướng nâng cấp |\n|---|---|---|\n" + "\n".join(rows) + "\n"
    OUT.write_text(md, encoding="utf-8")
    return md


if __name__ == "__main__":
    print(main())
