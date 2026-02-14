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
