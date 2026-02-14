# 企业 IT 智能运维助手 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个基于 GraphRAG 的 IT 运维根因分析系统，能通过知识图谱自动定位故障源头。

**Architecture:** 前端 Vue3 + D3.js 可视化图谱，后端 FastAPI 调用智谱 GLM 进行实体识别和 Cypher 生成，Neo4j 存储微服务架构知识图谱。

**Tech Stack:** Python 3.10+ / FastAPI / Neo4j / 智谱 GLM / Vue 3 / D3.js / Vite

---

## Phase 1: 后端基础设施

### Task 1: 创建后端项目结构

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/config.py`
- Create: `backend/main.py`
- Create: `.env.example`

**Step 1: 创建 backend 目录和 requirements.txt**

```bash
mkdir -p backend/routes backend/services backend/data
```

**Step 2: 创建 requirements.txt**

```text
fastapi==0.109.0
uvicorn[standard]==0.27.0
neo4j==5.17.0
zhipuai==2.0.1
pydantic==2.5.3
python-dotenv==1.0.0
```

**Step 3: 创建虚拟环境并安装依赖**

```bash
cd backend
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
pip install -r requirements.txt
```

**Step 4: 创建配置文件 config.py**

```python
# backend/config.py
import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # Neo4j 配置
    NEO4J_URI: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER: str = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "password")

    # 智谱 GLM 配置
    ZHIPU_API_KEY: str = os.getenv("ZHIPU_API_KEY", "")
    ZHIPU_MODEL: str = os.getenv("ZHIPU_MODEL", "glm-4")

settings = Settings()
```

**Step 5: 创建 FastAPI 入口 main.py**

```python
# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="IT 智能运维助手",
    description="基于 GraphRAG 的根因分析系统",
    version="1.0.0"
)

# CORS 配置，允许前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "IT 智能运维助手 API", "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy"}
```

**Step 6: 创建 .env.example 模板**

```env
# .env.example
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_neo4j_password

ZHIPU_API_KEY=your_zhipu_api_key
ZHIPU_MODEL=glm-4
```

**Step 7: 测试后端启动**

```bash
cd backend
uvicorn main:app --reload --port 8000
```

访问 http://localhost:8000/docs 验证 API 文档页面可访问。

**Step 8: 提交**

```bash
git add backend/ .env.example
git commit -m "feat: 初始化后端项目结构"
```

---

### Task 2: 实现 Neo4j 服务层

**Files:**
- Create: `backend/services/neo4j_service.py`
- Create: `backend/services/__init__.py`

**Step 1: 创建 services 目录初始化文件**

```python
# backend/services/__init__.py
from .neo4j_service import Neo4jService
```

**Step 2: 编写 Neo4j 服务基础连接测试**

创建测试文件（手动验证）：

```python
# 测试代码 - 在 Python 交互式环境中运行
from neo4j import GraphDatabase
from config import settings

driver = GraphDatabase.driver(
    settings.NEO4J_URI,
    auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
)
with driver.session() as session:
    result = session.run("RETURN 1 as test")
    print(result.single()["test"])  # 应输出 1
driver.close()
```

**Step 3: 实现 Neo4j 服务类**

```python
# backend/services/neo4j_service.py
from neo4j import GraphDatabase
from typing import List, Dict, Any, Optional
from config import settings


class Neo4jService:
    """Neo4j 数据库服务封装"""

    def __init__(self):
        self.driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )

    def close(self):
        """关闭数据库连接"""
        self.driver.close()

    def _execute_query(self, query: str, parameters: dict = None) -> List[Dict]:
        """执行 Cypher 查询并返回结果"""
        with self.driver.session() as session:
            result = session.run(query, parameters or {})
            return [record.data() for record in result]

    def get_all_nodes_and_edges(self) -> Dict[str, Any]:
        """获取完整的图谱数据（节点和边）"""
        nodes_query = """
        MATCH (n)
        RETURN id(n) as id, labels(n)[0] as label, n.name as name, n as properties
        """
        edges_query = """
        MATCH (a)-[r]->(b)
        RETURN id(a) as source, id(b) as target, type(r) as type
        """

        nodes = self._execute_query(nodes_query)
        edges = self._execute_query(edges_query)

        # 格式化节点数据
        formatted_nodes = []
        for node in nodes:
            props = node.get("properties", {})
            # 移除 name 字段避免重复
            if "name" in props:
                del props["name"]
            formatted_nodes.append({
                "id": str(node["id"]),
                "label": node["label"],
                "name": node["name"],
                "properties": props
            })

        # 格式化边数据
        formatted_edges = [
            {
                "source": str(edge["source"]),
                "target": str(edge["target"]),
                "type": edge["type"]
            }
            for edge in edges
        ]

        return {"nodes": formatted_nodes, "edges": formatted_edges}

    def get_subgraph_by_node_ids(self, node_ids: List[str]) -> Dict[str, Any]:
        """根据节点 ID 列表获取子图"""
        query = """
        MATCH (n)
        WHERE id(n) IN $ids
        OPTIONAL MATCH (n)-[r]-(m)
        WHERE id(m) IN $ids
        RETURN DISTINCT
            id(n) as source_id,
            labels(n)[0] as source_label,
            n.name as source_name,
            id(m) as target_id,
            labels(m)[0] as target_label,
            m.name as target_name,
            type(r) as rel_type
        """
        result = self._execute_query(query, {"ids": [int(id) for id in node_ids]})

        nodes = {}
        edges = []

        for row in result:
            # 添加源节点
            if row["source_id"] is not None:
                nodes[str(row["source_id"])] = {
                    "id": str(row["source_id"]),
                    "label": row["source_label"],
                    "name": row["source_name"]
                }
            # 添加目标节点
            if row["target_id"] is not None:
                nodes[str(row["target_id"])] = {
                    "id": str(row["target_id"]),
                    "label": row["target_label"],
                    "name": row["target_name"]
                }
                # 添加边
                edges.append({
                    "source": str(row["source_id"]),
                    "target": str(row["target_id"]),
                    "type": row["rel_type"]
                })

        return {"nodes": list(nodes.values()), "edges": edges}

    def find_application_dependencies(self, app_name: str) -> List[Dict]:
        """查找应用及其依赖链"""
        query = """
        MATCH path = (a:Application {name: $app_name})-[:DEPENDS_ON*1..3]->(end)
        RETURN
            [node in nodes(path) | {name: node.name, label: labels(node)[0]}] as nodes,
            [rel in relationships(path) | type(rel)] as relationships
        """
        return self._execute_query(query, {"app_name": app_name})

    def find_incidents_in_dependency_chain(self, app_name: str) -> List[Dict]:
        """查找应用依赖链中的所有故障"""
        query = """
        MATCH (a:Application {name: $app_name})-[:DEPENDS_ON*1..3]->(service:Service)
        OPTIONAL MATCH (service)-[:CONNECTS_TO]->(db:Database)
        OPTIONAL MATCH (service)-[:RUNS_ON]->(server:Server)
        OPTIONAL MATCH (db)-[:HAS_INCIDENT]->(db_incident:Incident)
        OPTIONAL MATCH (server)-[:HAS_INCIDENT]->(server_incident:Incident)
        RETURN DISTINCT
            service.name as service_name,
            db.name as database_name,
            server.name as server_name,
            COALESCE(db_incident, server_incident) as incident
        """
        return self._execute_query(query, {"app_name": app_name})

    def search_nodes_by_name(self, name: str, limit: int = 10) -> List[Dict]:
        """模糊搜索节点"""
        query = """
        MATCH (n)
        WHERE n.name CONTAINS $name
        RETURN id(n) as id, labels(n)[0] as label, n.name as name
        LIMIT $limit
        """
        return self._execute_query(query, {"name": name, "limit": limit})


