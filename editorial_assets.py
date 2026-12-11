"""Optional local assets with explicit rights and transcript-linked decisions."""
import hashlib
import json
import os
import re
from pathlib import Path


MUSIC_PURPOSES = {
    "reflective": ("i learned", "what i realized", "looking back", "i remember"),
    "curious": ("how it works", "let me show you", "what if", "the experiment"),
}
PRODUCT_CONTEXT = ("headset", "resolution", "mixed reality", "product", "megapixels")
PRICE_MENTION = re.compile(r"\$\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)")
SENSITIVE_CONTEXT = {"death", "died", "grief", "trauma", "abuse", "suicide"}
SOURCE_SUFFIXES = {
    "music": {".aac", ".flac", ".m4a", ".mp3", ".ogg", ".opus", ".wav"},
    "b_roll": {".avi", ".m4v", ".mkv", ".mov", ".mp4", ".webm"},
}


def file_hash(path):
    checksum = hashlib.sha256()
    with open(path, "rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def words(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def contains(text, phrase):
    return f" {phrase} " in f" {text} "


def load_manifest(path):
    """Return explicitly approved, applicable local asset declarations."""
    path = Path(path).resolve(strict=True)
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("version") != 1 or not isinstance(manifest.get("assets"), list):
        raise ValueError("Expected a version 1 CLIPPS asset manifest with an assets list")
    records = []
    known = set()
    for asset in manifest["assets"]:
        if not isinstance(asset, dict) or asset.get("approved") is not True:
            continue
        kind = asset.get("kind")
        if kind not in SOURCE_SUFFIXES:
            continue
        required = ("id", "path", "license", "provenance", "license_evidence", "credit")
        if not all(isinstance(asset.get(k), str) and asset[k].strip() for k in required):
            raise ValueError("Approved CLIPPS assets need an ID, local path, license, credit and rights evidence")
        if asset.get("publish_allowed") is not True:
            continue
        identifier = asset["id"]
        if identifier in known:
            raise ValueError(f"Duplicate CLIPPS asset ID: {identifier}")
        local = Path(asset["path"])
        if local.is_absolute() or local.drive:
            raise ValueError(f"Asset {identifier} must be relative to its manifest")
        local = (path.parent / local).resolve(strict=True)
        if not local.is_relative_to(path.parent) or not local.is_file() or local.suffix.lower() not in SOURCE_SUFFIXES[kind]:
            raise ValueError(f"Asset {identifier} is outside its manifest folder or has an unsupported file type")
        profiles = asset.get("profiles")
        tags = asset.get("tags")
        if not all(isinstance(values, list) and values and
                   all(isinstance(value, str) and words(value) for value in values)
                   for values in (profiles, tags)):
            raise ValueError(f"Asset {identifier} needs explicit content profiles and tags")
        records.append(dict(asset, path=str(local)))
        known.add(identifier)
    return records


def decision(asset, reason, cue=None, **timeline):
    keep = ("id", "kind", "path", "license", "provenance", "license_evidence", "credit")
    record = {k: asset[k] for k in keep}
    record.update(sha256=file_hash(asset["path"]), reason=reason, **timeline)
    if cue:
        record["evidence"] = {"source_start": cue["start"], "source_end": cue["end"],
                              "text": cue["text"]}
    return record


def comparison_cues(passage, duration):
    """Find a sustained spoken product-price comparison, with no inferred offers."""
    if duration < 16:
        return []
    distinct_prices = {}
    for cue in passage:
        for value in PRICE_MENTION.findall(cue["text"]):
            distinct_prices.setdefault(value.replace(",", ""), cue)
    text = words(" ".join(cue["text"] for cue in passage))
    if len(distinct_prices) != 2 or sum(contains(text, tag) for tag in PRODUCT_CONTEXT) < 2:
        return []
    cues = list(distinct_prices.values())
    return cues if cues[0]["start"] + 2 <= cues[1]["start"] else []


def select(event, transcript, profile, source_has_audio, *, manifest_path=None):
    """Plan an optional dialogue bed and a single evidence-anchored cutaway.

    Transcript timestamps are source time and event start/end delimit a continuous
    excerpt. For discontinuous edits the caller must map cutaway offsets first.
    """
    chosen = {"music": None, "b_roll": None, "sound_effects": [],
              "asset_status": "No local asset manifest configured"}
    path = manifest_path or os.environ.get("CLIPPS_ASSET_MANIFEST")
    if not path:
        return chosen
    records = sorted(load_manifest(path), key=lambda asset: asset["id"])
    start, end = event["start"], event["end"]
    passage = [cue for cue in transcript if cue["start"] < end and cue["end"] > start]
    text = words(" ".join(cue["text"] for cue in passage))
    eligible = [asset for asset in records if profile in asset["profiles"]]
    chosen["asset_status"] = "No suitable approved asset matched this passage"
    if source_has_audio and not SENSITIVE_CONTEXT.intersection(text.split()):
        for mood, hints in MUSIC_PURPOSES.items():
            cue = next((cue for cue in passage if any(contains(words(cue["text"]), hint) for hint in hints)), None)
            track = next((asset for asset in eligible if asset["kind"] == "music"
                          and mood in asset["tags"] and asset.get("instrumentation") != "vocals"), None)
            if cue and track and end - start >= 8:
                chosen["music"] = decision(track, f"Quiet {mood} bed supports the documented spoken cue.", cue,
                                           mood=mood)
                break
        if not chosen["music"]:
            cues = comparison_cues(passage, end - start)
            track = next((asset for asset in eligible if asset["kind"] == "music"
                          and "product_comparison" in asset["tags"]
                          and asset.get("instrumentation") == "instrumental"), None)
            if cues and track:
                chosen["music"] = decision(
                    track, "A low instrumental bed connects the two spoken price points without competing with dialogue.",
                    cues[0], mood="product_comparison",
                    comparison_evidence=[{"source_start": cue["start"], "source_end": cue["end"]} for cue in cues],
                )
    for cue in passage:
        # Leave both the hook and ending with the original footage.
        left, right = max(cue["start"], start + 2), min(cue["end"], end - 2)
        if right - left < 1.2:
            continue
        for asset in eligible:
            if asset["kind"] != "b_roll" or asset.get("illustrative_only") is not True:
                continue
            matching = [words(tag) for tag in asset["tags"] if len(words(tag).split()) >= 2
                        and contains(words(cue["text"]), words(tag))]
            if matching:
                chosen["b_roll"] = decision(
                    asset, f"Illustrates the explicitly named concept: {matching[0]}.", cue,
                    start=round(left - start, 3), end=round(min(right, left + 2.5) - start, 3),
                )
                break
        if chosen["b_roll"]:
            break
    if chosen["music"] or chosen["b_roll"]:
        chosen["asset_status"] = "Selected matching approved local assets"
    return chosen


def verify(record):
    if file_hash(record["path"]) != record["sha256"]:
        raise ValueError(f"Approved asset {record['id']} changed after edit planning")


def apply(source, output, enhancements, run, *, duration, width, height, b_roll=True, music=True):
    """Render optional tracks onto an assembled MP4. Return False if unused.

    Apply visual cutaways before subtitle burn-in. Audio may be applied after
    normalizing the spoken track. Existing source audio is retained throughout.
    """
    cut = enhancements.get("b_roll") if b_roll else None
    track = enhancements.get("music") if music else None
    if not cut and not track:
        return False
    duration = float(duration)
    if not 0 < duration <= 600 or width < 2 or height < 2:
        raise ValueError("Invalid CLIPPS enhancement render dimensions or timeline")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(source)]
    filters = []
    index = 1
    video_map, audio_map = "0:v:0", "0:a:0?"
    if cut:
        verify(cut)
        start, end = float(cut["start"]), float(cut["end"])
        if not 0 <= start < end <= duration:
            raise ValueError("Invalid cutaway interval")
        # No loop: an asset shorter than the planned interval naturally ends.
        cmd += ["-i", cut["path"]]
        filters.append(
            f"[{index}:v:0]trim=duration={end-start:.4f},setpts=PTS-STARTPTS+{start:.4f}/TB,"
            f"scale={int(width)}:{int(height)}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad={int(width)}:{int(height)}:(ow-iw)/2:(oh-ih)/2:color=0x101010,setsar=1[cut];"
            f"[0:v:0][cut]overlay=eof_action=pass:repeatlast=0:enable='between(t,{start:.4f},{end:.4f})'[visual]"
        )
        video_map = "[visual]"
        index += 1
    if track:
        verify(track)
        cmd += ["-stream_loop", "-1", "-i", track["path"]]
        fade = min(0.65, duration / 3)
        filters.append(
            "[0:a:0]aresample=48000,aformat=channel_layouts=stereo,asplit=2[dialogue][key];"
            f"[{index}:a:0]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={duration:.4f},"
            f"asetpts=PTS-STARTPTS,volume={-24 if track.get('gain_db') == -24 else -18}dB,"
            f"afade=t=in:d={fade:.4f},afade=t=out:st={duration-fade:.4f}:d={fade:.4f}[bed];"
            "[bed][key]sidechaincompress=threshold=0.025:ratio=8:attack=20:release=350[ducked];"
            "[dialogue][ducked]amix=inputs=2:duration=first:normalize=0,"
            "alimiter=limit=0.8:level=0:latency=1[mixed]"
        )
        audio_map = "[mixed]"
    cmd += ["-filter_complex_threads", "1", "-filter_complex", ";".join(filters),
            "-map", video_map, "-map", audio_map,
            "-c:v", "libx264" if cut else "copy"]
    if cut:
        cmd += ["-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p"]
    cmd += ["-c:a", "aac" if track else "copy"]
    if track:
        cmd += ["-b:a", "192k", "-ar", "48000"]
    run(cmd + ["-t", f"{duration:.4f}", "-movflags", "+faststart", str(output)])
    return True
