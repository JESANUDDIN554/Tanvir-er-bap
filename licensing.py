"""Itraji Cliper licensing: signed license keys, an encrypted core
pack, signed file integrity, and basic anti-debug.

Design (offline, no server):
- Licenses are Ed25519-signed (see ed25519.py). The app embeds only
  the PUBLIC key; keys are minted by tools/issue_license.py with a
  private key that never ships.
- The license is LOAD-BEARING: the AI prompts and caption styles the
  app cannot work without live in corepack.enc, sealed with a random
  pack key. Each license carries that pack key wrapped under
  SHA-256(core_sig || machine_code) - core_sig being the issuer's
  signature over a fixed context string. Forging a license therefore
  needs the private key; copying one to another machine fails both
  the machine check and the unwrap; patching out the activation gate
  still leaves no pack key, so detection and rendering stay dead.
- Sealing construction (no third-party crypto in the packaged build):
  HMAC-SHA256 counter keystream + encrypt-then-MAC with independent
  subkeys - see seal()/open_sealed().
"""

import base64
import hashlib
import hmac
import json
import os

import ed25519

PUBLIC_KEY_HEX = ("34fff23bf9e19566cc8a898fb835c633"
                  "6f2bc54936c03775a7c8a98a72c5c2ae")
COREPACK_CONTEXT = b"ITRAJI-COREPACK-V1"
KEY_PREFIX = "ITRAJI1"


class LicenseError(Exception):
    """A license problem with a user-readable reason."""


# ---------------------------------------------------------------------------
# HMAC-SHA256 seal (encrypt-then-MAC, counter keystream)
# ---------------------------------------------------------------------------

def _subkey(key, label):
    return hmac.new(key, label, hashlib.sha256).digest()


def _keystream(enc_key, nonce, n):
    out = bytearray()
    ctr = 0
    while len(out) < n:
        out += hmac.new(enc_key, nonce + ctr.to_bytes(8, "big"),
                        hashlib.sha256).digest()
        ctr += 1
    return bytes(out[:n])


def seal(key, plaintext, aad=b""):
    """key: 32 bytes. Returns nonce(16) || ciphertext || tag(32)."""
    nonce = os.urandom(16)
    enc_key = _subkey(key, b"itraji-seal-enc")
    mac_key = _subkey(key, b"itraji-seal-mac")
    ks = _keystream(enc_key, nonce, len(plaintext))
    ct = bytes(a ^ b for a, b in zip(plaintext, ks))
    tag = hmac.new(mac_key, aad + nonce + ct, hashlib.sha256).digest()
    return nonce + ct + tag


