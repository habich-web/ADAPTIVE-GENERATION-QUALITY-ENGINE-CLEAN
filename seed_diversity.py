"""Offline exact-signature diversity report; never authorizes promotion."""
import re
from collections import Counter

def diversity_report(samples):
    if type(samples) is not list or not 2 <= len(samples) <= 10000:
        return None
    seeds = set()
    signatures = Counter()
    for sample in samples:
        if type(sample) is not dict or set(sample) != {"seed", "signature"}:
            return None
        seed, signature = sample["seed"], sample["signature"]
        if type(seed) is not int or not 0 <= seed <= 4294967295 or seed in seeds:
            return None
        if type(signature) is not str or not re.fullmatch("[0-9a-f]{64}", signature):
            return None
        seeds.add(seed)
        signatures[signature] += 1
    return {"sample_count": len(samples), "unique_count": len(signatures),
            "duplicate_count": len(samples) - len(signatures),
            "largest_group": max(signatures.values()),
            "dominant_signature_fraction": max(signatures.values()) / len(samples),
            "unique_fraction": len(signatures) / len(samples),
            "duplicate_group_count": sum(count > 1 for count in signatures.values()),
            "singleton_count": sum(count == 1 for count in signatures.values()),
            "promotion_authorized": False}
