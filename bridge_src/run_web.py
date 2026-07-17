#!/usr/bin/env python3
"""启动 BridgePipeline Web 可视化服务。"""

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "web_server:app",
        host="127.0.0.1",
        port=8765,
        reload=False,
    )
