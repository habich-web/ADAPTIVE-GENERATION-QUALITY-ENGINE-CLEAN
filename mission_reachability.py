"""Offline mission graph check; not a physical gameplay certification."""
from collections import deque

def reachable_exit(rooms, edges, start, exit_room):
    """Rooms map names to granted key sets; edges are (source, target, required keys)."""
    if not 1 <= len(rooms) <= 128 or len(edges) > 1024:
        raise ValueError("Mission exceeds graph budget")
    if start not in rooms or exit_room not in rooms:
        raise ValueError("Unknown start or exit")
    def keyset(values):
        if not isinstance(values, (list, tuple, set, frozenset)) or len(values) > 32:
            raise ValueError("Invalid key collection")
        if any(not isinstance(key, str) or not key or len(key) > 64 for key in values):
            raise ValueError("Invalid key identifier")
        return frozenset(values)
    grants = {room: keyset(values) for room, values in rooms.items()}
    adjacency = {room: [] for room in rooms}
    for source, target, required in edges:
        if source not in rooms or target not in rooms:
            raise ValueError("Unknown edge endpoint")
        adjacency[source].append((target, keyset(required)))
    initial = (start, grants[start])
    queue = deque([initial])
    seen = {initial}
    while queue:
        room, keys = queue.popleft()
        if room == exit_room:
            return {"status": "REACHABLE", "promotion_authorized": False}
        for target, required in adjacency[room]:
            if required <= keys:
                state = (target, keys | grants[target])
                if state not in seen:
                    if len(seen) >= 10000:
                        return {"status": "NOT_VERIFIED", "promotion_authorized": False}
                    seen.add(state)
                    queue.append(state)
    return {"status": "UNREACHABLE", "promotion_authorized": False}
