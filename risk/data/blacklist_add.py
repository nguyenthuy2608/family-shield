"""Add an entry from an officially published source (number typed by hand + link); the script hashes it.

python -m data.blacklist_add "VCB 0011 0023 45678" account "Công an tỉnh X, 01/12/2026" https://... scam
"""
import sys

from app.blacklist import BLACKLIST_PATH, add_entry

if __name__ == "__main__":
    ident, kind, source, url, status = sys.argv[1:6]
    print(add_entry(BLACKLIST_PATH, ident, kind, source, url, status))
