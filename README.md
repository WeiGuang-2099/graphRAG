# GraphRAG IT Ops Assistant

[English](#english) | [中文](#chinese)

---

<a name="english"></a>

## English

### Overview

An intelligent IT operations assistant based on GraphRAG technology. It builds a knowledge graph of microservice architecture and uses AI to automatically perform Root Cause Analysis (RCA) through dependency relationships, helping quickly identify the source of failures.

### Features

- **Knowledge Graph**: Visualizes microservice architecture and dependencies using Neo4j
- **Intelligent Q&A**: Natural language interaction powered by LLM (GLM)
- **Root Cause Analysis**: AI-driven fault tracing through dependency chains
- **Visual Interface**: Interactive graph visualization with D3.js

### Tech Stack

| Component | Technology |
|-----------|------------|
| Graph Database | Neo4j (Docker) |
| LLM | Zhipu GLM |
| Backend | Python + FastAPI |
| Frontend | Vue 3 + D3.js |

### Project Structure

```
graphRAG/
├── backend/
│   ├── main.py              # FastAPI entry point
│   ├── config.py            # Configuration management
│   ├── routes/
│   │   ├── chat.py          # Chat API
│   │   └── graph.py         # Graph API
│   ├── services/
│   │   ├── neo4j_service.py # Neo4j queries
│   │   └── llm_service.py   # LLM integration
│   ├── data/
│   │   └── init_graph.cypher # Graph initialization script
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── App.vue
│   │   ├── components/
│   │   │   ├── ChatBox.vue
│   │   │   └── GraphView.vue
│   │   └── api/
│   └── package.json
│
├── .env.example
└── README.md
```

### Quick Start

#### Prerequisites

- Docker (for Neo4j)
- Python 3.10+
- Node.js 18+

#### 1. Start Neo4j

```bash
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  neo4j:latest
```

#### 2. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Copy and configure environment variables
cp ../.env.example ../.env
# Edit .env with your credentials

# Initialize graph data
python -c "from services.neo4j_service import Neo4jService; Neo4jService().init_data()"

# Start server
uvicorn main:app --reload
```

#### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

#### 4. Access the Application

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat` | POST | Main chat interface for RCA queries |
| `/api/graph` | GET | Get full graph data for visualization |
| `/api/graph/subgraph` | POST | Get subgraph related to reasoning |

### Demo Scenario

**Question**: "The e-commerce platform suddenly became slow, help me check possible causes?"

**System Response**:
1. **Entity Recognition**: Identifies "e-commerce platform" as an application node
2. **Graph Retrieval**: Queries the dependency chain: E-commerce Platform -> Order Service -> MySQL Database
3. **Correlation Analysis**: Finds an Incident node on MySQL: "Connection limit exceeded"
4. **AI Answer**: "After investigation, the possible root cause is: the MySQL master database that the order service depends on has a P1-level incident: connection limit exceeded. It is recommended to check the database connection pool configuration immediately."

### License

MIT

---

<a name="chinese"></a>

## 中文

### 项目概述

基于 GraphRAG 技术的 IT 智能运维助手。构建微服务架构知识图谱，AI 通过依赖关系自动进行根因分析（RCA），快速定位故障源头。

### 功能特性

- **知识图谱**：使用 Neo4j 可视化微服务架构和依赖关系
- **智能问答**：基于大语言模型（GLM）的自然语言交互
- **根因分析**：通过依赖链进行 AI 驱动的故障追踪
- **可视化界面**：使用 D3.js 实现交互式图谱展示

### 技术栈

| 组件 | 技术选择 |
|------|----------|
| 图数据库 | Neo4j (Docker) |
| 大模型 | 智谱 GLM |
| 后端框架 | Python + FastAPI |
| 前端框架 | Vue 3 + D3.js |

### 项目结构

```
graphRAG/
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 配置管理
│   ├── routes/
│   │   ├── chat.py          # 对话接口
│   │   └── graph.py         # 图谱接口
│   ├── services/
│   │   ├── neo4j_service.py # Neo4j 查询封装
│   │   └── llm_service.py   # GLM 调用封装
│   ├── data/
│   │   └── init_graph.cypher # 初始化图谱脚本
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── App.vue
│   │   ├── components/
│   │   │   ├── ChatBox.vue
│   │   │   └── GraphView.vue
│   │   └── api/
│   └── package.json
│
├── .env.example
└── README.md
```

### 快速开始

#### 环境要求

- Docker（用于 Neo4j）
- Python 3.10+
- Node.js 18+

#### 1. 启动 Neo4j

```bash
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  neo4j:latest
```

#### 2. 后端配置

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows 使用: venv\Scripts\activate
pip install -r requirements.txt

# 复制并配置环境变量
cp ../.env.example ../.env
# 编辑 .env 填入你的凭证

# 初始化图谱数据
python -c "from services.neo4j_service import Neo4jService; Neo4jService().init_data()"

# 启动服务
uvicorn main:app --reload
```

#### 3. 前端配置

```bash
cd frontend
npm install
npm run dev
```

#### 4. 访问应用

- 前端界面: http://localhost:5173
- 后端 API: http://localhost:8000
- API 文档: http://localhost:8000/docs

### API 接口

| 接口 | 方法 | 功能 |
|------|------|------|
| `/api/chat` | POST | 主对话接口，接收问题返回分析结果 |
| `/api/graph` | GET | 获取完整图谱数据 |
| `/api/graph/subgraph` | POST | 获取推理相关的子图 |

### Demo 演示场景

**用户提问**：「电商平台突然访问变慢，帮我查一下可能是什么原因？」

**系统响应**：
1. **实体识别**：识别出"电商平台"是一个应用节点
2. **图检索**：查询依赖链：电商平台 → 订单服务 → MySQL 数据库
3. **关联分析**：发现 MySQL 数据库节点上关联了一个 Incident 节点："连接数超限"
4. **AI 回答**：「经排查，电商平台访问变慢的可能根因是：订单服务依赖的 MySQL 主库发生了连接数超限的故障（故障等级：P1）。建议立即检查数据库连接池配置。」

### 许可证

MIT
