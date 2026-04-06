# 部署指南

## 适用范围

这份文档说明如何运行和部署当前的 `robotdoc-agent` 应用，用于本地演示、组内共享或轻量级自托管。

当前应用包括：

- CLI
- FastAPI 后端
- 浏览器 demo

它更适合研究演示和原型部署，而不是大规模生产流量场景。

## 1. 环境建议

推荐环境：

- Linux
- Python 3.10+
- 支持 CUDA 的 GPU，用于 live multimodal generation

如果只有 CPU，有些流程仍然能跑，但 live generation 会明显更慢。

## 2. 安装依赖

先创建环境：

```bash
conda create -n robotrag python=3.10 -y
conda activate robotrag
```

安装运行时依赖：

```bash
pip install pandas rank-bm25 pillow torch transformers fastapi uvicorn pydantic langgraph qwen-vl-utils
```

如果你还想跑完整的数据重建流程：

```bash
pip install pymupdf paddlex tqdm
```

如果你还要运行可选的视觉检索脚本：

```bash
pip install colpali-engine
```

## 3. 仓库初始化

在仓库根目录执行：

```bash
cd /path/to/robotdoc-agent
export PYTHONPATH=$PWD/src
```

当前 demo 可以直接复用仓库里已经提供的数据和缓存产物。

## 4. 启动 API

```bash
uvicorn apps.api:app --host 0.0.0.0 --port 8000 --log-level info
```

本地浏览器访问：

```text
http://127.0.0.1:8000/
```

健康检查：

```bash
curl http://127.0.0.1:8000/health
```

## 5. API 接口

### `GET /health`

基础健康检查。

### `GET /`

交互式浏览器 demo。

### `GET /demo/examples`

返回 demo 页面内置示例问题。

### `GET /page-image/{doc_id}/{page_idx}`

返回证据页图片，用于页面预览。

### `POST /qa`

返回 runtime 的完整调试信息。

示例：

```bash
curl -X POST http://127.0.0.1:8000/qa \
  -H "Content-Type: application/json" \
  -d '{"query":"degrees of freedom 7","query_id":"q003"}'
```

### `POST /qa/simple`

返回更适合用户侧展示的简化结果。

示例：

```bash
curl -X POST http://127.0.0.1:8000/qa/simple \
  -H "Content-Type: application/json" \
  -d '{"query":"robot components","query_id":"q010"}'
```

## 6. 部署建议

如果是轻量内部部署，建议：

- 在带 GPU 的机器上直接运行 `uvicorn`
- 数据和 outputs 保留在本地磁盘
- 直接使用现有浏览器 demo 作为主要展示界面

如果你想更像正式服务：

- 用 `nginx` 反向代理 FastAPI
- 用 `systemd` 或进程管理工具托管 `uvicorn`
- 配一个内网域名
- 把运行日志单独存放

## 7. 类生产启动示例

```bash
uvicorn apps.api:app --host 0.0.0.0 --port 8000 --workers 1
```

如果 GPU 模型在进程内加载，而且显存有限，建议先保持单 worker。

## 8. 部署后验证清单

部署完成后，建议检查：

1. `/health` 是否返回 `{"status":"ok"}`
2. 浏览器能否打开 `/`
3. benchmark query + 正确 `query_id` 是否可用
4. 空 `query_id` 的 live query 是否可用
5. 证据页图片预览是否正常显示

## 9. 当前限制

- 第一次 live generation 可能比较慢，因为模型需要加载
- verification 仍然是启发式机制，不是严格形式化证明
- live fallback retrieval 目前还是以 BM25 为主
- 仓库暂时还没有提供完全锁定版本的环境文件

## 10. 后续可加强方向

- 增加固定版本的 `requirements.txt` 或 `environment.yml`
- 增加结构化日志
- 增加请求限流
- 如果对外开放，增加认证机制
- 对 live generation 做更多缓存
