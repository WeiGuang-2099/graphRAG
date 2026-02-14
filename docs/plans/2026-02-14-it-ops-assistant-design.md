# 企业 IT 智能运维助手 - 设计文档

## 1. 项目概述

### 1.1 场景痛点
企业系统架构复杂，服务依赖链条长。报警时，开发人员不知道是哪个底层服务故障，需要查文档、打电话确认。

### 1.2 解决方案
利用 GraphRAG 技术构建微服务架构知识图谱，AI 通过依赖关系自动进行根因分析（RCA），快速定位故障源头。

### 1.3 技术选型

| 组件 | 技术选择 | 说明 |
|------|----------|------|
| 图数据库 | Neo4j (Docker) | 成熟稳定，Cypher 查询语言 |
| 大模型 | 智谱 GLM | 国内直接可用，中文效果好 |
| 后端框架 | Python + FastAPI | GraphRAG 生态成熟 |
| 前端框架 | Vue 3 + D3.js | 图谱可视化效果好 |
| 数据来源 | 手工构建示例数据 | 快速可控，适合 Demo |

## 2. 系统架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────┐
│                        前端 (Vue3 + D3.js)                   │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │  对话界面   │  │  图谱可视化 │  │   推理链路展示      │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP API
           ┌───────────────┴───────────────┐
           ▼                               ▼
┌──────────────────────┐      ┌──────────────────────────────┐
│   FastAPI 后端       │      │      智谱 GLM API            │
│  ┌────────────────┐  │      │  (文本生成 / Cypher生成)    │
│  │  查询路由      │──┼──────▶                              │
│  │  推理链路组装  │  │      └──────────────────────────────┘
│  └────────────────┘  │
└──────────────────────┘
           │ Bolt Protocol
           ▼
┌──────────────────────────────┐
│      Neo4j (Docker)          │
│  ┌────────────────────────┐  │
│  │ 知识图谱 (微服务架构)  │  │
│  └────────────────────────┘  │
└──────────────────────────────┘
```

### 2.2 核心流程

1. 用户提问 → FastAPI 接收
2. 调用 GLM 识别实体 + 生成 Cypher 查询
3. 执行 Cypher 检索相关子图
4. GLM 基于图谱结果进行根因推理
5. 返回结果 + 推理路径给前端展示

## 3. 知识图谱数据模型

### 3.1 节点类型

| 节点 | 标签 | 属性 | 示例 |
|------|------|------|------|
| 应用 | `Application` | name, description | 电商平台、支付网关 |
| 微服务 | `Service` | name, version, status | 订单服务、认证服务 |
| 服务器 | `Server` | name, ip, cpu_usage, mem_usage | node-01, node-02 |
| 数据库 | `Database` | name, type, connections | MySQL-主库、Redis-集群 |
| 故障事件 | `Incident` | type, severity, timestamp, description | CPU飙升、连接数超限 |

### 3.2 关系类型

```
(Application)-[:DEPENDS_ON]->(Service)     # 应用依赖服务
(Service)-[:RUNS_ON]->(Server)             # 服务部署在服务器
(Service)-[:CONNECTS_TO]->(Database)       # 服务连接数据库
(Server)-[:HAS_INCIDENT]->(Incident)       # 服务器发生故障
(Database)-[:HAS_INCIDENT]->(Incident)     # 数据库发生故障
(Service)-[:CALLS]->(Service)              # 服务间调用（可选扩展）
```

### 3.3 示例图谱结构

```
电商平台 ──DEPENDS_ON──▶ 订单服务 ──RUNS_ON──▶ node-01
                            │
                         CONNECTS_TO
                            │
                            ▼
                        MySQL-主库 ──HAS_INCIDENT──▶ 连接数超限(P1)
```

## 4. API 接口设计

### 4.1 接口列表

| 接口 | 方法 | 功能 |
|------|------|------|
| `/api/chat` | POST | 主对话接口，接收问题，返回分析结果 |
| `/api/graph` | GET | 获取完整图谱数据，供 D3.js 渲染 |
| `/api/graph/subgraph` | POST | 获取推理相关的子图，用于高亮展示 |

### 4.2 对话接口详情

**请求**：
```json
{
  "question": "电商平台突然访问变慢，帮我查一下可能是什么原因？"
}
```

**响应**：
```json
{
  "answer": "经排查，电商平台访问变慢的可能根因是：订单服务依赖的 MySQL主库 发生了 连接数超限 的故障...",
  "reasoning_path": [
    {"step": 1, "action": "实体识别", "result": "识别出「电商平台」为应用节点"},
    {"step": 2, "action": "图检索", "result": "查询依赖链：电商平台 → 订单服务 → MySQL-主库"},
    {"step": 3, "action": "关联分析", "result": "发现 MySQL-主库 存在 P1 级故障：连接数超限"}
  ],
  "related_nodes": ["电商平台", "订单服务", "MySQL-主库", "连接数超限"],
  "incident_severity": "P1"
}
```

### 4.3 图谱数据接口详情

**响应**：
```json
{
  "nodes": [
    {"id": "1", "label": "Application", "name": "电商平台"},
    {"id": "2", "label": "Service", "name": "订单服务"}
  ],
  "edges": [
    {"source": "1", "target": "2", "type": "DEPENDS_ON"}
  ]
}
```

## 5. 技术栈与依赖

### 5.1 后端依赖 (Python)

```
fastapi          # Web 框架
uvicorn          # ASGI 服务器
neo4j            # Neo4j Python 驱动
zhipuai          # 智谱 GLM SDK
pydantic         # 数据校验
python-dotenv    # 环境变量管理
```

### 5.2 前端依赖

```
Vue 3            # 前端框架
Vite             # 构建工具
D3.js            # 图谱可视化
axios            # HTTP 请求
Element Plus     # UI 组件库（可选）
```

### 5.3 基础设施

```
Docker           # Neo4j 容器（已有）
Node.js 18+      # 前端构建
Python 3.10+     # 后端运行
```

## 6. 项目目录结构

```
it-ops-assistant/
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 配置管理（Neo4j/GLM 连接）
│   ├── routes/
│   │   ├── chat.py          # 对话接口
│   │   └── graph.py         # 图谱接口
│   ├── services/
│   │   ├── neo4j_service.py # Neo4j 查询封装
│   │   └── llm_service.py   # GLM 调用封装
│   ├── data/
│   │   └── init_graph.cypher # 初始化图谱数据的 Cypher 脚本
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── App.vue          # 主页面
│   │   ├── components/
│   │   │   ├── ChatBox.vue      # 对话框组件
│   │   │   ├── GraphView.vue    # D3.js 图谱可视化
│   │   │   └── ReasoningPath.vue # 推理链路展示
│   │   ├── api/
│   │   │   └── index.js     # API 请求封装
│   │   └── main.js
│   ├── package.json
│   └── vite.config.js
│
├── .env.example             # 环境变量模板
└── README.md
```

## 7. Demo 演示场景

用户提问："电商平台突然访问变慢，帮我查一下可能是什么原因？"

系统响应：
1. **实体识别**：识别出"电商平台"是一个应用节点
2. **图检索**：查询 电商平台 -[:DEPENDS_ON]-> 订单服务 -[:CONNECTS_TO]-> MySQL数据库
3. **关联分析**：发现 MySQL 数据库节点上关联了一个 Incident 节点："连接数超过阈值"
4. **AI 回答**："经排查，电商平台访问变慢的可能根因是：订单服务依赖的 MySQL主库 发生了 连接数超限 的故障（故障等级：P1）。建议立即检查数据库连接池配置。"
