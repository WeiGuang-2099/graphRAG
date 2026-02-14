# backend/services/llm_service.py
from zhipuai import ZhipuAI
from typing import List, Dict, Any
import json
import re
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
