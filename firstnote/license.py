"""Purchase license keys for FirstNote Studio. Checked on this computer; nothing is sent anywhere.

A key is a small signed note ("this key was issued"), made with a private key only Alex holds.
The app contains only the matching PUBLIC key, which can check a key but cannot make one.
One key unlocks every version of FirstNote Studio, old and new.

Switched ON (Alex, Dec 22): LICENSE_REQUIRED is True, so the app asks for a key at start. Set it False to turn the system off.
See docs/LICENSE-KEYS.md.
"""

import base64
import datetime
import json
import os

from . import ed25519

# --- Switches Alex fills in / flips for 1.0 -------------------------------------------------------
LICENSE_REQUIRED = True           # ON (Alex, Dec 22): the app asks for a key before it does anything.
PRICE_USD = 65                    # the one fixed price
BUY_URL = ""                      # Alex's payment page. Empty = the Buy button says "coming soon".
# The public half of the signing key (safe to publish). The private half is never in this repository.
PUBLIC_KEY_HEX = "6c59332a4379bbd94a04002cd7aace1321202d06a7f033a1f7aaf77111045c51"
# ---------------------------------------------------------------------------------------------------

PREFIX = "FNS1"
_DOMAIN = b"FirstNote Studio license v1\x00"
_EPOCH = datetime.date(2026, 1, 1)
_PAYLOAD = 12                     # format(1) + edition(1) + issued day(2) + buyer tag(8)


EDITION_BUYER, EDITION_CREATOR = 1, 2     # the creator key is Alex's own: it works in every version


def make_key(seed, buyer_tag=None, issued=None, edition=EDITION_BUYER):
    """Make a key (used by tools/make_license_key.py, which holds the private seed)."""
    tag = buyer_tag if buyer_tag is not None else os.urandom(8)
    if len(tag) != 8:
        raise ValueError("buyer tag must be 8 bytes")
    day = ((issued or datetime.date.today()) - _EPOCH).days
    payload = bytes([1, edition]) + day.to_bytes(2, "big") + tag
    sig = ed25519.sign(seed, _DOMAIN + payload)
    text = base64.b32encode(payload + sig).decode().rstrip("=")
    parts = [text[i:i + 6] for i in range(0, len(text), 6)]
    return PREFIX + "-" + "-".join(parts)


def check_key(text, public_key=None):
    """Return a dict {'buyer': hex tag, 'issued': date} for a genuine key, or None."""
    if not isinstance(text, str):
        return None
    raw = "".join(text.split()).upper().replace("-", "")
    if not raw.startswith(PREFIX):
        return None
    body = raw[len(PREFIX):]
    body += "=" * (-len(body) % 8)
    try:
        data = base64.b32decode(body)
    except Exception:
        return None
    if len(data) != _PAYLOAD + 64 or data[0] != 1:
        return None
    pub = public_key if public_key is not None else bytes.fromhex(PUBLIC_KEY_HEX)
    if not ed25519.verify(pub, _DOMAIN + data[:_PAYLOAD], data[_PAYLOAD:]):
        return None
    if data[1] not in (EDITION_BUYER, EDITION_CREATOR):
        return None
    return {"creator": data[1] == EDITION_CREATOR, "buyer": data[4:12].hex(), "issued": _EPOCH + datetime.timedelta(days=int.from_bytes(data[2:4], "big"))}


def license_file():
    from .library import data_dir
    return os.path.join(data_dir(), "license.json")


def saved_key(file=None):
    try:
        with open(file or license_file(), encoding="utf-8") as f:
            return json.load(f).get("key", "")
    except (OSError, ValueError, AttributeError):
        return ""


def activate(text, file=None, public_key=None):
    """Check a key and, if genuine, remember it on this computer. Returns True or False."""
    if check_key(text, public_key) is None:
        return False
    with open(file or license_file(), "w", encoding="utf-8") as f:
        json.dump({"key": "".join(text.split())}, f)
    return True


def is_unlocked(file=None, public_key=None):
    """True if the app may be used: the system is off, or a genuine key is saved."""
    if not LICENSE_REQUIRED:
        return True
    return check_key(saved_key(file), public_key) is not None


def status_text(file=None):
    if not LICENSE_REQUIRED:
        return "Free for now. Purchase keys start at version 1.0."
    info = check_key(saved_key(file))
    if info and info["creator"]:
        return "Creator key active."
    return "Licensed. Thank you!" if info else f"Not activated. One key unlocks every version (${PRICE_USD})."
