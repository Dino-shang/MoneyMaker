"""API 入口：與 README / docker-compose 中的 `python main.py` 對齊。"""

import uvicorn

from app.config import config

if __name__ == "__main__":
    uvicorn.run(
        "app.asgi:app",
        host=config.listen_host,
        port=config.listen_port,
        reload=config.reload_debug,
    )