# 全局实例
neo4j_service = Neo4jService()
```

**Step 4: 验证 Neo4j 服务**

启动后端服务，确保没有导入错误：

```bash
cd backend
uvicorn main:app --reload
```

**Step 5: 提交**

```bash
git add backend/services/
git commit -m "feat: 实现 Neo4j 服务层"
```

---

### Task 3: 实现 LLM 服务层（智谱 GLM）

**Files:**
- Create: `backend/services/llm_service.py`

**Step 1: 实现 LLM 服务类**

```python
# backend/services/llm_service.py
from zhipuai import ZhipuAI
from typing import List, Dict, Any
import json
from config import settings


class LLMService:
    """智谱 GLM 大模型服务封装"""

    def __init__(self):
        self.client = ZhipuAI(api_key=settings.ZHIPU_API_KEY)
        self.model = settings.ZHIPU_MODEL

    def chat(self, messages: List[Dict], temperature: float = 0.7) -> str:
        """通用对话接口"""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature
        )
        return response.choices[0].message.content

    def extract_entities(self, question: str) -> Dict[str, Any]:
        """从问题中提取实体"""
        prompt = f"""你是一个IT运维专家。请从用户问题中提取关键实体。

用户问题：{question}

请识别问题中提到的应用、服务、数据库或服务器名称。
以JSON格式返回，格式如下：
{{"entities": ["实体1", "实体2"], "entity_types": {{"实体1": "类型", "实体2": "类型"}}}}

实体类型包括：Application, Service, Database, Server, Incident

只返回JSON，不要其他解释。"""

        response = self.chat([{"role": "user", "content": prompt}])
        try:
            # 尝试解析 JSON
            return json.loads(response)
        except json.JSONDecodeError:
            # 如果解析失败，尝试提取 JSON 部分
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return {"entities": [], "entity_types": {}}

    def generate_cypher(self, question: str, entity_info: Dict) -> str:
        """根据问题和实体信息生成 Cypher 查询"""
        schema_prompt = """图数据库 Schema:
节点类型：
- Application (应用): name, description
- Service (微服务): name, version, status
- Server (服务器): name, ip, cpu_usage, mem_usage
- Database (数据库): name, type, connections
- Incident (故障事件): type, severity, timestamp, description

关系类型：
- (Application)-[:DEPENDS_ON]->(Service)
- (Service)-[:RUNS_ON]->(Server)
- (Service)-[:CONNECTS_TO]->(Database)
- (Server)-[:HAS_INCIDENT]->(Incident)
- (Database)-[:HAS_INCIDENT]->(Incident)
"""

        prompt = f"""{schema_prompt}

用户问题：{question}
识别到的实体：{entity_info}

请生成一个 Cypher 查询来回答用户的问题。只返回 Cypher 语句，不要其他解释。
查询应该返回相关的节点和关系信息，以便进行根因分析。"""

        response = self.chat([{"role": "user", "content": prompt}], temperature=0.3)
        # 清理响应，提取 Cypher 语句
        cypher = response.strip()
        if cypher.startswith("```"):
            cypher = cypher.split("\n", 1)[1]
        if cypher.endswith("```"):
            cypher = cypher.rsplit("```", 1)[0]
        return cypher.strip()

    def analyze_root_cause(self, question: str, graph_data: List[Dict]) -> Dict[str, Any]:
        """基于图谱数据进行根因分析"""
        prompt = f"""你是一个资深IT运维专家，负责进行故障根因分析。

用户问题：{question}

从知识图谱中检索到的相关数据：
{json.dumps(graph_data, ensure_ascii=False, indent=2)}

请分析这些数据，找出可能的故障根因，并提供：
1. 问题总结
2. 根因分析过程
3. 推理步骤（每一步做了什么）
4. 相关节点列表
5. 故障严重程度（如果有故障）

以JSON格式返回：
{{
    "answer": "问题总结和回答",
    "reasoning_path": [
        {{"step": 1, "action": "动作描述", "result": "结果描述"}},
        ...
    ],
    "related_nodes": ["节点1", "节点2"],
    "incident_severity": "P1/P2/P3 或 null"
}}"""

        response = self.chat([{"role": "user", "content": prompt}], temperature=0.5)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return {
                "answer": response,
                "reasoning_path": [],
                "related_nodes": [],
                "incident_severity": None
            }


