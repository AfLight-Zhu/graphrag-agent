#!/usr/bin/env python3
"""启动 BridgePipeline 可视化 Web 服务。"""

import uvicorn

if __name__ == "__main__":
    uvicorn.run("api_server:app", host="127.0.0.1", port=8766, reload=False)
