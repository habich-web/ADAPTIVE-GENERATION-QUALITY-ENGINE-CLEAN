"""Objective PCM measurements; not a listening review or release approval."""
import math

def measure_pcm(samples, sample_rate):
    if type(sample_rate) is not int or not 8000 <= sample_rate <= 192000:
        raise ValueError("Invalid sample rate")
    if not isinstance(samples, (list, tuple)) or not 1 <= len(samples) <= 1000000:
        raise ValueError("Invalid sample count")
    if any(type(x) not in (int, float) or not -1 <= x <= 1 for x in samples):
        raise ValueError("Invalid normalized PCM")
    return {"sample_rate": sample_rate, "duration_seconds": len(samples)/sample_rate,
            "peak": max(abs(x) for x in samples),
            "rms": math.sqrt(math.fsum(x*x for x in samples)/len(samples)),
            "full_scale_samples": sum(abs(x)==1 for x in samples),
            "silent": not any(samples),
            "loop_boundary_delta": abs(samples[-1]-samples[0]),
            "promotion_authorized": False}


def cue_coverage(required, available, visual_alternatives):
    """Report missing cues and visual alternatives independently."""
    def validated(values):
        if not isinstance(values, (list, tuple)) or len(values) > 1024:
            raise ValueError("Invalid cue collection")
        if any(not isinstance(x, str) or not x.strip() or len(x) > 128 for x in values):
            raise ValueError("Invalid cue identifier")
        if len(set(values)) != len(values):
            raise ValueError("Duplicate cue identifier")
        return set(values)
    required, available, visual_alternatives = map(validated, (required, available, visual_alternatives))
    return {"missing_audio": sorted(required - available),
            "missing_visual": sorted(required - visual_alternatives),
            "promotion_authorized": False}


def measure_loop_transition(tail, head, sample_rate):
    """Describe the splice between two PCM segments without judging audibility."""
    for segment in (tail, head):
        if not isinstance(segment, (list, tuple)) or len(segment) < 2:
            raise ValueError("Loop transition needs two samples on each side")
        measure_pcm(segment, sample_rate)
    seam_step = head[0] - tail[-1]
    incoming_step = tail[-1] - tail[-2]
    outgoing_step = head[1] - head[0]
    return {"sample_rate": sample_rate,
            "seam_amplitude_delta": abs(seam_step),
            "incoming_step": incoming_step,
            "outgoing_step": outgoing_step,
            "seam_step_deviation": max(abs(seam_step - incoming_step),
                                       abs(outgoing_step - seam_step)),
            "listening_quality": "NOT_VERIFIED",
            "promotion_authorized": False}


