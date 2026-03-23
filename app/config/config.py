import os
import shutil
import socket

import toml
from loguru import logger

root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

try:
    from dotenv import load_dotenv

    load_dotenv(os.path.join(root_dir, ".env"))
except ImportError:
    pass


def _resolve_config_path() -> str:
    p = os.environ.get("MONEYMAKER_CONFIG") or os.environ.get("CONFIG_PATH")
    if p:
        return os.path.abspath(os.path.expandvars(os.path.expanduser(p.strip().strip('"'))))
    return os.path.join(root_dir, "config.toml")


config_file = _resolve_config_path()


def _apply_env_overrides(cfg: dict) -> None:
    """Override TOML values from environment (secrets should not be committed)."""
    app = cfg.setdefault("app", {})

    def set_app(key: str, value: str):
        if value and str(value).strip():
            app[key] = value.strip()

    mapping = [
        ("OPENAI_API_KEY", "openai_api_key"),
        ("MONEYMAKER_OPENAI_API_KEY", "openai_api_key"),
        ("MOONSHOT_API_KEY", "moonshot_api_key"),
        ("MONEYMAKER_MOONSHOT_API_KEY", "moonshot_api_key"),
        ("ONEAPI_API_KEY", "oneapi_api_key"),
        ("GEMINI_API_KEY", "gemini_api_key"),
        ("MONEYMAKER_GEMINI_API_KEY", "gemini_api_key"),
        ("QWEN_API_KEY", "qwen_api_key"),
        ("DASHSCOPE_API_KEY", "qwen_api_key"),
        ("DEEPSEEK_API_KEY", "deepseek_api_key"),
        ("MODELSCOPE_API_KEY", "modelscope_api_key"),
        ("ERNIE_API_KEY", "ernie_api_key"),
        ("ERNIE_SECRET_KEY", "ernie_secret_key"),
        ("AZURE_OPENAI_API_KEY", "azure_api_key"),
        ("CLOUDFLARE_API_KEY", "cloudflare_api_key"),
        ("POLLINATIONS_API_KEY", "pollinations_api_key"),
        ("REDIS_PASSWORD", "redis_password"),
        ("MONEYMAKER_API_KEY", "api_key"),
    ]
    for env_name, app_key in mapping:
        v = os.environ.get(env_name)
        if v is not None:
            set_app(app_key, v)

    px = os.environ.get("PEXELS_API_KEYS") or os.environ.get("PEXELS_API_KEY")
    if px and str(px).strip():
        keys = [k.strip() for k in str(px).split(",") if k.strip()]
        if keys:
            app["pexels_api_keys"] = keys

    pix = os.environ.get("PIXABAY_API_KEYS") or os.environ.get("PIXABAY_API_KEY")
    if pix and str(pix).strip():
        keys = [k.strip() for k in str(pix).split(",") if k.strip()]
        if keys:
            app["pixabay_api_keys"] = keys

    sf = cfg.setdefault("siliconflow", {})
    sk = os.environ.get("SILICONFLOW_API_KEY")
    if sk and str(sk).strip():
        sf["api_key"] = sk.strip()

    az = cfg.setdefault("azure", {})
    for env_name, key in (
        ("AZURE_SPEECH_KEY", "speech_key"),
        ("AZURE_SPEECH_REGION", "speech_region"),
    ):
        v = os.environ.get(env_name)
        if v and str(v).strip():
            az[key] = v.strip()


def load_config():
    if os.path.isdir(config_file):
        shutil.rmtree(config_file)

    if not os.path.isfile(config_file):
        example_file = os.path.join(root_dir, "config.example.toml")
        if os.path.isfile(example_file):
            shutil.copyfile(example_file, config_file)
            logger.info("copy config.example.toml to config.toml")

    logger.info(f"load config from file: {config_file}")

    try:
        _config_ = toml.load(config_file)
    except Exception as e:
        logger.warning(f"load config failed: {str(e)}, try to load as utf-8-sig")
        with open(config_file, mode="r", encoding="utf-8-sig") as fp:
            _cfg_content = fp.read()
            _config_ = toml.loads(_cfg_content)
    _apply_env_overrides(_config_)
    return _config_


def save_config():
    with open(config_file, "w", encoding="utf-8") as f:
        _cfg["app"] = app
        _cfg["azure"] = azure
        _cfg["siliconflow"] = siliconflow
        _cfg["ui"] = ui
        _cfg["whisper"] = whisper
        _cfg["whisperx"] = whisperx
        _cfg["video"] = video
        f.write(toml.dumps(_cfg))


_cfg = load_config()
app = _cfg.get("app", {})
whisper = _cfg.get("whisper", {})
whisperx = _cfg.get("whisperx", {})
video = _cfg.get("video", {})
proxy = _cfg.get("proxy", {})
azure = _cfg.get("azure", {})
siliconflow = _cfg.get("siliconflow", {})
ui = _cfg.get(
    "ui",
    {
        "hide_log": False,
    },
)

hostname = socket.gethostname()

log_level = _cfg.get("log_level", "DEBUG")
listen_host = _cfg.get("listen_host", "0.0.0.0")
listen_port = _cfg.get("listen_port", 8080)
project_name = _cfg.get("project_name", "MoneyMaker")
project_description = _cfg.get(
    "project_description",
    "MoneyMaker — AI 辅助短视频文案、素材、字幕与合成",
)
project_version = _cfg.get("project_version", "1.2.6")
reload_debug = False

imagemagick_path = app.get("imagemagick_path", "")
if imagemagick_path and os.path.isfile(imagemagick_path):
    os.environ["IMAGEMAGICK_BINARY"] = imagemagick_path

ffmpeg_path = app.get("ffmpeg_path", "")
if ffmpeg_path and os.path.isfile(ffmpeg_path):
    os.environ["IMAGEIO_FFMPEG_EXE"] = ffmpeg_path

logger.info(f"{project_name} v{project_version}")
