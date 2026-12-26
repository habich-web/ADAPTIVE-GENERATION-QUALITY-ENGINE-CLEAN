"""Bounded offline replay identity; no execution or promotion.

Version 1 preserves the original digital-input schema and digest. Version 2
adds a caller-supplied SHA-256 of sanitized settings and a bounded environment
record (None for simulation failures). Renderer/browser failures are advisory,
environment-dependent evidence, not proof of deterministic reproduction.
Use describe_replay() for the classification; never store raw device IDs,
credentials, raw settings or arbitrary error text in this shared manifest.
"""
import re
from release_identity import REPOS, digest

ACTIONS = frozenset(("left", "right", "forward", "back", "jump", "fire", "dash", "use"))
MAX_EVENTS = 10000
MAX_FRAME = 216000


SIMULATION_FAILURES = frozenset(("collision", "unreachable", "simulation", "timeout"))
BACKENDS = {"fps": frozenset(("opengl",)),
            "platform": frozenset(("chromium", "firefox", "safari", "edge"))}


def _sha256(value):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def _valid_environment(factory, failure, env):
    # No raw device IDs, driver strings, URLs or arbitrary settings are accepted.
    expected = {"fps": "renderer", "platform": "browser"}
    if failure != expected[factory] or type(env) is not dict:
        return False
    if set(env) != {"backend", "version", "viewport", "device_sha256"}:
        return False
    if type(env["backend"]) is not str or env["backend"] not in BACKENDS[factory]:
        return False
    version = env["version"]
    if type(version) is not str or not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6}){0,3}", version):
        return False
    viewport = env["viewport"]
    if type(viewport) is not list or len(viewport) != 2 or any(
            type(n) is not int or not 1 <= n <= 16384 for n in viewport):
        return False
    device = env["device_sha256"]
    return device is None or _sha256(device)

def replay_identity(manifest):
    """Return a deterministic digest or None for an unsupported manifest."""
    if type(manifest) is not dict or type(manifest.get("version")) is not int:
        return None
    version = manifest["version"]
    fields = {"version", "factory", "head", "seed", "events", "failure"}
    if version == 2:
        fields |= {"settings_sha256", "environment"}
    if version not in (1, 2) or set(manifest) != fields:
        return None
    factory, head, seed = (manifest[k] for k in ("factory", "head", "seed"))
    if type(factory) is not str or factory not in REPOS or type(head) is not str or not re.fullmatch("[0-9a-f]{40}", head):
        return None
    if type(seed) is not int or not 0 <= seed <= 4294967295:
        return None
    failure = manifest["failure"]
    if type(failure) is not str:
        return None
    if version == 2:
        if not _sha256(manifest["settings_sha256"]):
            return None
        if failure in ("renderer", "browser"):
            if not _valid_environment(factory, failure, manifest["environment"]):
                return None
        elif failure not in SIMULATION_FAILURES or manifest["environment"] is not None:
            return None
    elif failure not in SIMULATION_FAILURES:
        return None
    events = manifest["events"]
    if type(events) is not list or len(events) > MAX_EVENTS:
        return None
    previous = -1
    held = set()
    for event in events:
        if type(event) is not dict or set(event) != {"frame", "action", "pressed"}:
            return None
        frame, action, pressed = (event[k] for k in ("frame", "action", "pressed"))
        if type(frame) is not int or not 0 <= frame <= MAX_FRAME or frame < previous:
            return None
        if type(action) is not str or action not in ACTIONS or type(pressed) is not bool:
            return None
        if pressed:
            if action in held:
                return None
            held.add(action)
        else:
            if action not in held:
                return None
            held.remove(action)
        previous = frame
    return digest(manifest)


def describe_replay(manifest):
    """Classify a validated identity, never claim replay success or promotion."""
    identity = replay_identity(manifest)
    if identity is None:
        return None
    dependent = manifest["failure"] in ("renderer", "browser")
    return dict(identity=identity, settings_bound=manifest["version"] == 2,
                scope="environment-dependent" if dependent else "simulation-input-only",
                replay_verified=False, status="NOT_VERIFIED", promotion_authorized=False)
