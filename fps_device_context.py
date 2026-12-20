"""Parse the explicit OpenGL/device context emitted by Retro FPS Factory.

This adapter validates reported values but does not authenticate their producer.
A digest supplied by the same caller is useful for identity, not proof of origin.
"""
import math
import re

_DEVICE = re.compile(
    r"^FPS_BENCHMARK_DEVICE:\s*vendor=(.*?)\s*\|\s*renderer=(.*?)\s*\|\s*gl_version=(.*?)\s*$"
)
_CONTEXT = re.compile(r"^FPS_BENCHMARK_CONTEXT:\s*(.*?)\s*$")
_NUMBER = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
_SHA256 = re.compile(r"^[0-9a-fA-F]{64}$")
_REVISION = re.compile(r"^[0-9a-fA-F]{40}$")


def _known(value):
    value = value.strip()
    if not value or value.casefold() in {"unknown", "none", "null", "n/a"}:
        raise ValueError("device context contains an unknown value")
    return value


def _float(value, field):
    if not _NUMBER.fullmatch(value):
        raise ValueError(f"invalid {field}")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"invalid {field}")
    return result


def _int(value, field):
    if not re.fullmatch(r"-?\d+", value):
        raise ValueError(f"invalid {field}")
    return int(value)


def _one(pattern, lines, label):
    matches = [pattern.fullmatch(line.strip()) for line in lines if line.strip().startswith(label)]
    if len(matches) != 1 or matches[0] is None:
        raise ValueError(f"expected exactly one {label} record")
    return matches[0]


def parse_fps_device_context(text):
    """Return a comparison context from the two explicit benchmark records."""
    if not isinstance(text, str) or len(text) > 16_384:
        raise ValueError("invalid device context text")
    lines = text.splitlines()
    device = _one(_DEVICE, lines, "FPS_BENCHMARK_DEVICE:")
    context_match = _one(_CONTEXT, lines, "FPS_BENCHMARK_CONTEXT:")
    context = context_match.group(1)
    vendor, renderer, gl_version = (_known(x) for x in device.groups())
    fields = {}
    for key in ("mode", "seed", "level_seed", "room", "yaw_rad", "pitch_rad",
                "fov_rad", "drawable", "size_known", "swap_interval", "swap_known"):
        matches = re.findall(rf"(?:^|\s){re.escape(key)}=([^\s]*)", context)
        if len(matches) != 1 or not matches[0]:
            raise ValueError(f"missing or duplicate {key}")
        fields[key] = matches[0]
    position_tokens = re.findall(r"(?:^|\s)(position=\S*)", context)
    if len(position_tokens) != 1:
        raise ValueError("missing or duplicate camera position")
    pos = re.fullmatch(r"position=\(([^,]+),([^\)]+)\)", position_tokens[0])
    if not pos:
        raise ValueError("invalid camera position")
    mode = _known(fields["mode"])
    seed = _int(fields["seed"], "seed")
    level_seed = _int(fields["level_seed"], "level seed")
    room = _int(fields["room"], "room")
    if not (0 <= seed <= 0xFFFFFFFF and 0 <= level_seed <= 0xFFFFFFFF and 0 <= room <= 1_000_000):
        raise ValueError("seed or room is outside supported range")
    width_height = re.fullmatch(r"(\d+)x(\d+)", fields["drawable"])
    if not width_height:
        raise ValueError("invalid drawable resolution")
    width, height = map(int, width_height.groups())
    if not (1 <= width <= 32768 and 1 <= height <= 32768):
        raise ValueError("drawable resolution is outside supported range")
    if fields["size_known"] != "1" or fields["swap_known"] != "1":
        raise ValueError("drawable size or swap interval is not verified")
    swap = _int(fields["swap_interval"], "swap interval")
    if swap not in {-1, 0, 1, 2, 3, 4}:
        raise ValueError("unsupported swap interval")
    x, y = (_float(pos.group(i), "camera position") for i in (1, 2))
    yaw = _float(fields["yaw_rad"], "yaw")
    pitch = _float(fields["pitch_rad"], "pitch")
    fov = _float(fields["fov_rad"], "field of view")
    if not (0 < fov < math.pi):
        raise ValueError("field of view is outside supported range")
    hardware = f"{vendor} | {renderer} | OpenGL {gl_version}"
    renderer_lower = renderer.casefold()
    software_renderer_markers = ("gdi generic", "llvmpipe", "softpipe", "swiftshader")
    renderer_classification = (
        "software_candidate"
        if any(marker in renderer_lower for marker in software_renderer_markers)
        else "unclassified"
    )
    scene = (f"mode={mode};room={room};position={x:.9g},{y:.9g};"
             f"yaw_rad={yaw:.9g};pitch_rad={pitch:.9g}")
    settings = f"fov_rad={fov:.9g}"
    # Keep both seeds explicit; do not silently assume they are identical.
    seed_identity = f"run_seed={seed};level_seed={level_seed}"
    comparison_context = {
        "hardware": hardware,
        "scene": scene,
        "resolution": f"{width}x{height}",
        "vsync": f"swap_interval={swap}",
        "settings": settings,
        "seed": seed_identity,
    }
    return {
        "context": comparison_context,
        "device": {"vendor": vendor, "renderer": renderer, "gl_version": gl_version},
        "renderer_classification": renderer_classification,
        "hardware_acceleration_verified": False,
        "display": {"width": width, "height": height, "swap_interval": swap},
        "producer_authenticated": False,
        "status": "NOT_VERIFIED",
        "promotion_authorized": False,
    }


def bind_fps_evidence(parsed, *, revision, run_id, csv_sha256, evidence_sha256):
    """Bind parsed context to caller-supplied evidence identity without authenticating it."""
    if not isinstance(parsed, dict) or parsed.get("status") != "NOT_VERIFIED":
        raise ValueError("parsed device context required")
    if not isinstance(revision, str) or not _REVISION.fullmatch(revision):
        raise ValueError("invalid source revision")
    if not isinstance(run_id, int) or isinstance(run_id, bool) or run_id <= 0:
        raise ValueError("invalid workflow run ID")
    if not isinstance(csv_sha256, str) or not _SHA256.fullmatch(csv_sha256):
        raise ValueError("invalid CSV SHA-256")
    if not isinstance(evidence_sha256, str) or not _SHA256.fullmatch(evidence_sha256):
        raise ValueError("invalid evidence SHA-256")
    result = dict(parsed)
    result["provenance"] = {
        "revision": revision.lower(),
        "run_id": run_id,
        "csv_sha256": csv_sha256.lower(),
        "evidence_sha256": evidence_sha256.lower(),
        "producer_authenticated": False,
    }
    result["status"] = "NOT_VERIFIED"
    result["promotion_authorized"] = False
    return result
