# Agent Runtime 中文文档

## 总体说明

这份文档介绍 `robotdoc-agent` 的运行时应用层。

当前仓库已经不只是一个多模态 RAG 实验项目，它还包含了一套正式的 agent runtime，可以把已有的检索、生成和验证能力组织成一个可运行的问答系统。

当前 runtime 具备：

- 结构化 agent 工作流
- benchmark query 的产物复用
- 新 query 的 live retrieval fallback
- 新 query 的 live multimodal generation
- 基于 OCR 的 claim 级 evidence verification
- CLI、FastAPI 和浏览器 demo

如果你更关心如何部署，请看 [deployment_zh.md](deployment_zh.md)。

对外项目名：`robotdoc-agent`
内部 Python 包名：`robotdoc_rag`

## 架构分层

当前系统可以理解成四层。

### 1. RAG Core

这是原始项目能力层，包括：

- PDF 渲染
- OCR 提取与清洗
- 页面级检索
- 视觉重排
- 多模态答案生成
- 检索与生成评估

主要位置：

- `scripts/data_preparation/`
- `scripts/training/`
- `scripts/evaluation/`
- `scripts/generation/`
- `src/robotdoc_rag/retriever.py`

### 2. Service Layer

这一层把原有项目能力包装成 runtime 可直接调用的稳定接口：

- `src/robotdoc_rag/services/retrieval_service.py`
- `src/robotdoc_rag/services/generation_service.py`
- `src/robotdoc_rag/services/evaluation_service.py`

这层的意义是：让 runtime 不用直接依赖底层 CSV、JSON 或脚本路径。

### 3. Agent Runtime

正式 runtime 位于：

- `src/robotdoc_rag/agent/`

关键文件包括：

- `src/robotdoc_rag/agent/graph.py`
- `src/robotdoc_rag/agent/runtime.py`
- `src/robotdoc_rag/agent/state.py`
- `src/robotdoc_rag/agent/nodes/`
- `src/robotdoc_rag/agent/tools/evidence_tools.py`

### 4. Repo-Local Skills

这一层用于沉淀可复用能力与辅助脚本：

- `src/robotdoc_rag/skills/query-routing/`
- `src/robotdoc_rag/skills/evidence-grounding/`
- `src/robotdoc_rag/skills/retrieval-debug/`
- `src/robotdoc_rag/skills/experiment-report/`

## Runtime 流程

当前 graph 主要包含以下阶段：

1. `analyze_query`
   把问题分类成 `fact`、`layout`、`navigation` 或 `semantic`

2. `plan_retrieval`
   决定优先使用哪条检索路径

3. `retrieve_candidates`
   如果有 benchmark 结果，就优先读取已有产物；如果是新 query，则回退到 live BM25 retrieval

4. `consolidate_evidence`
   从候选检索结果里筛出下游真正要用的证据页

5. `plan_generation`
   决定使用哪种生成策略，例如 `single_page` 或 `multi_image_joint`

6. `generate_answer`
   如果已有缓存生成结果就复用；如果 query 是新的，就做 live multimodal generation

7. `verify_answer`
   使用 evidence pages 的 OCR clean text 对答案中的 claim 做校验

8. `assemble_final_response`
   输出最终答案，同时带上 groundedness、confidence、evidence pages、supported claims、unsupported claims

## 当前 Runtime 行为

### Retrieval

当前 runtime 的默认偏好大致如下：

- `fact` 和部分 `semantic` 问题优先 `two_stage`
- `layout` 问题优先 `siglip_v1`
- `navigation` 更偏向文本检索

如果没有命中已有 benchmark artifact，则回退到 live BM25。

### Generation

当前 generation 有两种模式：

- 复用已有 generation 结果
- 对新 query 做 live multimodal generation

### Verification

当前 runtime 已经支持 claim 级别的 OCR-aware verification。

主要输出包括：

- `supported_claims`
- `unsupported_claims`
- `claim_support_map`
- `issues`
- `confidence`
- `grounded`

这对以下情况特别关键：

- fact 问题
- 多页长答案
- live fallback retrieval
- 跨文档证据污染

## Skills

当前仓库里的 repo-local skills 包括：

### Query Routing

规定不同问题类型下应该优先采用哪种检索策略。

