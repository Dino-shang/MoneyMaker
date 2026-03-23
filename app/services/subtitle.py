import gc
import json
import os
import os.path
import re
from timeit import default_timer as timer
from typing import Optional

try:
    from faster_whisper import WhisperModel
except ImportError:
    WhisperModel = None
try:
    import whisperx as _whisperx_module
except ImportError:
    _whisperx_module = None
from loguru import logger

from app.config import config
from app.utils import utils

model_size = config.whisper.get("model_size", "large-v3")
device = config.whisper.get("device", "cpu")
compute_type = config.whisper.get("compute_type", "int8")
model = None


def whisperx_available() -> bool:
    return _whisperx_module is not None


def _whisperx_lang_hint(hint: Optional[str]) -> Optional[str]:
    if not hint or not str(hint).strip():
        return None
    s = str(hint).strip().lower().replace("_", "-")
    if s.startswith("zh"):
        return "zh"
    if s.startswith("en"):
        return "en"
    if s.startswith("ja"):
        return "ja"
    if s.startswith("ko"):
        return "ko"
    if len(s) >= 2 and s[:2].isalpha():
        return s[:2]
    return None


def create_whisperx(
    audio_file: str,
    subtitle_file: str,
    language_hint: Optional[str] = None,
) -> bool:
    """
    Transcribe with WhisperX and run forced alignment. Writes UTF-8 SRT.
    Returns True on success.
    """
    if _whisperx_module is None:
        logger.warning(
            "whisperx is not installed. Install with: pip install -r requirements-whisperx.txt"
        )
        return False
    if not audio_file or not os.path.isfile(audio_file):
        logger.error(f"whisperx: audio file missing: {audio_file}")
        return False
    if not subtitle_file:
        subtitle_file = f"{audio_file}.srt"

    wx = config.whisperx
    dev = (wx.get("device") or "cpu").strip().lower()
    if dev not in ("cuda", "cpu"):
        dev = "cpu"
    ctype = (wx.get("compute_type") or "int8").strip().lower()
    model_name = (wx.get("model") or "base").strip()
    batch_size = int(wx.get("batch_size", 8) or 8)

    cfg_lang = (wx.get("language") or "").strip()
    language = cfg_lang or _whisperx_lang_hint(language_hint)

    logger.info(
        f"whisperx: model={model_name}, device={dev}, compute_type={ctype}, language={language or 'auto'}"
    )

    try:
        audio = _whisperx_module.load_audio(audio_file)
        asr_model = _whisperx_module.load_model(
            model_name, dev, compute_type=ctype
        )
        try:
            transcribe_kw = {"batch_size": batch_size}
            if language:
                transcribe_kw["language"] = language
            result = asr_model.transcribe(audio, **transcribe_kw)
        finally:
            del asr_model
            gc.collect()
            if dev == "cuda":
                try:
                    import torch

                    torch.cuda.empty_cache()
                except Exception:
                    pass

        lang_code = language or result.get("language")
        if not lang_code:
            logger.error("whisperx: no language from transcript; set [whisperx] language in config")
            return False
        lang_code = str(lang_code).lower()
        if len(lang_code) > 2:
            lang_code = lang_code[:2]

        align_model, align_metadata = _whisperx_module.load_align_model(
            language_code=lang_code, device=dev
        )
        try:
            result = _whisperx_module.align(
                result["segments"],
                align_model,
                align_metadata,
                audio,
                dev,
                return_char_alignments=False,
            )
        finally:
            del align_model
            gc.collect()
            if dev == "cuda":
                try:
                    import torch

                    torch.cuda.empty_cache()
                except Exception:
                    pass

        segments = result.get("segments") or []
        lines = []
        idx = 1
        for seg in segments:
            text = (seg.get("text") or "").strip()
            if not text:
                continue
            start = float(seg["start"])
            end = float(seg["end"])
            lines.append(utils.text_to_srt(idx, text, start, end))
            idx += 1

        with open(subtitle_file, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + ("\n" if lines else ""))
        logger.info(f"whisperx: wrote {len(lines)} cues to {subtitle_file}")
        return True
    except Exception as e:
        logger.exception(f"whisperx failed: {e}")
        return False


