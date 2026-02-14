# backend/routes/graph.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