def validate_instrument_manifest(manifest):
    """Canonical v1 recipe metadata shared by both factories, not audio evidence.

    Envelope durations are seconds, oscillator frequency is Hz, and gain and
    sustain are normalized. Only original procedural recipes are supported.
    """
    if type(manifest) is not dict or set(manifest) != {"schema_version", "seed", "instruments"}:
        raise ValueError("Invalid instrument manifest fields")
    if type(manifest["schema_version"]) is not int or manifest["schema_version"] != 1:
        raise ValueError("Unsupported instrument manifest version")
    seed = manifest["seed"]
    if type(seed) is not int or not 0 <= seed <= 2**32 - 1:
        raise ValueError("Invalid instrument seed")
    recipes = manifest["instruments"]
    if not isinstance(recipes, (list, tuple)) or not 1 <= len(recipes) <= 128:
        raise ValueError("Invalid instrument count")

    def bounded(value, low, high):
        # Range first to avoid converting huge integers to floats.
        if type(value) not in (int, float) or not low <= value <= high:
            raise ValueError("Invalid instrument parameter")
        return float(value) if value != 0 else 0.0

    result = []
    seen = set()
    for recipe in recipes:
        if type(recipe) is not dict or set(recipe) != {
            "id", "provenance", "oscillator", "frequency_hz", "gain", "envelope"
        }:
            raise ValueError("Invalid instrument recipe fields")
        instrument_id = recipe["id"]
        if (type(instrument_id) is not str or not 1 <= len(instrument_id) <= 64
                or not instrument_id.isascii()
                or not all(c.isalnum() or c in "_-" for c in instrument_id)):
            raise ValueError("Invalid instrument identifier")
        if instrument_id in seen:
            raise ValueError("Duplicate instrument identifier")
        seen.add(instrument_id)
        if recipe["provenance"] != "original-procedural":
            raise ValueError("Unsupported instrument provenance")
        oscillator = recipe["oscillator"]
        if oscillator not in ("sine", "triangle", "square", "saw", "noise"):
            raise ValueError("Unsupported oscillator")
        envelope = recipe["envelope"]
        if type(envelope) is not dict or set(envelope) != {
            "attack_s", "decay_s", "sustain", "release_s"
        }:
            raise ValueError("Invalid envelope fields")
        result.append({
            "id": instrument_id,
            "provenance": "original-procedural",
            "oscillator": oscillator,
            "frequency_hz": bounded(recipe["frequency_hz"], 20, 20000),
            "gain": bounded(recipe["gain"], 0, 1),
            "envelope": {key: bounded(envelope[key], 0, 1 if key == "sustain" else 10)
                         for key in ("attack_s", "decay_s", "sustain", "release_s")},
        })
    return {"schema_version": 1, "seed": seed,
            "instruments": sorted(result, key=lambda recipe: recipe["id"]),
            "listening_quality": "NOT_VERIFIED", "promotion_authorized": False}


def measure_melodic_diversity(melodies):
    """Compare ordered MIDI pitch intervals, ignoring absolute transposition.

    This measures exact interval-pattern duplication, not rhythm or listening quality.
    """
    if not isinstance(melodies, (list, tuple)) or not 1 <= len(melodies) <= 128:
        raise ValueError("Invalid melody collection")
    patterns = set()
    for melody in melodies:
        if not isinstance(melody, (list, tuple)) or not 2 <= len(melody) <= 1024:
            raise ValueError("Invalid melody length")
        if any(type(note) is not int or not 0 <= note <= 127 for note in melody):
            raise ValueError("Invalid MIDI pitch")
        patterns.add(tuple(b - a for a, b in zip(melody, melody[1:])))
    return {"melody_count": len(melodies),
            "unique_interval_patterns": len(patterns),
            "duplicate_count": len(melodies) - len(patterns),
            "unique_fraction": len(patterns) / len(melodies),
            "listening_quality": "NOT_VERIFIED",
            "promotion_authorized": False}