# 全局实例
llm_service = LLMService()
```

**Step 2: 更新 services/__init__.py**

```python
# backend/services/__init__.py
from .neo4j_service import Neo4jService, neo4j_service
from .llm_service import LLMService, llm_service
```

**Step 3: 提交**

```bash
git add backend/services/
git commit -m "feat: 实现智谱 GLM 服务层"
```

---

### Task 4: 实现 API 路由层

**Files:**
- Create: `backend/routes/graph.py`
- Create: `backend/routes/chat.py`
- Create: `backend/routes/__init__.py`

**Step 1: 创建 routes 目录初始化文件**

```python
# backend/routes/__init__.py
from .graph import router as graph_router
from .chat import router as chat_router
```

**Step 2: 实现图谱路由 graph.py**

```python
# backend/routes/graph.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from services import neo4j_service

router = APIRouter(prefix="/api/graph", tags=["图谱"])


class SubgraphRequest(BaseModel):
    node_ids: List[str]


@router.get("")
async def get_full_graph():
    """获取完整图谱数据"""
    try:
        data = neo4j_service.get_all_nodes_and_edges()
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/subgraph")
async def get_subgraph(request: SubgraphRequest):
    """获取指定节点的子图"""
    try:
        data = neo4j_service.get_subgraph_by_node_ids(request.node_ids)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

**Step 3: 实现对话路由 chat.py**

```python
# backend/routes/chat.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from services import neo4j_service, llm_service

router = APIRouter(prefix="/api/chat", tags=["对话"])


class ChatRequest(BaseModel):
    question: str


class ReasoningStep(BaseModel):
    step: int
    action: str
    result: str


class ChatResponse(BaseModel):
    answer: str
    reasoning_path: List[ReasoningStep]
    related_nodes: List[str]
    incident_severity: Optional[str] = None


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """主对话接口 - 根因分析"""
    try:
        # Step 1: 实体识别
        entity_info = llm_service.extract_entities(request.question)

        reasoning_path = []

        # 记录实体识别步骤
        entities_str = ", ".join(entity_info.get("entities", []))
        reasoning_path.append({
            "step": 1,
            "action": "实体识别",
            "result": f"识别出实体：{entities_str}" if entities_str else "未识别到明确实体"
        })

        # Step 2: 图检索
        graph_data = []
        related_nodes = []

        for entity in entity_info.get("entities", []):
            entity_type = entity_info.get("entity_types", {}).get(entity, "")

            if entity_type == "Application":
                # 查找应用依赖和故障
                incidents = neo4j_service.find_incidents_in_dependency_chain(entity)
                if incidents:
                    graph_data.extend(incidents)
                    for item in incidents:
                        if item.get("service_name"):
                            related_nodes.append(item["service_name"])
                        if item.get("database_name"):
                            related_nodes.append(item["database_name"])
                        if item.get("server_name"):
                            related_nodes.append(item["server_name"])
                        if item.get("incident"):
                            related_nodes.append(item["incident"].get("type", "未知故障"))

            # 模糊搜索节点
            search_results = neo4j_service.search_nodes_by_name(entity)
            if search_results:
                related_nodes.extend([r["name"] for r in search_results])

        related_nodes = list(set(related_nodes))  # 去重

        reasoning_path.append({
            "step": 2,
            "action": "图检索",
            "result": f"查询到 {len(related_nodes)} 个相关节点" if related_nodes else "未找到相关节点"
        })

        # Step 3: 根因分析
        if graph_data:
            analysis = llm_service.analyze_root_cause(request.question, graph_data)

            # 合并推理路径
            for i, step in enumerate(analysis.get("reasoning_path", []), start=3):
                reasoning_path.append({
                    "step": i,
                    "action": step.get("action", ""),
                    "result": step.get("result", "")
                })

            return ChatResponse(
                answer=analysis.get("answer", ""),
                reasoning_path=reasoning_path,
                related_nodes=list(set(related_nodes + analysis.get("related_nodes", []))),
                incident_severity=analysis.get("incident_severity")
            )
        else:
            # 没有找到相关数据
            reasoning_path.append({
                "step": 3,
                "action": "关联分析",
                "result": "未在知识图谱中找到相关故障信息"
            })

            return ChatResponse(
                answer="抱歉，我在知识图谱中没有找到与您问题相关的系统架构或故障信息。请确认系统名称是否正确，或联系管理员补充图谱数据。",
                reasoning_path=reasoning_path,
                related_nodes=related_nodes,
                incident_severity=None
            )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

**Step 4: 更新 main.py 注册路由**

```python
# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes import graph_router, chat_router

