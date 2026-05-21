# 岁阅留声 · AI 视频生成后端系统

> 把方言和回忆，变成一部专属短片。

岁阅留声是一款面向家庭的微信小程序，用户用方言或普通话讲述一段回忆，AI 自动生成画册风格的短视频。本仓库为**后端系统**，包含 Go 业务服务和 Python AI Agent 服务。

## 系统架构

```
┌──────────────────────────────────────────────────────────────┐
│                   Go 业务后端 (Gin + Ent)                      │
│         认证 · 记录管理 · COS 上传 · HITL 接口 · 回调           │
│                          :8081                                │
└────────────┬───────────────────────────────┬─────────────────┘
             │ HTTP (内部)                    │ 回调
             ▼                               │
┌─────────────────────────┐    ┌─────────────▼─────────────────┐
│    Python AI 后端        │    │         PostgreSQL             │
│   FastAPI + Celery       │◄───│         Redis (Broker +        │
│   LangGraph 11 节点管道   │    │          Checkpointer)         │
│   :8000 (内部)           │    └───────────────────────────────┘
└─────────────────────────┘
```

**核心流程：** 用户录音 → Go 后端创建记录 → 调用 Python AI → Celery 异步执行 LangGraph 管道（分镜生成 → TTS → AI 绘图 → AI 视频 → FFmpeg 合成 → 上传 COS）→ 回调 Go 后端。

## Agent 编排设计

基于 LangGraph 实现 11 节点多 Agent 协作管道：

```
START → companion_extract → director_storyboard → hitl_storyboard
       → tts_generate → image_generate → video_generate
       → transition_align → synthesize → hitl_final → upload_complete → END
```

**关键设计：**

| 机制 | 实现 |
|------|------|
| **状态管理** | `PipelineState` TypedDict，节点间自动合并 |
| **断点续传** | Redis Checkpointer，支持任务中断后恢复 |
| **人机协同** | HITL 节点，分镜确认/最终审核可人工干预 |
| **视觉一致性** | 角色/环境锚点持久化，跨分镜复用 |

## 技术栈

| 层 | 技术 |
|---|---|
| **Go 后端** | Go · Gin · Ent ORM · PostgreSQL · JWT |
| **Python AI** | Python · FastAPI · Celery · LangGraph · LangChain |
| **AI 引擎** | DeepSeek (LLM) · 火山 TTS · 智谱 CogView-4 · Seedance (视频) |
| **数据存储** | PostgreSQL · Redis |
| **云服务** | 腾讯云 COS |

## 项目结构

```
sui_yue_liu_sheng/
├── server-go/                 # Go 业务后端
│   ├── cmd/api/               # 入口
│   ├── ent/                   # 数据模型 (Ent ORM)
│   └── internal/              # 业务逻辑
│       ├── handler/           # HTTP 处理器
│       ├── service/           # 业务服务
│       ├── repository/        # 数据访问
│       └── config/            # 配置管理
│
└── server-python/             # Python AI 后端
    ├── app/                   # FastAPI 入口
    ├── core/                  # Agent 核心
    │   ├── graph/             # LangGraph 编排
    │   │   ├── builder.py     # 图构建器
    │   │   ├── state.py       # 状态定义
    │   │   ├── runner.py      # 执行器
    │   │   └── nodes/         # 11 个 Agent 节点
    │   ├── director_chain.py  # LLM Chain 1
    │   └── storyboard_chain.py # LLM Chain 2
    ├── domain/                # 业务逻辑
    ├── infrastructure/        # 基础设施
    └── integrations/          # 外部 API 集成
```

## 核心指标

基于实测数据：

| 指标 | 数值 |
|------|------|
| LLM 调用次数 | 2 次 |
| 端到端耗时 | ~90 秒 |
| 分镜数量 | 6 个 (1 video + 5 image) |
| Token 消耗 | ~900 / 次 |
| JSON 合规率 | 100% |

## 快速启动

```bash
# 1. 配置环境变量
cp .env.example .env
# 编辑 .env 填入 API Key

# 2. 启动服务
docker-compose up -d

# 3. 访问 API
curl http://localhost:8081/api/v1/health
```

## 环境变量

```bash
# LLM
OPENAI_API_KEY=your_key
OPENAI_BASE_URL=https://api.deepseek.com
OPENAI_MODEL=deepseek-v4-flash

# TTS (火山引擎)
VOLC_APP_ID=your_app_id
VOLC_ACCESS_TOKEN=your_token

# 图片生成 (智谱)
ZHIPU_AI_API_KEY=your_key

# 视频生成 (Seedance)
ARK_API_KEY=your_key
ARK_ENDPOINT_ID=your_endpoint

# 对象存储 (腾讯云 COS)
COS_SECRET_ID=your_id
COS_SECRET_KEY=your_key
COS_REGION=ap-guangzhou
COS_BUCKET=your_bucket
```