def measure_rhythmic_diversity(patterns):
    """Compare exact relative note durations in integer ticks, ignoring tempo."""
    from math import gcd
    if not isinstance(patterns, (list, tuple)) or not 1 <= len(patterns) <= 128:
        raise ValueError("Invalid rhythm collection")
    signatures = set()
    uniform = 0
    for pattern in patterns:
        if not isinstance(pattern, (list, tuple)) or not 2 <= len(pattern) <= 1024:
            raise ValueError("Invalid rhythm length")
        if any(type(tick) is not int or not 1 <= tick <= 65536 for tick in pattern):
            raise ValueError("Invalid duration ticks")
        uniform += len(set(pattern)) == 1
        divisor = gcd(*pattern)
        signatures.add(tuple(tick // divisor for tick in pattern))
    return {"pattern_count": len(patterns),
            "unique_rhythm_patterns": len(signatures),
            "uniform_pattern_count": uniform,
            "varied_pattern_count": len(patterns) - uniform,
            "duplicate_count": len(patterns) - len(signatures),
            "unique_fraction": len(signatures) / len(patterns),
            "listening_quality": "NOT_VERIFIED",
            "promotion_authorized": False}


def measure_melodic_fragment_diversity(melodies, fragment_notes=4):
    """Count overlapping transposition-invariant melodic windows, not listening quality."""
    if type(fragment_notes) is not int or not 3 <= fragment_notes <= 16:
        raise ValueError("Invalid fragment length")
    measure_melodic_diversity(melodies)
    signatures = set()
    count = 0
    for melody in melodies:
        intervals = tuple(b - a for a, b in zip(melody, melody[1:]))
        width = fragment_notes - 1
        for start in range(len(intervals) - width + 1):
            signatures.add(intervals[start:start + width])
            count += 1
    return {"fragment_notes": fragment_notes, "fragment_count": count,
            "unique_fragment_count": len(signatures),
            "duplicate_count": count - len(signatures),
            "unique_fraction": len(signatures) / count if count else None,
            "listening_quality": "NOT_VERIFIED", "promotion_authorized": False}


def measure_instrument_diversity(manifest):
    """Count distinct synthesis recipes, ignoring identifiers; not timbre evidence."""
    recipes = validate_instrument_manifest(manifest)["instruments"]
    signatures = {(r["oscillator"], r["frequency_hz"], r["gain"],
                   tuple(r["envelope"][k] for k in ("attack_s", "decay_s", "sustain", "release_s")))
                  for r in recipes}
    return {"instrument_count": len(recipes),
            "unique_recipe_count": len(signatures),
            "duplicate_count": len(recipes) - len(signatures),
            "oscillator_count": len({r["oscillator"] for r in recipes}),
            "unique_fraction": len(signatures) / len(recipes) if recipes else None,
            "listening_quality": "NOT_VERIFIED", "promotion_authorized": False}


def measure_music_fixture(fixture):
    """Shared offline factory entry point; no playback or release approval."""
    if type(fixture) is not dict or set(fixture) != {
        "melodies", "rhythms", "instrument_manifest"
    }:
        raise ValueError("Invalid music fixture fields")
    return {"melodic": measure_melodic_diversity(fixture["melodies"]),
            "rhythmic": measure_rhythmic_diversity(fixture["rhythms"]),
            "fragments": measure_melodic_fragment_diversity(fixture["melodies"]),
            "instruments": measure_instrument_diversity(fixture["instrument_manifest"]),
            "listening_quality": "NOT_VERIFIED", "promotion_authorized": False}


def measure_music_evidence(evidence):
    """Bind advisory music measurements to a factory, seed and source revision."""
    if type(evidence) is not dict or set(evidence) != {
        "factory", "revision", "seed", "fixture"
    }:
        raise ValueError("Invalid music evidence fields")
    if evidence["factory"] not in ("fps", "platform"):
        raise ValueError("Unknown factory")
    revision = evidence["revision"]
    if type(revision) is not str or len(revision) != 40 or any(
        c not in "0123456789abcdef" for c in revision
    ):
        raise ValueError("Invalid source revision")
    seed = evidence["seed"]
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("Invalid seed")
    report = measure_music_fixture(evidence["fixture"])
    if evidence["fixture"]["instrument_manifest"]["seed"] != seed:
        raise ValueError("Instrument seed differs from evidence seed")
    return {"factory": evidence["factory"], "revision": revision, "seed": seed,
            "report": report, "runtime_quality": "NOT_VERIFIED",
            "promotion_authorized": False}


def measure_music_pair_alignment(melodies, rhythms):
    """Advisory alignment of ordered note and duration sequences; not playback evidence."""
    measure_melodic_diversity(melodies)
    measure_rhythmic_diversity(rhythms)
    aligned = sum(len(m) == len(r) for m, r in zip(melodies, rhythms))
    return {"melody_count": len(melodies), "rhythm_count": len(rhythms),
            "aligned_pair_count": aligned,
            "all_aligned": len(melodies) == len(rhythms) == aligned,
            "promotion_authorized": False, "listening_quality": "NOT_VERIFIED"}
