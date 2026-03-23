import os
import subprocess
import tempfile
from typing import List

from loguru import logger

from app.config import config


def ffmpeg_binary() -> str:
    fp = (config.app.get("ffmpeg_path") or "").strip()
    if fp and os.path.isfile(fp):
        return fp
    return "ffmpeg"


def concat_videos_demuxer(segment_paths: List[str], output_path: str) -> bool:
    """Concatenate with stream copy (fast) when all segments share compatible codecs."""
    if not segment_paths:
        return False
    list_path = ""
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        ) as tmp:
            list_path = tmp.name
            for p in segment_paths:
                ap = os.path.abspath(p).replace("\\", "/")
                ap = ap.replace("'", "'\\''")
                tmp.write(f"file '{ap}'\n")

        cmd = [
            ffmpeg_binary(),
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            list_path,
            "-c",
            "copy",
            output_path,
        ]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            logger.warning(
                f"ffmpeg concat (-c copy) failed: {r.stderr[:600] if r.stderr else r.stdout[:600]}"
            )
            return False
        return True
    finally:
        if list_path:
            try:
                os.remove(list_path)
            except OSError:
                pass


def concat_videos_reencode(
    segment_paths: List[str], output_path: str, threads: int = 2
) -> bool:
    """Single filter_complex concat with one re-encode (avoids O(n²) MoviePy merges)."""
    if not segment_paths:
        return False
    preset = (config.video.get("ffmpeg_preset") or "veryfast").strip()
    try:
        crf = int(config.video.get("ffmpeg_crf", 23))
    except (TypeError, ValueError):
        crf = 23

    inputs = []
    for p in segment_paths:
        inputs.extend(["-i", p])
    n = len(segment_paths)
    ins = "".join(f"[{i}:v:0][{i}:a:0]" for i in range(n))
    flt = f"{ins}concat=n={n}:v=1:a=1[outv][outa]"
    cmd = (
        [ffmpeg_binary(), "-y", "-hide_banner", "-loglevel", "error"]
        + inputs
        + [
            "-filter_complex",
            flt,
            "-map",
            "[outv]",
            "-map",
            "[outa]",
            "-c:v",
            "libx264",
            "-preset",
            preset,
            "-crf",
            str(crf),
            "-c:a",
            "aac",
            "-threads",
            str(max(1, int(threads or 2))),
            output_path,
        ]
    )
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        logger.error(
            f"ffmpeg concat (reencode) failed: {r.stderr[:800] if r.stderr else r.stdout[:800]}"
        )
        return False
    return True


def merge_video_segments(
    segment_paths: List[str], output_path: str, threads: int = 2
) -> bool:
    if not segment_paths:
        return False
    if len(segment_paths) == 1:
        return False  # caller copies single file
    if concat_videos_demuxer(segment_paths, output_path):
        return True
    return concat_videos_reencode(segment_paths, output_path, threads=threads)