def open_sealed(key, blob, aad=b""):
    """Inverse of seal(). Raises ValueError on any tampering."""
    if len(blob) < 16 + 32:
        raise ValueError("sealed blob too short")
    nonce, ct, tag = blob[:16], blob[16:-32], blob[-32:]
    mac_key = _subkey(key, b"itraji-seal-mac")
    expect = hmac.new(mac_key, aad + nonce + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(expect, tag):
        raise ValueError("sealed data failed its integrity check")
    enc_key = _subkey(key, b"itraji-seal-enc")
    ks = _keystream(enc_key, nonce, len(ct))
    return bytes(a ^ b for a, b in zip(ct, ks))


# ---------------------------------------------------------------------------
# Machine code
# ---------------------------------------------------------------------------

_machine_code_cache = None


def machine_code():
    """Short, copyable code identifying this computer.

    Windows: the MachineGuid from the registry. Elsewhere (dev/CI):
    a hash of the MAC address + hostname. Grouped XXXX-XXXX-XXXX-XXXX.
    """
    global _machine_code_cache
    if _machine_code_cache:
        return _machine_code_cache
    raw = None
    if os.name == "nt":
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Cryptography")
            raw, _ = winreg.QueryValueEx(key, "MachineGuid")
            winreg.CloseKey(key)
        except Exception:  # noqa: BLE001 - fall through to the fallback
            raw = None
    if not raw:
        import socket
        import uuid
        raw = "%012x:%s" % (uuid.getnode(),
                            os.environ.get("COMPUTERNAME")
                            or socket.gethostname())
    digest = hashlib.sha256(str(raw).encode("utf-8")).hexdigest().upper()
    _machine_code_cache = "-".join(
        digest[i:i + 4] for i in range(0, 16, 4))
    return _machine_code_cache


# ---------------------------------------------------------------------------
# License parsing + verification
# ---------------------------------------------------------------------------

def _b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _b64e(b):
    return base64.urlsafe_b64encode(b).decode("ascii").rstrip("=")


def _dev_bypass_enabled(base_dir=None):
    """Developer bypass for the integrity + anti-debug checks.
    Requires BOTH the ITRAJI_DEV=1 env var AND a marker file named
    .itraji-dev-marker in the app directory (developer-created,
    never shipped). The env var ALONE never bypasses anything in a
    shipped build: a user who merely sets the env var still fails
    the checks. verify_integrity() passes its base_dir; callers
    without one fall back to this module's own directory (the exe's
    directory when frozen)."""
    if os.environ.get("ITRAJI_DEV") != "1":
        return False
    if base_dir:
        app_dir = base_dir
    else:
        import sys
        if getattr(sys, "frozen", False):
            app_dir = os.path.dirname(
                os.path.abspath(sys.executable))
        else:
            app_dir = os.path.dirname(os.path.abspath(__file__))
    try:
        return os.path.isfile(
            os.path.join(app_dir, ".itraji-dev-marker"))
    except Exception:  # noqa: BLE001 - any lookup failure is "no"
        return False


def _exp_is_expired(exp):
    """Strict expiry check for a license payload's "exp" field.
    "never" never expires; a parseable ISO date (or datetime)
    expires when it is before today; ANYTHING else (unparseable
    string, wrong type) is treated as EXPIRED (fail closed).
    Replaces the old raw string compare, which trusted the local
    clock AND accepted any string that happened to sort after
    today's date."""
    import datetime
    exp = str(exp or "").strip()
    if exp == "never":
        return False
    try:
        day = datetime.date.fromisoformat(exp)
    except ValueError:
        try:
            day = datetime.datetime.fromisoformat(
                exp.replace("Z", "+00:00")).date()
        except ValueError:
            return True
    return day < datetime.date.today()


def verify_license(key_str):
    """Verify a license key string end to end.

    Returns (payload, pack_key_bytes). Raises LicenseError with a
    plain reason for every failure mode (bad format, bad signature,
    wrong machine, expired, bad core signature, bad pack unwrap).
    """
    parts = (key_str or "").strip().split(".")
    if len(parts) != 3 or parts[0] != KEY_PREFIX:
        raise LicenseError(
            "That doesn't look like an Itraji Cliper license key.")
    try:
        payload_bytes = _b64d(parts[1])
        sig = _b64d(parts[2])
    except Exception:  # noqa: BLE001
        raise LicenseError("That license key is damaged or incomplete.")
    pub = bytes.fromhex(PUBLIC_KEY_HEX)
    if not ed25519.verify(pub, parts[1].encode("ascii"), sig):
        raise LicenseError(
            "This license key is not genuine - its signature "
            "doesn't check out.")
    try:
        payload = json.loads(payload_bytes.decode("utf-8"))
    except Exception:  # noqa: BLE001
        raise LicenseError("That license key is damaged or incomplete.")
    lic_machine = str(payload.get("machine") or "")
    # A signed "ANY" key is the owner's universal key: it unlocks any
    # machine. Only the private-key holder can mint one, so it cannot
    # be forged - but whoever holds it can use it anywhere.
    if lic_machine != "ANY" and lic_machine != machine_code():
        raise LicenseError(
            "This key was issued for a different computer. Keys are "
            "tied to one machine - ask the seller for a key for this "
            "machine code.")
    exp = str(payload.get("exp") or "never")
    if _exp_is_expired(exp):
        raise LicenseError(
            "This license key expired on " + exp + ". Ask the seller "
            "for a renewal key.")
    try:
        core_sig = _b64d(str(payload["core_sig"]))
        wrapped = _b64d(str(payload["pk"]))
    except Exception:  # noqa: BLE001
        raise LicenseError("That license key is damaged or incomplete.")
    if not ed25519.verify(pub, COREPACK_CONTEXT, core_sig):
        raise LicenseError(
            "This license key is not genuine - its core signature "
            "doesn't check out.")
    wrap_machine = "ANY" if lic_machine == "ANY" else machine_code()
    wrap_key = hashlib.sha256(
        core_sig + wrap_machine.encode("ascii")).digest()
    try:
        pack_key = open_sealed(wrap_key, wrapped, aad=b"itraji-pack-key")
    except ValueError:
        raise LicenseError(
            "This license key could not unlock the app's core pack "
            "(it doesn't belong to this computer).")
    if len(pack_key) != 32:
        raise LicenseError("That license key is damaged or incomplete.")
    return payload, pack_key


def payload_max_clips(payload):
    """The optional signed clip allowance in a verified payload.

    The issuer (tools/issue_license.py --max-clips N) can bake a
    usage limit into a key: the signed payload then carries
    "max_clips": N. Because the field rides inside the Ed25519
    signature, it can neither be added, raised nor stripped after
    the fact - verification above has already authenticated the
    whole payload before this reader is ever called on it.

    Returns the positive int allowance, or None for UNLIMITED -
    which is what every key minted before this feature (and any
    key minted without the flag) means: the field absent, zero,
    negative or not an int at all is never a limit. Activation is
    untouched either way; enforcement lives in usage.py/app.py."""
    if not isinstance(payload, dict):
        return None
    v = payload.get("max_clips")
    if isinstance(v, bool) or not isinstance(v, int):
        return None
    return v if v > 0 else None


def load_corepack(base_dir, pack_key):
    """Decrypt corepack.enc with the license-derived pack key.
    Returns the pack dict. Raises LicenseError on failure."""
    path = os.path.join(base_dir, "corepack.enc")
    try:
        with open(path, "rb") as f:
            blob = f.read()
    except OSError:
        raise LicenseError(
            "The app's core pack file (corepack.enc) is missing - "
            "reinstall the app, then activate again.")
    try:
        data = open_sealed(pack_key, blob, aad=b"itraji-corepack-v1")
        return json.loads(data.decode("utf-8"))
    except Exception:  # noqa: BLE001
        raise LicenseError(
            "The app's core pack could not be unlocked with this "
            "key - the copy may be damaged or mismatched.")


# ---------------------------------------------------------------------------
# Runtime license state
# ---------------------------------------------------------------------------

_state = {"unlocked": False, "payload": None, "reason": "not activated",
          "key_fp": None, "tampered": False}


def state():
    return dict(_state)


def try_unlock(key_str, base_dir, load_pack):
    """Verify + unlock + load the core pack (via the caller's loader).
    Memoized per key fingerprint. Returns the state dict."""
    import hashlib as _h
    fp = _h.sha256((key_str or "").encode()).hexdigest()[:16]
    if _state["unlocked"] and _state["key_fp"] == fp:
        return state()
    if not (key_str or "").strip():
        _state.update(unlocked=False, payload=None,
                      reason="not activated", key_fp=fp)
        return state()
    try:
        payload, pack_key = verify_license(key_str)
        load_pack(load_corepack(base_dir, pack_key))
    except LicenseError as e:
        _state.update(unlocked=False, payload=None, reason=str(e),
                      key_fp=fp)
        return state()
    _state.update(unlocked=True, payload=payload, reason="", key_fp=fp)
    return state()


def require_unlocked():
    """Per-operation re-check. Returns None when the app is fully
    unlocked, else a plain reason string. Machine and expiry are
    re-evaluated cheaply; the signature verdict comes from the
    unlock-time verification (per process)."""
    if _state.get("tampered"):
        return "This copy of Itraji Cliper has been modified."
    if debugger_present():
        _state["tampered"] = True
        return "This copy of Itraji Cliper has been modified."
    if not _state["unlocked"] or not _state.get("payload"):
        return _state.get("reason") or "not activated"
    payload = _state["payload"]
    if str(payload.get("machine") or "") not in ("ANY", machine_code()):
        return "This key was issued for a different computer."
    exp = str(payload.get("exp") or "never")
    if _exp_is_expired(exp):
        return "This license key has expired."
    return None


def mark_tampered():
    _state["tampered"] = True
    _state["unlocked"] = False
    _state["reason"] = "This copy of Itraji Cliper has been modified."


# ---------------------------------------------------------------------------
# Anti-debug (Windows only, single well-known API, dev-safe)
# ---------------------------------------------------------------------------

def debugger_present():
    if os.name != "nt" or _dev_bypass_enabled():
        return False
    try:
        import ctypes
        return bool(ctypes.windll.kernel32.IsDebuggerPresent())
    except Exception:  # noqa: BLE001 - never fatal
        return False


# ---------------------------------------------------------------------------
# Signed integrity manifest over the loose distribution files
# ---------------------------------------------------------------------------

def _load_integrity_override(base_dir):
    """Read the loose integrity override an applied update pack left
    behind (see updater.py). An update pack carries a NEW signed
    manifest as a loose integrity.py (compiled code cannot be
    replaced in place); the updater verifies that manifest's
    signature and stores it here as JSON. Returns:
      None            - no override file (use the compiled manifest)
      (manifest, sig) - a parsed override; the caller verifies sig
      False           - the file exists but is malformed. That must
                        FAIL the check, never fall back: falling back
                        would let a half-written or forged override
                        silently un-pin the updated files.
    The override is exactly as trustworthy as integrity.py itself:
    same private key, same canonical signed bytes."""
    p = os.path.join(base_dir, "integrity_update.json")
    if not os.path.exists(p):
        return None
    try:
        with open(p, "r", encoding="utf-8") as f:
            doc = json.load(f)
        manifest = doc["manifest"]
        sig = bytes.fromhex(doc["signature_hex"])
        if not isinstance(manifest, dict) or not manifest:
            return False
        if not all(isinstance(k, str) and isinstance(v, str)
                   for k, v in manifest.items()):
            return False
        return (manifest, sig)
    except Exception:  # noqa: BLE001
        return False


def verify_integrity(base_dir):
    """Returns (ok, bad_relpath_or_None). Skipped only for a
    developer build: ITRAJI_DEV=1 AND a .itraji-dev-marker file in
    the app directory (see _dev_bypass_enabled) - the env var alone
    never skips the check in a shipped build.
    The manifest + its Ed25519 signature live in integrity.py, signed
    by the issuer - editing a covered file breaks the hash, and the
    manifest itself cannot be re-signed without the private key.
    A validly-signed loose override (integrity_update.json, left by
    an applied update pack) supersedes the compiled manifest."""
    if _dev_bypass_enabled(base_dir):
        return (True, None)
    override = _load_integrity_override(base_dir)
    if override is False:
        return (False, "integrity_update.json")
    if override is not None:
        manifest, sig = override
        sig_bad_name = "integrity_update.json"
    else:
        sig_bad_name = "integrity.py"
        try:
            import integrity as _integ
            manifest = _integ.MANIFEST
            sig = bytes.fromhex(_integ.SIGNATURE_HEX)
        except Exception:  # noqa: BLE001
            # no manifest module: fine for a source checkout, not for
            # the packaged app
            import sys
            if getattr(sys, "frozen", False):
                return (False, "integrity.py")
            return (True, None)
    blob = json.dumps(manifest, sort_keys=True).encode("utf-8")
    if not ed25519.verify(bytes.fromhex(PUBLIC_KEY_HEX), blob, sig):
        return (False, sig_bad_name)
    _TEXT_EXTS = (".html", ".js", ".css", ".md", ".txt", ".json")
    for rel, want in manifest.items():
        p = os.path.join(base_dir, rel)
        try:
            with open(p, "rb") as f:
                data = f.read()
        except OSError:
            return (False, rel)
        if rel.lower().endswith(_TEXT_EXTS):
            # Windows build checkouts rewrite text files with CRLF line
            # endings; the signed manifest is over the LF originals, so
            # normalize line endings before hashing text files. Real
            # content edits still change the hash and fail the check.
            data = data.replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != want:
            return (False, rel)
    return (True, None)


# ---------------------------------------------------------------------------
# Super Admin server issuer (ADDITIVE - the legacy path above is
# untouched and remains the default for every existing key)
#
# Itraji Super Admin (a separate application) mints keys in the same
# ITRAJI1 wire format, signed with the SERVER's own Ed25519 keypair.
# This build verifies those keys ONLY against a server public key the
# user explicitly pinned in Settings (fetched from the server's
# /api/v1/licenses/public-key at Connect time and confirmed by its
# fingerprint). No server key is trusted by default, the legacy
# PUBLIC_KEY_HEX path is never consulted for them, and legacy keys
# never touch the network.
#
# The AI core pack is sealed per issuer: legacy keys unwrap the pack
# key for corepack.enc; server keys unwrap the (different) pack key
# for corepack_server.enc, sealed with the server's pack key. Each
# license therefore only ever opens its own issuer's pack.
# ---------------------------------------------------------------------------

SERVER_PACK_FILE = "corepack_server.enc"
ENTITLEMENT_PREFIX = "ENT1"


def _server_pub(server_pub_hex):
    """Parse a pinned server public key (hex). Raises LicenseError
    for anything that is not a 32-byte Ed25519 public key."""
    try:
        pub = bytes.fromhex((server_pub_hex or "").strip())
    except Exception:  # noqa: BLE001
        raise LicenseError(
            "The pinned Super Admin server key is damaged.")
    if len(pub) != 32:
        raise LicenseError(
            "The pinned Super Admin server key is damaged.")
    return pub


def pubkey_fingerprint(server_pub_hex):
    """Human-comparable fingerprint of a server public key: the
    SHA-256 of the raw key bytes, grouped for display. The Connect
    flow shows this so the user confirms the key they pin is the
    key their server reports."""
    pub = _server_pub(server_pub_hex)
    digest = hashlib.sha256(pub).hexdigest().upper()
    return "-".join(digest[i:i + 4] for i in range(0, len(digest), 4))


def verify_license_server(key_str, server_pub_hex):
    """Verify a Super Admin server-issued license key end to end.

    Mirrors verify_license() step for step, but every signature is
    checked against the PINNED server public key instead of the
    embedded legacy key. Returns (payload, pack_key_bytes) with
    payload["issuer"] == "server". Raises LicenseError with a plain
    reason for every failure mode."""
    pub = _server_pub(server_pub_hex)
    parts = (key_str or "").strip().split(".")
    if len(parts) != 3 or parts[0] != KEY_PREFIX:
        raise LicenseError(
            "That doesn't look like an Itraji Cliper license key.")
    try:
        payload_bytes = _b64d(parts[1])
        sig = _b64d(parts[2])
    except Exception:  # noqa: BLE001
        raise LicenseError("That license key is damaged or incomplete.")
    if not ed25519.verify(pub, parts[1].encode("ascii"), sig):
        raise LicenseError(
            "This license key is not genuine - its signature "
            "doesn't check out.")
    try:
        payload = json.loads(payload_bytes.decode("utf-8"))
    except Exception:  # noqa: BLE001
        raise LicenseError("That license key is damaged or incomplete.")
    payload["issuer"] = "server"
    lic_machine = str(payload.get("machine") or "")
    if lic_machine != "ANY" and lic_machine != machine_code():
        raise LicenseError(
            "This key was issued for a different computer. Keys are "
            "tied to one machine - ask the seller for a key for this "
            "machine code.")
    exp = str(payload.get("exp") or "never")
    if _exp_is_expired(exp):
        raise LicenseError(
            "This license key expired on " + exp + ". Ask the seller "
            "for a renewal key.")
    try:
        core_sig = _b64d(str(payload["core_sig"]))
        wrapped = _b64d(str(payload["pk"]))
    except Exception:  # noqa: BLE001
        raise LicenseError("That license key is damaged or incomplete.")
    if not ed25519.verify(pub, COREPACK_CONTEXT, core_sig):
        raise LicenseError(
            "This license key is not genuine - its core signature "
            "doesn't check out.")
    wrap_machine = "ANY" if lic_machine == "ANY" else machine_code()
    wrap_key = hashlib.sha256(
        core_sig + wrap_machine.encode("ascii")).digest()
    try:
        pack_key = open_sealed(wrap_key, wrapped, aad=b"itraji-pack-key")
    except ValueError:
        raise LicenseError(
            "This license key could not unlock the app's core pack "
            "(it doesn't belong to this computer).")
    if len(pack_key) != 32:
        raise LicenseError("That license key is damaged or incomplete.")
    return payload, pack_key


def load_corepack_server(base_dir, pack_key):
    """Decrypt corepack_server.enc (the server issuer's sealed core
    pack) with a server license's pack key. Same construction as
    load_corepack(); only the file differs."""
    path = os.path.join(base_dir, SERVER_PACK_FILE)
    try:
        with open(path, "rb") as f:
            blob = f.read()
    except OSError:
        raise LicenseError(
            "The app's server core pack file (corepack_server.enc) "
            "is missing - reinstall the app, then activate again.")
    try:
        data = open_sealed(pack_key, blob, aad=b"itraji-corepack-v1")
        return json.loads(data.decode("utf-8"))
    except Exception:  # noqa: BLE001
        raise LicenseError(
            "The app's server core pack could not be unlocked with "
            "this key - the copy may be damaged or mismatched.")


def key_issuer():
    """Which issuer the currently-unlocked key belongs to:
    "server", "legacy", or None when locked."""
    payload = _state.get("payload") or {}
    if not _state.get("unlocked"):
        return None
    return "server" if payload.get("issuer") == "server" else "legacy"


def try_unlock_trusted(key_str, base_dir, load_pack, server_pub_hex=""):
    """try_unlock() plus the server issuer path.

    The legacy path runs FIRST and its behaviour is exactly
    try_unlock()'s. Only when the legacy path leaves the app locked
    AND a server public key is pinned does the server path run; its
    success marks the shared license state unlocked (so
    require_unlocked(), usage limits and the Admin Panel all see the
    server license like any other). With no pin - the default for
    every existing install - this function IS try_unlock()."""
    st = try_unlock(key_str, base_dir, load_pack)
    if st.get("unlocked") or not (server_pub_hex or "").strip():
        return st
    if not (key_str or "").strip():
        return st
    import hashlib as _h
    fp = _h.sha256(key_str.encode()).hexdigest()[:16]
    try:
        payload, pack_key = verify_license_server(key_str,
                                                  server_pub_hex)
        load_pack(load_corepack_server(base_dir, pack_key))
    except LicenseError as e:
        # A genuine server key whose PACK failed deserves the
        # specific reason; a key that is simply not genuine under
        # either issuer keeps the legacy verdict.
        if "not genuine" not in str(e):
            _state.update(unlocked=False, payload=None,
                          reason=str(e), key_fp=fp)
        return state()
    _state.update(unlocked=True, payload=payload, reason="", key_fp=fp)
    return state()


def verify_entitlement(token, server_pub_hex):
    """Verify a signed online entitlement (ENT1.<payload>.<sig>)
    issued by the Super Admin server's verify/activate endpoints.
    Returns the entitlement payload dict; raises LicenseError for
    any forgery or damage. The caller checks machine + grace_until;
    this function authenticates the token itself."""
    pub = _server_pub(server_pub_hex)
    parts = (token or "").strip().split(".")
    if len(parts) != 3 or parts[0] != ENTITLEMENT_PREFIX:
        raise LicenseError("That entitlement token is not genuine.")
    try:
        payload_bytes = _b64d(parts[1])
        sig = _b64d(parts[2])
    except Exception:  # noqa: BLE001
        raise LicenseError("That entitlement token is damaged.")
    if not ed25519.verify(pub, parts[1].encode("ascii"), sig):
        raise LicenseError("That entitlement token is not genuine.")
    try:
        payload = json.loads(payload_bytes.decode("utf-8"))
    except Exception:  # noqa: BLE001
        raise LicenseError("That entitlement token is damaged.")
    if payload.get("kind") != "itraji-entitlement":
        raise LicenseError("That entitlement token is not genuine.")
    return payload
