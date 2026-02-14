# backend/routes/chat.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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

            elif entity_type in ["Database", "Server", "Service"]:
                # 直接查找该节点关联的故障
                incidents = neo4j_service.find_incidents_by_node_name(entity)
                if incidents:
                    graph_data.extend(incidents)
                    for item in incidents:
                        if item.get("node_name"):
                            related_nodes.append(item["node_name"])
                        if item.get("incident"):
                            related_nodes.append(item["incident"].get("type", "未知故障"))
                        if item.get("related_service"):
                            related_nodes.append(item["related_service"])

            # 模糊搜索节点（作为补充）
            search_results = neo4j_service.search_nodes_by_name(entity)
            if search_results:
                # 对搜索结果也查找故障
                for result in search_results:
                    related_nodes.append(result["name"])
                    # 如果搜索到的是 Database/Server/Service，也查找其故障
                    if result["label"] in ["Database", "Server", "Service"]:
                        node_incidents = neo4j_service.find_incidents_by_node_name(result["name"])
                        if node_incidents:
                            graph_data.extend(node_incidents)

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
