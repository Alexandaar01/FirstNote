"""Make a license key for a buyer. Run by Alex (or his payment page's hook), never shipped in the app.

  python tools/make_license_key.py --new-keypair        # one time: makes a private seed + public key
  python tools/make_license_key.py --seed-file private.txt [--buyer buyer@example.com]

The seed is read from a file or the FIRSTNOTE_LICENSE_SEED environment variable (64 hex letters),
so it never has to appear on a command line. Prints the key, one line, for the buyer's receipt.
Only a short fingerprint of the buyer's email is put in the key, never the email itself.
"""

import argparse
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firstnote import ed25519, license as lic  # noqa: E402


def read_seed(file):
    text = open(file, encoding="utf-8").read() if file else os.environ.get("FIRSTNOTE_LICENSE_SEED", "")
    found = re.findall(r"\b[0-9a-fA-F]{64}\b", text)
    if not found:
        sys.exit("No 64-letter hex seed found (use --seed-file or FIRSTNOTE_LICENSE_SEED).")
    return bytes.fromhex(found[-1])        # the private seed is the last 64-hex value in the file


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--new-keypair", action="store_true")
    ap.add_argument("--seed-file")
    ap.add_argument("--creator", action="store_true", help="make the creator key (for Alex only, works in every version)")
    ap.add_argument("--buyer", help="buyer email or order number (only a fingerprint goes in the key)")
    a = ap.parse_args()
    if a.new_keypair:
        seed = os.urandom(32)
        print("Private seed (SECRET, keep it out of git):", seed.hex())
        print("Public key (put in firstnote/license.py PUBLIC_KEY_HEX):", ed25519.public_key(seed).hex())
        return
    seed = read_seed(a.seed_file)
    if ed25519.public_key(seed).hex() != lic.PUBLIC_KEY_HEX:
        sys.exit("This seed does not match the public key in the app. Keys made with it would not work.")
    tag = hashlib.sha256(a.buyer.strip().lower().encode()).digest()[:8] if a.buyer else None
    print(lic.make_key(seed, tag, edition=lic.EDITION_CREATOR if a.creator else lic.EDITION_BUYER))


if __name__ == "__main__":
    main()