app = FastAPI(
    title="IT 智能运维助手",
    description="基于 GraphRAG 的根因分析系统",
    version="1.0.0"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(graph_router)
app.include_router(chat_router)


@app.get("/")
async def root():
    return {"message": "IT 智能运维助手 API", "status": "running"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
```

**Step 5: 测试 API**

```bash
cd backend
uvicorn main:app --reload
```

访问 http://localhost:8000/docs 查看所有 API。

**Step 6: 提交**

```bash
git add backend/
git commit -m "feat: 实现 API 路由层"
```

---

### Task 5: 创建知识图谱初始化脚本

**Files:**
- Create: `backend/data/init_graph.cypher`

**Step 1: 编写 Cypher 初始化脚本**

```cypher
// backend/data/init_graph.cypher
// 清除现有数据（谨慎使用）
MATCH (n) DETACH DELETE n;

// ==================== 创建节点 ====================

// 创建应用
CREATE (app1:Application {name: '电商平台', description: '公司核心电商业务系统'});
CREATE (app2:Application {name: '支付网关', description: '统一支付处理平台'});
CREATE (app3:Application {name: '用户中心', description: '用户账号管理系统'});

// 创建微服务
CREATE (svc1:Service {name: '订单服务', version: '2.1.0', status: 'running'});
CREATE (svc2:Service {name: '认证服务', version: '1.5.0', status: 'running'});
CREATE (svc3:Service {name: '库存服务', version: '3.0.0', status: 'running'});
CREATE (svc4:Service {name: '支付服务', version: '2.0.0', status: 'degraded'});
CREATE (svc5:Service {name: '通知服务', version: '1.2.0', status: 'running'});

// 创建服务器
CREATE (srv1:Server {name: 'node-01', ip: '192.168.1.101', cpu_usage: 45, mem_usage: 60});
CREATE (srv2:Server {name: 'node-02', ip: '192.168.1.102', cpu_usage: 92, mem_usage: 85});
CREATE (srv3:Server {name: 'node-03', ip: '192.168.1.103', cpu_usage: 30, mem_usage: 40});

// 创建数据库
CREATE (db1:Database {name: 'MySQL-主库', type: 'MySQL', connections: 480});
CREATE (db2:Database {name: 'Redis-集群', type: 'Redis', connections: 1200});
CREATE (db3:Database {name: 'MongoDB-日志库', type: 'MongoDB', connections: 50});

// 创建故障事件
CREATE (inc1:Incident {
    type: '连接数超限',
    severity: 'P1',
    timestamp: '2026-02-14T10:30:00Z',
    description: 'MySQL连接数达到480，已接近500上限，可能导致连接等待'
});
CREATE (inc2:Incident {
    type: 'CPU飙升',
    severity: 'P2',
    timestamp: '2026-02-14T10:25:00Z',
    description: 'node-02 CPU使用率达到92%，影响支付服务性能'
});
CREATE (inc3:Incident {
    type: '内存泄漏',
    severity: 'P3',
    timestamp: '2026-02-14T09:00:00Z',
    description: '通知服务存在轻微内存泄漏，需关注'
});

// ==================== 创建关系 ====================

// 应用依赖服务
CREATE (app1)-[:DEPENDS_ON]->(svc1);  // 电商平台 -> 订单服务
CREATE (app1)-[:DEPENDS_ON]->(svc3);  // 电商平台 -> 库存服务
CREATE (app1)-[:DEPENDS_ON]->(svc2);  // 电商平台 -> 认证服务
CREATE (app2)-[:DEPENDS_ON]->(svc4);  // 支付网关 -> 支付服务
CREATE (app2)-[:DEPENDS_ON]->(svc2);  // 支付网关 -> 认证服务
CREATE (app3)-[:DEPENDS_ON]->(svc2);  // 用户中心 -> 认证服务

// 服务部署在服务器
CREATE (svc1)-[:RUNS_ON]->(srv1);  // 订单服务 -> node-01
CREATE (svc2)-[:RUNS_ON]->(srv1);  // 认证服务 -> node-01
CREATE (svc3)-[:RUNS_ON]->(srv3);  // 库存服务 -> node-03
CREATE (svc4)-[:RUNS_ON]->(srv2);  // 支付服务 -> node-02
CREATE (svc5)-[:RUNS_ON]->(srv2);  // 通知服务 -> node-02

// 服务连接数据库
CREATE (svc1)-[:CONNECTS_TO]->(db1);  // 订单服务 -> MySQL-主库
CREATE (svc2)-[:CONNECTS_TO]->(db1);  // 认证服务 -> MySQL-主库
CREATE (svc2)-[:CONNECTS_TO]->(db2);  // 认证服务 -> Redis-集群
CREATE (svc3)-[:CONNECTS_TO]->(db1);  // 库存服务 -> MySQL-主库
CREATE (svc4)-[:CONNECTS_TO]->(db2);  // 支付服务 -> Redis-集群
CREATE (svc5)-[:CONNECTS_TO]->(db3);  // 通知服务 -> MongoDB-日志库

// 数据库故障
CREATE (db1)-[:HAS_INCIDENT]->(inc1);  // MySQL-主库 -> 连接数超限

// 服务器故障
CREATE (srv2)-[:HAS_INCIDENT]->(inc2);  // node-02 -> CPU飙升

// 服务故障（可选，直接关联到服务）
CREATE (svc5)-[:HAS_INCIDENT]->(inc3);  // 通知服务 -> 内存泄漏

// 服务间调用关系
CREATE (svc1)-[:CALLS]->(svc3);  // 订单服务调用库存服务
CREATE (svc1)-[:CALLS]->(svc4);  // 订单服务调用支付服务
CREATE (svc4)-[:CALLS]->(svc2);  // 支付服务调用认证服务
```

**Step 2: 在 Neo4j Browser 中执行脚本**

1. 打开 Neo4j Browser（通常是 http://localhost:7474）
2. 复制 `init_graph.cypher` 内容
3. 粘贴并执行

或者在命令行中执行：

```bash
# 假设 Neo4j 在 Docker 中运行
docker exec -i <neo4j-container-name> cypher-shell -u neo4j -p password < backend/data/init_graph.cypher
```

**Step 3: 验证数据**

在 Neo4j Browser 中执行：

```cypher
// 查看所有节点
MATCH (n) RETURN n;

// 查看故障链路
MATCH (a:Application)-[:DEPENDS_ON]->(s:Service)-[:CONNECTS_TO]->(d:Database)-[:HAS_INCIDENT]->(i:Incident)
RETURN a.name, s.name, d.name, i.type, i.severity;
```

**Step 4: 提交**

```bash
git add backend/data/
git commit -m "feat: 添加知识图谱初始化数据"
```

---

## Phase 2: 前端开发

### Task 6: 创建前端项目

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.js`
- Create: `frontend/index.html`
- Create: `frontend/src/main.js`
- Create: `frontend/src/App.vue`

**Step 1: 使用 Vite 创建 Vue 3 项目**

```bash
npm create vite@latest frontend -- --template vue
cd frontend
npm install
```

**Step 2: 安装额外依赖**

```bash
npm install d3 axios
```

**Step 3: 更新 vite.config.js 配置代理**

```javascript
// frontend/vite.config.js
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})
```

**Step 4: 提交**

```bash
git add frontend/
git commit -m "feat: 初始化前端 Vue3 项目"
```

---

### Task 7: 实现 API 请求封装

**Files:**
- Create: `frontend/src/api/index.js`

**Step 1: 创建 API 模块**

```javascript
// frontend/src/api/index.js
import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 获取完整图谱
export const getGraph = () => api.get('/graph')

// 获取子图
export const getSubgraph = (nodeIds) => api.post('/graph/subgraph', { node_ids: nodeIds })

// 发送对话消息
export const chat = (question) => api.post('/chat', { question })

export default api
```

**Step 2: 提交**

```bash
git add frontend/src/api/
git commit -m "feat: 实现 API 请求封装"
```

---

### Task 8: 实现图谱可视化组件

**Files:**
- Create: `frontend/src/components/GraphView.vue`

**Step 1: 创建 GraphView 组件**

```vue
<!-- frontend/src/components/GraphView.vue -->
<template>
  <div class="graph-container">
    <svg ref="svg" class="graph-svg"></svg>
    <div v-if="loading" class="loading">加载中...</div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import * as d3 from 'd3'
import { getGraph } from '../api'

const props = defineProps({
  highlightNodes: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['nodeClick'])

const svg = ref(null)
const loading = ref(true)
const graphData = ref({ nodes: [], edges: [] })

// 节点颜色映射
const nodeColors = {
  Application: '#4CAF50',
  Service: '#2196F3',
  Server: '#FF9800',
  Database: '#9C27B0',
  Incident: '#F44336'
}

// 节点图标映射
const nodeIcons = {
  Application: '📱',
  Service: '⚙️',
  Server: '🖥️',
  Database: '🗄️',
  Incident: '⚠️'
}

const renderGraph = () => {
  if (!svg.value || graphData.value.nodes.length === 0) return

  const width = svg.value.clientWidth
  const height = svg.value.clientHeight

  // 清除旧内容
  d3.select(svg.value).selectAll('*').remove()

  const g = d3.select(svg.value)
    .append('g')

  // 缩放功能
  const zoom = d3.zoom()
    .scaleExtent([0.1, 4])
    .on('zoom', (event) => {
      g.attr('transform', event.transform)
    })

  d3.select(svg.value).call(zoom)

  // 创建箭头标记
  g.append('defs').selectAll('marker')
    .data(['arrow'])
    .enter().append('marker')
    .attr('id', 'arrow')
    .attr('viewBox', '0 -5 10 10')
    .attr('refX', 20)
    .attr('refY', 0)
    .attr('markerWidth', 6)
    .attr('markerHeight', 6)
    .attr('orient', 'auto')
    .append('path')
    .attr('d', 'M0,-5L10,0L0,5')
    .attr('fill', '#999')

  // 力导向模拟
  const simulation = d3.forceSimulation(graphData.value.nodes)
    .force('link', d3.forceLink(graphData.value.edges).id(d => d.id).distance(150))
    .force('charge', d3.forceManyBody().strength(-500))
    .force('center', d3.forceCenter(width / 2, height / 2))
    .force('collision', d3.forceCollide().radius(40))

  // 绘制边
  const link = g.append('g')
    .selectAll('line')
    .data(graphData.value.edges)
    .enter().append('line')
    .attr('stroke', '#999')
    .attr('stroke-opacity', 0.6)
    .attr('stroke-width', 2)
    .attr('marker-end', 'url(#arrow)')

  // 边标签
  const linkLabel = g.append('g')
    .selectAll('text')
    .data(graphData.value.edges)
    .enter().append('text')
    .attr('font-size', 10)
    .attr('fill', '#666')
    .attr('text-anchor', 'middle')
    .text(d => d.type)

  // 绘制节点
  const node = g.append('g')
    .selectAll('g')
    .data(graphData.value.nodes)
    .enter().append('g')
    .attr('cursor', 'pointer')
    .call(d3.drag()
      .on('start', dragstarted)
      .on('drag', dragged)
      .on('end', dragended))
    .on('click', (event, d) => {
      emit('nodeClick', d)
    })

  // 节点圆形
  node.append('circle')
    .attr('r', 25)
    .attr('fill', d => nodeColors[d.label] || '#ccc')
    .attr('stroke', d => props.highlightNodes.includes(d.name) ? '#fff' : 'none')
    .attr('stroke-width', d => props.highlightNodes.includes(d.name) ? 4 : 0)
    .attr('class', d => props.highlightNodes.includes(d.name) ? 'highlighted' : '')

  // 节点图标
  node.append('text')
    .attr('text-anchor', 'middle')
    .attr('dy', '-0.2em')
    .attr('font-size', '16px')
    .text(d => nodeIcons[d.label] || '📦')

  // 节点名称
  node.append('text')
    .attr('text-anchor', 'middle')
    .attr('dy', '2.5em')
    .attr('font-size', '12px')
    .attr('fill', '#333')
    .text(d => d.name)

  // 更新位置
  simulation.on('tick', () => {
    link
      .attr('x1', d => d.source.x)
      .attr('y1', d => d.source.y)
      .attr('x2', d => d.target.x)
      .attr('y2', d => d.target.y)

    linkLabel
      .attr('x', d => (d.source.x + d.target.x) / 2)
      .attr('y', d => (d.source.y + d.target.y) / 2)

    node.attr('transform', d => `translate(${d.x},${d.y})`)
  })

  // 拖拽函数
  function dragstarted(event, d) {
    if (!event.active) simulation.alphaTarget(0.3).restart()
    d.fx = d.x
    d.fy = d.y
  }

  function dragged(event, d) {
    d.fx = event.x
    d.fy = event.y
  }

  function dragended(event, d) {
    if (!event.active) simulation.alphaTarget(0)
    d.fx = null
    d.fy = null
  }
}

const fetchGraph = async () => {
  loading.value = true
  try {
    const response = await getGraph()
    graphData.value = response.data
    renderGraph()
  } catch (error) {
    console.error('获取图谱失败:', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchGraph()
})

watch(() => props.highlightNodes, () => {
  renderGraph()
}, { deep: true })

defineExpose({
  refresh: fetchGraph
})
</script>

<style scoped>
.graph-container {
  width: 100%;
  height: 100%;
  position: relative;
  background: #f5f5f5;
  border-radius: 8px;
  overflow: hidden;
}

.graph-svg {
  width: 100%;
  height: 100%;
}

.loading {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  color: #666;
}

.highlighted {
  filter: drop-shadow(0 0 8px rgba(255, 255, 255, 0.8));
  animation: pulse 1.5s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}
</style>
```

**Step 2: 提交**

```bash
git add frontend/src/components/GraphView.vue
git commit -m "feat: 实现图谱可视化组件"
```

---

### Task 9: 实现对话组件

**Files:**
- Create: `frontend/src/components/ChatBox.vue`

**Step 1: 创建 ChatBox 组件**

```vue
<!-- frontend/src/components/ChatBox.vue -->
<template>
  <div class="chat-container">
    <div class="chat-messages" ref="messagesContainer">
      <div
        v-for="(msg, index) in messages"
        :key="index"
        :class="['message', msg.role]"
      >
        <div class="message-content">
          <div v-if="msg.role === 'assistant'" class="assistant-header">
            <span class="bot-icon">🤖</span>
            <span class="bot-name">IT 运维助手</span>
          </div>
          <div class="text">{{ msg.content }}</div>

          <!-- 推理路径展示 -->
          <div v-if="msg.reasoningPath && msg.reasoningPath.length > 0" class="reasoning-path">
            <div class="reasoning-title">🔍 推理过程：</div>
            <div
              v-for="step in msg.reasoningPath"
              :key="step.step"
              class="reasoning-step"
            >
              <span class="step-number">{{ step.step }}</span>
              <span class="step-action">{{ step.action }}</span>
              <span class="step-result">{{ step.result }}</span>
            </div>
          </div>

          <!-- 故障等级标签 -->
          <div v-if="msg.severity" class="severity-tag" :class="msg.severity.toLowerCase()">
            故障等级: {{ msg.severity }}
          </div>
        </div>
      </div>
      <div v-if="loading" class="message assistant">
        <div class="message-content loading">
          <span class="typing-indicator">正在分析中</span>
        </div>
      </div>
    </div>

    <div class="chat-input">
      <input
        v-model="inputText"
        @keyup.enter="sendMessage"
        placeholder="输入问题，如：电商平台突然访问变慢，帮我查一下可能是什么原因？"
        :disabled="loading"
      />
      <button @click="sendMessage" :disabled="loading || !inputText.trim()">
        发送
      </button>
    </div>

    <div class="quick-questions">
      <span>快捷问题：</span>
      <button
        v-for="q in quickQuestions"
        :key="q"
        @click="askQuestion(q)"
        class="quick-btn"
      >
        {{ q }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import { chat } from '../api'

const emit = defineEmits(['analysisComplete'])

const messages = ref([])
const inputText = ref('')
const loading = ref(false)
const messagesContainer = ref(null)

const quickQuestions = [
  '电商平台访问变慢',
  '支付网关有什么问题',
  '检查所有P1故障'
]

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const sendMessage = async () => {
  const question = inputText.value.trim()
  if (!question || loading.value) return

  // 添加用户消息
  messages.value.push({
    role: 'user',
    content: question
  })
  inputText.value = ''
  scrollToBottom()

  loading.value = true

  try {
    const response = await chat(question)
    const data = response.data

    // 添加助手回复
    messages.value.push({
      role: 'assistant',
      content: data.answer,
      reasoningPath: data.reasoning_path,
      severity: data.incident_severity
    })

    // 触发分析完成事件，传递相关节点
    emit('analysisComplete', {
      relatedNodes: data.related_nodes,
      severity: data.incident_severity
    })

  } catch (error) {
    messages.value.push({
      role: 'assistant',
      content: '抱歉，分析过程中出现错误：' + error.message
    })
  } finally {
    loading.value = false
    scrollToBottom()
  }
}

const askQuestion = (question) => {
  inputText.value = question
  sendMessage()
}

defineExpose({
  clearMessages: () => {
    messages.value = []
  }
})
</script>

<style scoped>
.chat-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}

.message {
  margin-bottom: 16px;
}

.message.user {
  text-align: right;
}

.message.user .message-content {
  background: #e3f2fd;
  display: inline-block;
  text-align: left;
}

.message.assistant .message-content {
  background: #f5f5f5;
  max-width: 100%;
}

.message-content {
  padding: 12px 16px;
  border-radius: 12px;
  word-wrap: break-word;
}

.assistant-header {
  display: flex;
  align-items: center;
  margin-bottom: 8px;
  padding-bottom: 8px;
  border-bottom: 1px solid #e0e0e0;
}

.bot-icon {
  font-size: 20px;
  margin-right: 8px;
}

.bot-name {
  font-weight: bold;
  color: #1976d2;
}

.text {
  line-height: 1.6;
  white-space: pre-wrap;
}

.reasoning-path {
  margin-top: 12px;
  padding: 12px;
  background: #fff;
  border-radius: 8px;
  border-left: 3px solid #1976d2;
}

.reasoning-title {
  font-weight: bold;
  margin-bottom: 8px;
  color: #1976d2;
}

.reasoning-step {
  display: flex;
  align-items: flex-start;
  margin-bottom: 8px;
  font-size: 13px;
}

.step-number {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  background: #1976d2;
  color: #fff;
  border-radius: 50%;
  font-size: 12px;
  margin-right: 8px;
  flex-shrink: 0;
}

.step-action {
  font-weight: bold;
  margin-right: 8px;
  min-width: 60px;
}

.step-result {
  color: #666;
}

.severity-tag {
  display: inline-block;
  margin-top: 12px;
  padding: 4px 12px;
  border-radius: 16px;
  font-size: 12px;
  font-weight: bold;
}

.severity-tag.p1 {
  background: #ffebee;
  color: #c62828;
}

.severity-tag.p2 {
  background: #fff3e0;
  color: #e65100;
}

.severity-tag.p3 {
  background: #fff8e1;
  color: #f57f17;
}

.chat-input {
  display: flex;
  padding: 16px;
  border-top: 1px solid #e0e0e0;
  gap: 8px;
}

.chat-input input {
  flex: 1;
  padding: 12px 16px;
  border: 1px solid #e0e0e0;
  border-radius: 24px;
  font-size: 14px;
  outline: none;
}

.chat-input input:focus {
  border-color: #1976d2;
}

.chat-input button {
  padding: 12px 24px;
  background: #1976d2;
  color: #fff;
  border: none;
  border-radius: 24px;
  cursor: pointer;
  font-size: 14px;
}

.chat-input button:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.quick-questions {
  padding: 8px 16px;
  border-top: 1px solid #e0e0e0;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.quick-questions span {
  font-size: 12px;
  color: #999;
}

.quick-btn {
  padding: 4px 12px;
  background: #f5f5f5;
  border: 1px solid #e0e0e0;
  border-radius: 16px;
  font-size: 12px;
  cursor: pointer;
}

.quick-btn:hover {
  background: #e3f2fd;
  border-color: #1976d2;
}

.loading .typing-indicator::after {
  content: '...';
  animation: dots 1.5s infinite;
}

@keyframes dots {
  0%, 20% { content: '.'; }
  40% { content: '..'; }
  60%, 100% { content: '...'; }
}
</style>
```

**Step 2: 提交**

```bash
git add frontend/src/components/ChatBox.vue
git commit -m "feat: 实现对话组件"
```

---

### Task 10: 实现主页面整合

**Files:**
- Modify: `frontend/src/App.vue`

**Step 1: 更新 App.vue**

```vue
<!-- frontend/src/App.vue -->
<template>
  <div class="app">
    <header class="header">
      <h1>🔧 企业 IT 智能运维助手</h1>
      <p class="subtitle">基于 GraphRAG 的根因分析系统</p>
    </header>

    <main class="main">
      <div class="left-panel">
        <div class="panel-header">
          <h2>📊 系统架构图谱</h2>
          <button @click="refreshGraph" class="refresh-btn">刷新</button>
        </div>
        <GraphView
          ref="graphRef"
          :highlight-nodes="highlightNodes"
          @node-click="handleNodeClick"
        />
      </div>

      <div class="right-panel">
        <div class="panel-header">
          <h2>💬 智能对话</h2>
          <button @click="clearChat" class="clear-btn">清空对话</button>
        </div>
        <ChatBox
          ref="chatRef"
          @analysis-complete="handleAnalysisComplete"
        />
      </div>
    </main>

    <!-- 节点详情弹窗 -->
    <div v-if="selectedNode" class="node-detail-modal" @click.self="selectedNode = null">
      <div class="node-detail">
        <h3>{{ getNodeIcon(selectedNode.label) }} {{ selectedNode.name }}</h3>
        <p><strong>类型:</strong> {{ selectedNode.label }}</p>
        <p><strong>属性:</strong></p>
        <ul>
          <li v-for="(value, key) in selectedNode.properties" :key="key">
            {{ key }}: {{ value }}
          </li>
        </ul>
        <button @click="selectedNode = null" class="close-btn">关闭</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import GraphView from './components/GraphView.vue'
import ChatBox from './components/ChatBox.vue'

const graphRef = ref(null)
const chatRef = ref(null)
const highlightNodes = ref([])
const selectedNode = ref(null)

const getNodeIcon = (label) => {
  const icons = {
    Application: '📱',
    Service: '⚙️',
    Server: '🖥️',
    Database: '🗄️',
    Incident: '⚠️'
  }
  return icons[label] || '📦'
}

const refreshGraph = () => {
  graphRef.value?.refresh()
}

const clearChat = () => {
  chatRef.value?.clearMessages()
  highlightNodes.value = []
}

const handleNodeClick = (node) => {
  selectedNode.value = node
}

const handleAnalysisComplete = (result) => {
  // 高亮相关节点
  highlightNodes.value = result.relatedNodes || []
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
  background: #f0f2f5;
}

.app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.header {
  background: linear-gradient(135deg, #1976d2 0%, #1565c0 100%);
  color: #fff;
  padding: 20px 30px;
  text-align: center;
}

.header h1 {
  font-size: 24px;
  margin-bottom: 8px;
}

.header .subtitle {
  font-size: 14px;
  opacity: 0.9;
}

.main {
  flex: 1;
  display: flex;
  padding: 20px;
  gap: 20px;
  height: calc(100vh - 100px);
}

.left-panel,
.right-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #fff;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #e0e0e0;
}

.panel-header h2 {
  font-size: 16px;
  color: #333;
}

.refresh-btn,
.clear-btn {
  padding: 6px 16px;
  border: 1px solid #e0e0e0;
  background: #fff;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
}

.refresh-btn:hover,
.clear-btn:hover {
  background: #f5f5f5;
}

.node-detail-modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.node-detail {
  background: #fff;
  padding: 24px;
  border-radius: 12px;
  max-width: 400px;
  width: 90%;
}

.node-detail h3 {
  margin-bottom: 16px;
  font-size: 18px;
}

.node-detail p {
  margin-bottom: 8px;
}

.node-detail ul {
  margin: 8px 0 16px 20px;
}

.node-detail li {
  margin-bottom: 4px;
}

.close-btn {
  width: 100%;
  padding: 10px;
  background: #1976d2;
  color: #fff;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}
</style>
```

**Step 2: 提交**

```bash
git add frontend/src/App.vue
git commit -m "feat: 实现主页面整合"
```

---

## Phase 3: 集成测试

### Task 11: 端到端测试与启动脚本

**Files:**
- Create: `start.bat` (Windows)
- Create: `start.sh` (Linux/Mac)
- Create: `README.md`

**Step 1: 创建启动脚本 (Windows)**

```batch
@echo off
echo ========================================
echo IT 智能运维助手 - 启动脚本
echo ========================================

echo.
echo [1/2] 启动后端服务...
cd backend
start cmd /k "venv\Scripts\activate && uvicorn main:app --reload --port 8000"
cd ..

echo.
echo [2/2] 启动前端服务...
cd frontend
start cmd /k "npm run dev"
cd ..

echo.
echo ========================================
echo 启动完成！
echo 后端 API: http://localhost:8000
echo 前端页面: http://localhost:3000
echo API 文档: http://localhost:8000/docs
echo ========================================
pause
```

**Step 2: 创建启动脚本 (Linux/Mac)**

```bash
#!/bin/bash
echo "========================================"
echo "IT 智能运维助手 - 启动脚本"
echo "========================================"

echo ""
echo "[1/2] 启动后端服务..."
cd backend
source venv/bin/activate
uvicorn main:app --reload --port 8000 &
cd ..

echo ""
echo "[2/2] 启动前端服务..."
cd frontend
npm run dev &
cd ..

echo ""
echo "========================================"
echo "启动完成！"
echo "后端 API: http://localhost:8000"
echo "前端页面: http://localhost:3000"
echo "API 文档: http://localhost:8000/docs"
echo "========================================"
```

**Step 3: 创建 README.md**

```markdown
# 企业 IT 智能运维助手

基于 GraphRAG 的 IT 运维根因分析系统，能通过知识图谱自动定位故障源头。

## 功能特点

- 📊 **知识图谱可视化**：D3.js 动态展示微服务架构
- 🤖 **智能对话**：自然语言交互，自动识别实体
- 🔍 **根因分析**：基于依赖链自动定位故障源头
- 📈 **推理过程可视化**：展示 AI 分析的每一步

## 技术栈

- **后端**: Python 3.10+ / FastAPI / Neo4j / 智谱 GLM
- **前端**: Vue 3 / Vite / D3.js

## 快速开始

### 1. 环境准备

- Python 3.10+
- Node.js 18+
- Docker (运行 Neo4j)
- 智谱 AI API Key

### 2. 启动 Neo4j

```bash
docker run -d \
  --name neo4j \
  -p 7474:7474 \
  -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  neo4j:latest
```

### 3. 初始化图谱数据

1. 访问 http://localhost:7474
2. 登录 (neo4j/password)
3. 执行 `backend/data/init_graph.cypher` 中的脚本

### 4. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 填入你的智谱 API Key
```

### 5. 启动服务

Windows:
```bash
start.bat
```

Linux/Mac:
```bash
chmod +x start.sh
./start.sh
```

### 6. 访问应用

- 前端页面: http://localhost:3000
- API 文档: http://localhost:8000/docs

## 演示场景

**用户提问**：电商平台突然访问变慢，帮我查一下可能是什么原因？

**系统响应**：
1. 实体识别：识别出「电商平台」为应用节点
2. 图检索：查询依赖链：电商平台 → 订单服务 → MySQL-主库
3. 关联分析：发现 MySQL-主库存在 P1 级故障：连接数超限
4. AI 回答：经排查，电商平台访问变慢的可能根因是订单服务依赖的 MySQL主库发生了连接数超限的故障...

## 项目结构

```
it-ops-assistant/
├── backend/           # 后端代码
│   ├── main.py        # FastAPI 入口
│   ├── config.py      # 配置管理
│   ├── routes/        # API 路由
│   ├── services/      # 服务层
│   └── data/          # 初始化数据
├── frontend/          # 前端代码
│   └── src/
│       ├── components/
│       └── api/
└── docs/              # 文档
```

## License

MIT
```

**Step 4: 最终提交**

```bash
git add .
git commit -m "feat: 完成 IT 智能运维助手开发"
```

---

## 任务清单总结

| Phase | Task | 描述 |
|-------|------|------|
| 1 | Task 1 | 创建后端项目结构 |
| 1 | Task 2 | 实现 Neo4j 服务层 |
| 1 | Task 3 | 实现 LLM 服务层 |
| 1 | Task 4 | 实现 API 路由层 |
| 1 | Task 5 | 创建知识图谱初始化脚本 |
| 2 | Task 6 | 创建前端项目 |
| 2 | Task 7 | 实现 API 请求封装 |
| 2 | Task 8 | 实现图谱可视化组件 |
| 2 | Task 9 | 实现对话组件 |
| 2 | Task 10 | 实现主页面整合 |
| 3 | Task 11 | 端到端测试与启动脚本 |
