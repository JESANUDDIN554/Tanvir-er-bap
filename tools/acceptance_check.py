"""Local acceptance runner for real-video analysis and FFmpeg quality checks.

Run from the repository root:
  python tools/acceptance_check.py "C:/Videos/sample.mp4"
Optional baseline comparison:
  python tools/acceptance_check.py sample.mp4 --baseline-json baseline.json

The baseline JSON may be a list of moment objects or {"moments": [...]}.
A baseline must come from a trusted earlier build; this runner never
pretends a same-version rerun is a before/after comparison.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def _iou(a, b):
    inter = max(0.0, min(a["end"], b["end"]) - max(a["start"], b["start"]))
    union = max(a["end"], b["end"]) - min(a["start"], b["start"])
    return inter / union if union > 0 else 0.0


def _load_baseline(path):
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    moments = data.get("moments", data) if isinstance(data, dict) else data
    if not isinstance(moments, list):
        raise ValueError("Baseline JSON must be a moment list or contain a moments list")
    valid = []
    for item in moments:
        if (isinstance(item, dict) and isinstance(item.get("start"), (int, float))
                and isinstance(item.get("end"), (int, float))
                and item["end"] > item["start"]):
            valid.append(item)
    return valid


def _compare_moments(before, after):
    pairs = []
    used = set()
    for old in before:
        candidates = [(idx, _iou(old, new)) for idx, new in enumerate(after)
                      if idx not in used]
        if candidates:
            idx, score = max(candidates, key=lambda pair: pair[1])
            if score >= 0.5:
                used.add(idx)
                pairs.append(score)
    return {
        "baseline_count": len(before),
        "current_count": len(after),
        "matched_at_iou_0_5": len(pairs),
        "baseline_match_rate": round(len(pairs) / len(before), 3) if before else None,
        "mean_matched_iou": round(sum(pairs) / len(pairs), 3) if pairs else None,
        "note": "Temporal overlap only; it does not establish that a moment is more engaging."
    }


def _quality_preset_checks(pipeline, workdir):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"status": "blocked", "reason": "ffmpeg executable not found"}
    source = os.path.join(workdir, "acceptance_source.mp4")
    created = subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
         "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24",
         "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
         "-t", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-c:a", "aac", source],
        capture_output=True, text=True, timeout=90)
    if created.returncode:
        return {"status": "failed", "reason": created.stderr[-1200:]}
    results = {}
    for tier in ("maximum", "balanced", "fast"):
        output = os.path.join(workdir, tier + ".mp4")
        cmd = ([ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-i", source, "-an"] + pipeline._encode_args(tier)
               + [output])
        run = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        ok = run.returncode == 0 and os.path.isfile(output)
        decode_ok = bool(ok and pipeline.verify_decode(output, timeout=90))
        results[tier] = {
            "encode_ok": ok,
            "full_decode_ok": decode_ok,
            "bytes": os.path.getsize(output) if ok else 0,
            "error": (run.stderr or "")[-600:] if not ok else ""
        }
    passed = all(item["encode_ok"] and item["full_decode_ok"]
                 for item in results.values())
    return {"status": "passed" if passed else "failed", "tiers": results,
            "note": "Synthetic test pattern validates preset execution and decode, not perceptual quality on real footage."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", help="Path to a local video file")
    parser.add_argument("--baseline-json", help="Moments JSON exported by the earlier build")
    parser.add_argument("--model", default="base", help="faster-whisper model (default: base)")
    parser.add_argument("--language", default="auto", help="Language code or auto")
    parser.add_argument("--min-clip", type=float, default=15.0)
    parser.add_argument("--max-clip", type=float, default=45.0)
    parser.add_argument("--max-clips", type=int, default=8)
    parser.add_argument("--category", default="general")
    parser.add_argument("--output", default="acceptance-report.json")
    args = parser.parse_args()

    video = os.path.abspath(args.video)
    if not os.path.isfile(video):
        parser.error("video file does not exist: " + video)

    import pipeline
    report = {
        "video": video,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "checks": {},
        "limitations": []
    }
    try:
        report["video_info"] = {
            "width_height_fps": pipeline.probe_video(video),
            "duration_seconds": pipeline.probe_duration(video)
        }
        decoded = pipeline.verify_decode(video)
        report["checks"]["input_full_decode"] = "passed" if decoded else "failed"
        if not decoded:
            raise RuntimeError("Input video did not pass FFmpeg full decode (-xerror).")

        words = pipeline.transcribe(video, model_name=args.model,
                                    language=args.language)
        report["transcription"] = {
            "word_count": len(words),
            "first_word_time": words[0].get("start") if words else None,
            "last_word_time": words[-1].get("end") if words else None
        }
        moments = pipeline.detect_moments_offline(
            words, args.min_clip, args.max_clip, max_clips=args.max_clips,
            category=args.category, video_path=video)
        report["moments"] = moments
        report["checks"]["transcription_and_moment_detection"] = (
            "passed" if words and moments else "incomplete")
        if not words:
            report["limitations"].append("No transcript words were produced.")
        if not moments:
            report["limitations"].append("No moments were selected for these clip-length settings.")
        if args.baseline_json:
            baseline = _load_baseline(args.baseline_json)
            report["before_after"] = _compare_moments(baseline, moments)
        else:
            report["before_after"] = {
                "status": "blocked",
                "reason": "No trusted earlier-build moments JSON was supplied."
            }
            report["limitations"].append(
                "A genuine before/after comparison requires moments exported from the earlier build using the same source video and settings.")
    except Exception as exc:
        report["checks"]["real_video_analysis"] = "failed"
        report["error"] = str(exc)
    with tempfile.TemporaryDirectory(prefix="itraji_acceptance_") as temp:
        report["quality_presets"] = _quality_preset_checks(pipeline, temp)
    output = os.path.abspath(args.output)
    with open(output, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)
    print(json.dumps({
        "report": output,
        "checks": report["checks"],
        "before_after": report.get("before_after"),
        "quality_presets": report["quality_presets"]["status"],
        "error": report.get("error")
    }, indent=2))
    return 0 if report["checks"].get("input_full_decode") == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
