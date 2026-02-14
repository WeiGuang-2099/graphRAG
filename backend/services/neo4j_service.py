# backend/services/neo4j_service.py
from neo4j import GraphDatabase
from typing import List, Dict, Any, Optional
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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

    def find_incidents_by_node_name(self, node_name: str) -> List[Dict]:
        """根据节点名称查找关联的故障（支持 Database、Server、Service）"""
        query = """
        MATCH (n)
        WHERE n.name CONTAINS $node_name
        OPTIONAL MATCH (n)-[:HAS_INCIDENT]->(incident:Incident)
        OPTIONAL MATCH (n)<-[:CONNECTS_TO]-(service:Service)
        OPTIONAL MATCH (n)<-[:RUNS_ON]-(svc:Service)
        RETURN DISTINCT
            n.name as node_name,
            labels(n)[0] as node_type,
            incident as incident,
            COALESCE(service.name, svc.name) as related_service
        """
        return self._execute_query(query, {"node_name": node_name})


# 全局实例
neo4j_service = Neo4jService()
