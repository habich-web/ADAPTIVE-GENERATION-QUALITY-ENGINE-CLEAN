"""Bounded offline replay identity; no execution or promotion."""
import re
from release_identity import REPOS, digest

ACTIONS = frozenset(("left", "right", "forward", "back", "jump", "fire", "dash", "use"))
MAX_EVENTS = 10000
MAX_FRAME = 216000

def replay_identity(manifest):
    """Return a deterministic digest or None for an unsupported manifest."""
    if type(manifest) is not dict or set(manifest) != {"version", "factory", "head", "seed", "events", "failure"}:
        return None
    if type(manifest["version"]) is not int or manifest["version"] != 1:
        return None
    factory, head, seed = (manifest[k] for k in ("factory", "head", "seed"))
    if type(factory) is not str or factory not in REPOS or type(head) is not str or not re.fullmatch("[0-9a-f]{40}", head):
        return None
    if type(seed) is not int or not 0 <= seed <= 4294967295:
        return None
    if type(manifest["failure"]) is not str or manifest["failure"] not in ("collision", "unreachable", "simulation", "timeout"):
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
