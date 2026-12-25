"""Ed25519 signatures (RFC 8032) in plain Python, so license keys can be checked with no extra libraries.

Checking one key takes a few hundredths of a second. The app only ever calls verify();
sign() and public_key() are used by tools/make_license_key.py, which Alex runs with his private key.
"""

import hashlib

P = 2 ** 255 - 19
L = 2 ** 252 + 27742317777372353535851937790883648493
D = -121665 * pow(121666, P - 2, P) % P
I = pow(2, (P - 1) // 4, P)


def _inv(x):
    return pow(x, P - 2, P)


def _xrecover(y):
    xx = (y * y - 1) * _inv(D * y * y + 1)
    x = pow(xx, (P + 3) // 8, P)
    if (x * x - xx) % P:
        x = x * I % P
    if x % 2:
        x = P - x
    return x


BY = 4 * _inv(5) % P
B = (_xrecover(BY), BY, 1, _xrecover(BY) * BY % P)
ZERO = (0, 1, 1, 0)


def _add(p, q):
    a = (p[1] - p[0]) * (q[1] - q[0]) % P
    b = (p[1] + p[0]) * (q[1] + q[0]) % P
    c = 2 * p[3] * q[3] * D % P
    d = 2 * p[2] * q[2] % P
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % P, g * h % P, f * g % P, e * h % P)


def _mul(s, p):
    q = ZERO
    while s:
        if s & 1:
            q = _add(q, p)
        p = _add(p, p)
        s >>= 1
    return q


def _encode(p):
    zi = _inv(p[2])
    x, y = p[0] * zi % P, p[1] * zi % P
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _decode(s):
    if len(s) != 32:
        raise ValueError("bad point")
    y = int.from_bytes(s, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    if y >= P:
        raise ValueError("bad point")
    x = _xrecover(y)
    if (x * x - (y * y - 1) * _inv(D * y * y + 1)) % P:
        raise ValueError("bad point")
    if x & 1 != sign:
        x = P - x
    return (x, y, 1, x * y % P)


def _h(m):
    return int.from_bytes(hashlib.sha512(m).digest(), "little")


def _expand(seed):
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def public_key(seed):
    """The 32-byte public key for a 32-byte private seed."""
    return _encode(_mul(_expand(seed)[0], B))


def sign(seed, message):
    a, prefix = _expand(seed)
    pub = _encode(_mul(a, B))
    r = _h(prefix + message) % L
    rs = _encode(_mul(r, B))
    s = (r + _h(rs + pub + message) * a) % L
    return rs + s.to_bytes(32, "little")


def verify(pub, message, signature):
    """True only for a genuine signature of this message by this public key."""
    try:
        if len(signature) != 64 or len(pub) != 32:
            return False
        a = _decode(pub)
        r = _decode(signature[:32])
        s = int.from_bytes(signature[32:], "little")
        if s >= L:
            return False
        k = _h(signature[:32] + pub + message) % L
        left = _mul(s, B)
        right = _add(r, _mul(k, a))
        return _encode(left) == _encode(right)
    except ValueError:
        return False