def sync_last_cue_to_audio_duration(
    subtitle_file: str, audio_duration: float, max_gap: float = 0.35
) -> bool:
    """If last SRT end is noticeably before audio end, extend last cue end time."""
    if not subtitle_file or not os.path.isfile(subtitle_file) or audio_duration <= 0:
        return False

    def ts_to_sec(ts: str) -> float:
        ts = ts.strip()
        hh, mm, ss_ms = ts.split(":")
        sec, ms = ss_ms.split(",")
        return int(hh) * 3600 + int(mm) * 60 + int(sec) + int(ms) / 1000.0

    with open(subtitle_file, "r", encoding="utf-8") as f:
        raw = f.read()
    blocks = [b.strip() for b in re.split(r"\n\s*\n+", raw.strip()) if b.strip()]
    if not blocks:
        return False
    last_lines = blocks[-1].split("\n")
    if len(last_lines) < 2:
        return False
    time_line = last_lines[1].strip()
    if "-->" not in time_line:
        return False
    a, b = [x.strip() for x in time_line.split("-->", 1)]
    try:
        end_sec = ts_to_sec(b)
        start_sec = ts_to_sec(a)
    except ValueError:
        return False

    if audio_duration - end_sec <= max_gap:
        return False

    new_end = max(end_sec, audio_duration - 0.05)
    if new_end <= start_sec:
        new_end = start_sec + 0.2
    last_lines[1] = (
        f"{utils.time_convert_seconds_to_hmsm(start_sec)} --> "
        f"{utils.time_convert_seconds_to_hmsm(new_end)}"
    )
    blocks[-1] = "\n".join(last_lines)
    out = "\n\n".join(blocks) + "\n"
    with open(subtitle_file, "w", encoding="utf-8") as f:
        f.write(out)
    logger.info(
        f"adjusted last subtitle end to ~{new_end:.2f}s (audio {audio_duration:.2f}s)"
    )
    return True


def _whisper_device() -> str:
    d = device if isinstance(device, str) else "cpu"
    d = d.strip().lower()
    return "cuda" if d == "cuda" else "cpu"


def _resolve_whisper_model_path() -> Optional[str]:
    """
    优先使用 config [whisper] model_path 指向的本地 CTranslate2 模型目录；
    未配置时沿用项目 models/whisper-{model_size} 或 HuggingFace 模型名。
    """
    custom = (config.whisper.get("model_path") or "").strip()
    if custom:
        path = os.path.abspath(os.path.expandvars(os.path.expanduser(custom)))
        if not os.path.isdir(path):
            logger.error(f"whisper model_path 不是有效目录: {path}")
            return None
        bin_file = os.path.join(path, "model.bin")
        if not os.path.isfile(bin_file):
            logger.error(
                f"whisper 本地模型目录缺少 model.bin（须为 faster-whisper / CTranslate2 格式）: {path}"
            )
            return None
        return path

    root = utils.root_dir()
    local_dir = os.path.join(root, "models", f"whisper-{model_size}")
    model_bin_file = os.path.join(local_dir, "model.bin")
    if os.path.isdir(local_dir) and os.path.isfile(model_bin_file):
        return local_dir
    return model_size


def create(audio_file, subtitle_file: str = ""):
    global model
    if WhisperModel is None:
        logger.warning("faster_whisper not available, skipping whisper subtitle generation")
        return ""
    if not model:
        model_path = _resolve_whisper_model_path()
        if model_path is None:
            return None

        dev = _whisper_device()
        logger.info(
            f"loading model: {model_path}, device: {dev}, compute_type: {compute_type}"
        )
        try:
            model = WhisperModel(
                model_size_or_path=model_path, device=dev, compute_type=compute_type
            )
        except Exception as e:
            logger.error(
                f"failed to load model: {e} \n\n"
                f"********************************************\n"
                f"this may be caused by network issue. \n"
                f"please download the model manually and put it in the 'models' folder. \n"
                f"see README.md FAQ for more details.\n"
                f"********************************************\n\n"
            )
            return None

    logger.info(f"start, output file: {subtitle_file}")
    if not subtitle_file:
        subtitle_file = f"{audio_file}.srt"

    segments, info = model.transcribe(
        audio_file,
        beam_size=5,
        word_timestamps=True,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500),
    )

    logger.info(
        f"detected language: '{info.language}', probability: {info.language_probability:.2f}"
    )

    start = timer()
    subtitles = []

    def recognized(seg_text, seg_start, seg_end):
        seg_text = seg_text.strip()
        if not seg_text:
            return

        msg = "[%.2fs -> %.2fs] %s" % (seg_start, seg_end, seg_text)
        logger.debug(msg)

        subtitles.append(
            {"msg": seg_text, "start_time": seg_start, "end_time": seg_end}
        )

    for segment in segments:
        words_idx = 0
        words_len = len(segment.words)

        seg_start = 0
        seg_end = 0
        seg_text = ""

        if segment.words:
            is_segmented = False
            for word in segment.words:
                if not is_segmented:
                    seg_start = word.start
                    is_segmented = True

                seg_end = word.end
                # If it contains punctuation, then break the sentence.
                seg_text += word.word

                if utils.str_contains_punctuation(word.word):
                    # remove last char
                    seg_text = seg_text[:-1]
                    if not seg_text:
                        continue

                    recognized(seg_text, seg_start, seg_end)

                    is_segmented = False
                    seg_text = ""

                if words_idx == 0 and segment.start < word.start:
                    seg_start = word.start
                if words_idx == (words_len - 1) and segment.end > word.end:
                    seg_end = word.end
                words_idx += 1

        if not seg_text:
            continue

        recognized(seg_text, seg_start, seg_end)

    end = timer()

    diff = end - start
    logger.info(f"complete, elapsed: {diff:.2f} s")

    idx = 1
    lines = []
    for subtitle in subtitles:
        text = subtitle.get("msg")
        if text:
            lines.append(
                utils.text_to_srt(
                    idx, text, subtitle.get("start_time"), subtitle.get("end_time")
                )
            )
            idx += 1

    sub = "\n".join(lines) + "\n"
    with open(subtitle_file, "w", encoding="utf-8") as f:
        f.write(sub)
    logger.info(f"subtitle file created: {subtitle_file}")