### Evidence Grounding

规定答案中的 claim 如何与证据页进行核对。

### Retrieval Debug

帮助快速分析 retrieval failure 的模式。

### Experiment Report

帮助快速输出当前系统和实验状态总结。

## 正式入口

### 1. Smoke Test 脚本

如果你要开发时看完整调试输出，优先跑这个：

```bash
export PYTHONPATH=$PWD/src
python scripts/agent/run_agent_runtime_smoke.py
python scripts/agent/run_agent_runtime_smoke.py --query "workspace diagram" --query-id q005
python scripts/agent/run_agent_runtime_smoke.py --use-langgraph
```

### 2. 正式 CLI

普通输出：

```bash
export PYTHONPATH=$PWD/src
python apps/cli.py "degrees of freedom 7" --query-id q003
```

JSON 输出：

```bash
export PYTHONPATH=$PWD/src
python apps/cli.py "what is the safety rating" --query-id custom001 --output json
```

### 3. FastAPI

启动服务：

```bash
export PYTHONPATH=$PWD/src
uvicorn apps.api:app --host 127.0.0.1 --port 8000 --log-level info
```

健康检查：

```bash
curl http://127.0.0.1:8000/health
```

完整调试响应：

```bash
curl -X POST http://127.0.0.1:8000/qa \
  -H "Content-Type: application/json" \
  -d '{"query":"degrees of freedom 7","query_id":"q003"}'
```

简化用户响应：

```bash
curl -X POST http://127.0.0.1:8000/qa/simple \
  -H "Content-Type: application/json" \
  -d '{"query":"degrees of freedom 7","query_id":"q003"}'
```

### 4. 浏览器 Demo

服务启动后，直接打开：

```text
http://127.0.0.1:8000/
```

demo 页面会展示：

- answer
- groundedness
- confidence
- evidence pages
- supported claims
- unsupported claims
- issues
- evidence page 预览图
- benchmark / live 模式提示
- 浏览器中的 recent query history

## 怎么运行验证

建议你按这个顺序验证：

1. 先跑 benchmark fact query

```bash
export PYTHONPATH=$PWD/src
python apps/cli.py "degrees of freedom 7" --query-id q003
```

2. 再跑 benchmark layout query

```bash
export PYTHONPATH=$PWD/src
python apps/cli.py "workspace diagram" --query-id q005 --output json
```

3. 再跑一个新 query，验证 live retrieval + live generation

```bash
export PYTHONPATH=$PWD/src
python apps/cli.py "what is the safety rating" --query-id custom001 --output json
```

4. 启动 API 服务并请求 `/qa/simple`

```bash
curl -X POST http://127.0.0.1:8000/qa/simple \
  -H "Content-Type: application/json" \
  -d '{"query":"robot components","query_id":"q010"}'
```

5. 最后在浏览器里打开 demo 页面做交互式验证

## 当前限制

- live fallback retrieval 目前默认还是 BM25
- verification 虽然已经比之前强很多，但本质上仍然是启发式校验
- live generation 第一次加载模型会比较慢
- `/qa` 返回的是完整 runtime payload，`/qa/simple` 才是更适合最终用户的接口
- layout 类问题仍然可能受到跨文档证据污染影响
- 依赖安装目前还没有完全锁版本

## 面向开源使用者的建议

如果你第一次接触这个仓库，最建议的上手方式是：

1. 先直接用仓库自带产物启动 demo
2. 先测 benchmark query
3. 再测空 `query_id` 的 live query
4. 如果想扩展 runtime，再去看 `services/` 和 `agent/`

## 当前项目状态

到现在这个阶段，项目已经有了：

- 可重建的 multimodal RAG pipeline
- shared services
- formal schemas
- LangGraph runtime
- claim-level verification
- repo-local skills
- CLI
- API
- 浏览器 demo

换句话说，这已经是一个能跑、能解释、能展示的 agentic RAG prototype。

## 建议的扩展入口

如果你后面想继续扩展，这几个位置最值得看：

- `retrieval_service.py`
  可以扩展更强的 live retrieval
- `generation_service.py`
  可以增加缓存或替换生成器
- `agent/nodes/verify.py`
  可以继续加强 grounding 逻辑
- `apps/api.py`
  可以接更完整的前端展示层
