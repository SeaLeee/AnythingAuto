"""
工作流执行引擎
"""
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
from collections import deque
import json

from app.workflow.nodes import NodeContext, NodeExecutors, NodeDefinition
from app.workflow import executors  # 导入执行器注册

class WorkflowEngine:
    """工作流执行引擎"""
    
    def __init__(self):
        self.running_workflows: Dict[int, bool] = {}
    
    async def execute_workflow(
        self,
        workflow_id: int,
        nodes: List[Dict],
        edges: List[Dict],
        initial_inputs: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """执行工作流"""
        
        if self.running_workflows.get(workflow_id):
            return {
                "success": False,
                "error": "工作流正在执行中"
            }
        
        self.running_workflows[workflow_id] = True
        
        try:
            result = await self._run(nodes, edges, initial_inputs or {})
            return {
                "success": True,
                **result
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
        finally:
            self.running_workflows[workflow_id] = False
    
    async def _run(
        self,
        nodes: List[Dict],
        edges: List[Dict],
        initial_inputs: Dict[str, Any]
    ) -> Dict[str, Any]:
        """内部执行逻辑"""
        
        # 构建节点映射
        node_map = {node["id"]: node for node in nodes}
        
        # 构建边映射 (target_node_id -> [(source_node_id, source_handle, target_handle)])
        incoming_edges: Dict[str, List] = {}
        outgoing_edges: Dict[str, List] = {}
        
        for edge in edges:
            source = edge["source"]
            target = edge["target"]
            source_handle = edge.get("sourceHandle", "output")
            target_handle = edge.get("targetHandle", "input")
            
            if target not in incoming_edges:
                incoming_edges[target] = []
            incoming_edges[target].append((source, source_handle, target_handle))
            
            if source not in outgoing_edges:
                outgoing_edges[source] = []
            outgoing_edges[source].append((target, source_handle, target_handle))
        
        # 计算入度
        in_degree = {node["id"]: 0 for node in nodes}
        for node_id in incoming_edges:
            in_degree[node_id] = len(incoming_edges[node_id])
        
        # 找出触发器节点（入度为0）
        start_nodes = [node_id for node_id, degree in in_degree.items() if degree == 0]
        
        if not start_nodes:
            raise ValueError("工作流没有起始节点")
        
        # 节点执行结果
        node_results: Dict[str, NodeContext] = {}
        
        # 使用拓扑排序执行
        queue = deque(start_nodes)
        executed = set()
        
        while queue:
            node_id = queue.popleft()
            
            if node_id in executed:
                continue
            
            node = node_map.get(node_id)
            if not node:
                continue
            
            # 检查所有前置节点是否已执行
            deps = incoming_edges.get(node_id, [])
            all_deps_ready = all(source_id in executed for source_id, _, _ in deps)
            
            if not all_deps_ready:
                # 重新加入队列
                queue.append(node_id)
                continue
            
            # 准备节点上下文
            node_type = node.get("type", node.get("data", {}).get("type", "unknown"))
            node_config = node.get("data", {}).get("config", {})
            
            context = NodeContext(
                node_id=node_id,
                node_type=node_type,
                config=node_config
            )
            
            # 收集输入
            for source_id, source_handle, target_handle in deps:
                source_result = node_results.get(source_id)
                if source_result and source_result.outputs:
                    # 映射输出到输入
                    for key, value in source_result.outputs.items():
                        if source_handle == key or source_handle == "output":
                            context.inputs[target_handle] = value
                            break
                    else:
                        # 如果没有匹配的handle，使用第一个输出
                        first_output = list(source_result.outputs.values())[0]
                        context.inputs[target_handle] = first_output
            
            # 添加初始输入
            if node_id in start_nodes:
                context.inputs.update(initial_inputs)
            
            # 执行节点
            context.started_at = datetime.utcnow()
            
            executor = NodeExecutors.get(node_type)
            if executor:
                try:
                    success = await executor.execute(context)
                    if not success:
                        context.log(f"节点执行失败: {context.errors}")
                except Exception as e:
                    context.error(f"节点执行异常: {str(e)}")
            else:
                context.log(f"未找到节点执行器: {node_type}")
            
            context.finished_at = datetime.utcnow()
            node_results[node_id] = context
            executed.add(node_id)
            
            # 添加后续节点到队列
            for target_id, _, _ in outgoing_edges.get(node_id, []):
                if target_id not in executed:
                    queue.append(target_id)
        
        # 收集结果
        return {
            "executed_nodes": len(executed),
            "total_nodes": len(nodes),
            "results": {
                node_id: {
                    "outputs": ctx.outputs,
                    "logs": ctx.logs,
                    "errors": ctx.errors,
                    "duration": (ctx.finished_at - ctx.started_at).total_seconds() if ctx.finished_at and ctx.started_at else 0
                }
                for node_id, ctx in node_results.items()
            }
        }
    
    def cancel_workflow(self, workflow_id: int) -> bool:
        """取消工作流执行"""
        if workflow_id in self.running_workflows:
            self.running_workflows[workflow_id] = False
            return True
        return False

# 单例
workflow_engine = WorkflowEngine()