def file_to_subtitles(filename):
    if not filename or not os.path.isfile(filename):
        return []

    times_texts = []
    current_times = None
    current_text = ""
    index = 0
    with open(filename, "r", encoding="utf-8") as f:
        for line in f:
            times = re.findall("([0-9]*:[0-9]*:[0-9]*,[0-9]*)", line)
            if times:
                current_times = line
            elif line.strip() == "" and current_times:
                index += 1
                times_texts.append((index, current_times.strip(), current_text.strip()))
                current_times, current_text = None, ""
            elif current_times:
                current_text += line
    return times_texts


def levenshtein_distance(s1, s2):
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)

    if len(s2) == 0:
        return len(s1)

    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row

    return previous_row[-1]


def similarity(a, b):
    distance = levenshtein_distance(a.lower(), b.lower())
    max_length = max(len(a), len(b))
    return 1 - (distance / max_length)


def correct(subtitle_file, video_script):
    subtitle_items = file_to_subtitles(subtitle_file)
    script_lines = utils.split_string_by_punctuations(video_script)

    corrected = False
    new_subtitle_items = []
    script_index = 0
    subtitle_index = 0

    while script_index < len(script_lines) and subtitle_index < len(subtitle_items):
        script_line = script_lines[script_index].strip()
        subtitle_line = subtitle_items[subtitle_index][2].strip()

        if script_line == subtitle_line:
            new_subtitle_items.append(subtitle_items[subtitle_index])
            script_index += 1
            subtitle_index += 1
        else:
            combined_subtitle = subtitle_line
            start_time = subtitle_items[subtitle_index][1].split(" --> ")[0]
            end_time = subtitle_items[subtitle_index][1].split(" --> ")[1]
            next_subtitle_index = subtitle_index + 1

            while next_subtitle_index < len(subtitle_items):
                next_subtitle = subtitle_items[next_subtitle_index][2].strip()
                if similarity(
                    script_line, combined_subtitle + " " + next_subtitle
                ) > similarity(script_line, combined_subtitle):
                    combined_subtitle += " " + next_subtitle
                    end_time = subtitle_items[next_subtitle_index][1].split(" --> ")[1]
                    next_subtitle_index += 1
                else:
                    break

            if similarity(script_line, combined_subtitle) > 0.8:
                logger.warning(
                    f"Merged/Corrected - Script: {script_line}, Subtitle: {combined_subtitle}"
                )
                new_subtitle_items.append(
                    (
                        len(new_subtitle_items) + 1,
                        f"{start_time} --> {end_time}",
                        script_line,
                    )
                )
                corrected = True
            else:
                logger.warning(
                    f"Mismatch - Script: {script_line}, Subtitle: {combined_subtitle}"
                )
                new_subtitle_items.append(
                    (
                        len(new_subtitle_items) + 1,
                        f"{start_time} --> {end_time}",
                        script_line,
                    )
                )
                corrected = True

            script_index += 1
            subtitle_index = next_subtitle_index

    # Process the remaining lines of the script.
    while script_index < len(script_lines):
        logger.warning(f"Extra script line: {script_lines[script_index]}")
        if subtitle_index < len(subtitle_items):
            new_subtitle_items.append(
                (
                    len(new_subtitle_items) + 1,
                    subtitle_items[subtitle_index][1],
                    script_lines[script_index],
                )
            )
            subtitle_index += 1
        else:
            new_subtitle_items.append(
                (
                    len(new_subtitle_items) + 1,
                    "00:00:00,000 --> 00:00:00,000",
                    script_lines[script_index],
                )
            )
        script_index += 1
        corrected = True

    if corrected:
        with open(subtitle_file, "w", encoding="utf-8") as fd:
            for i, item in enumerate(new_subtitle_items):
                fd.write(f"{i + 1}\n{item[1]}\n{item[2]}\n\n")
        logger.info("Subtitle corrected")
    else:
        logger.success("Subtitle is correct")


if __name__ == "__main__":
    task_id = "c12fd1e6-4b0a-4d65-a075-c87abe35a072"
    task_dir = utils.task_dir(task_id)
    subtitle_file = f"{task_dir}/subtitle.srt"
    audio_file = f"{task_dir}/audio.mp3"

    subtitles = file_to_subtitles(subtitle_file)
    print(subtitles)

    script_file = f"{task_dir}/script.json"
    with open(script_file, "r") as f:
        script_content = f.read()
    s = json.loads(script_content)
    script = s.get("script")

    correct(subtitle_file, script)

    subtitle_file = f"{task_dir}/subtitle-test.srt"
    create(audio_file, subtitle_file)
