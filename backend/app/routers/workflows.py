"""
工作流API路由
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models import Workflow, WorkflowExecution, TaskStatus
from app.workflow.engine import workflow_engine
from app.workflow.nodes import NodeDefinition

router = APIRouter(prefix="/workflows", tags=["workflows"])

# ==================== Pydantic Models ====================

class NodeData(BaseModel):
    type: str
    config: dict = {}
    label: Optional[str] = None

class WorkflowNode(BaseModel):
    id: str
    type: str = "custom"
    position: dict
    data: NodeData

class WorkflowEdge(BaseModel):
    id: str
    source: str
    target: str
    sourceHandle: Optional[str] = None
    targetHandle: Optional[str] = None

class WorkflowCreate(BaseModel):
    name: str
    description: Optional[str] = None
    nodes: List[WorkflowNode] = []
    edges: List[WorkflowEdge] = []
    trigger_type: str = "manual"
    trigger_config: dict = {}

class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    nodes: Optional[List[WorkflowNode]] = None
    edges: Optional[List[WorkflowEdge]] = None
    enabled: Optional[bool] = None
    trigger_type: Optional[str] = None
    trigger_config: Optional[dict] = None

class WorkflowResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    nodes: list
    edges: list
    enabled: bool
    trigger_type: str
    trigger_config: dict
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# ==================== Routes ====================

@router.get("/node-definitions")
async def get_node_definitions():
    """获取所有节点定义"""
    return {
        "definitions": {k.value: v for k, v in NodeDefinition.get_all().items()},
        "categories": NodeDefinition.get_by_category()
    }

@router.get("", response_model=List[WorkflowResponse])
async def list_workflows(db: AsyncSession = Depends(get_db)):
    """获取工作流列表"""
    result = await db.execute(select(Workflow).order_by(Workflow.updated_at.desc()))
    return result.scalars().all()

@router.post("", response_model=WorkflowResponse)
async def create_workflow(data: WorkflowCreate, db: AsyncSession = Depends(get_db)):
    """创建工作流"""
    workflow = Workflow(
        name=data.name,
        description=data.description,
        nodes=[node.model_dump() for node in data.nodes],
        edges=[edge.model_dump() for edge in data.edges],
        trigger_type=data.trigger_type,
        trigger_config=data.trigger_config
    )
    db.add(workflow)
    await db.commit()
    await db.refresh(workflow)
    return workflow

@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(workflow_id: int, db: AsyncSession = Depends(get_db)):
    """获取工作流详情"""
    result = await db.execute(select(Workflow).where(Workflow.id == workflow_id))
    workflow = result.scalar_one_or_none()
    if not workflow:
        raise HTTPException(status_code=404, detail="工作流不存在")
    return workflow

@router.put("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: int,
    data: WorkflowUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新工作流"""
    result = await db.execute(select(Workflow).where(Workflow.id == workflow_id))
    workflow = result.scalar_one_or_none()
    if not workflow:
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    update_data = data.model_dump(exclude_unset=True)
    if 'nodes' in update_data:
        update_data['nodes'] = [n.model_dump() if hasattr(n, 'model_dump') else n for n in update_data['nodes']]
    if 'edges' in update_data:
        update_data['edges'] = [e.model_dump() if hasattr(e, 'model_dump') else e for e in update_data['edges']]
    
    for key, value in update_data.items():
        setattr(workflow, key, value)
    
    workflow.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(workflow)
    return workflow

@router.delete("/{workflow_id}")
async def delete_workflow(workflow_id: int, db: AsyncSession = Depends(get_db)):
    """删除工作流"""
    result = await db.execute(select(Workflow).where(Workflow.id == workflow_id))
    workflow = result.scalar_one_or_none()
    if not workflow:
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    await db.delete(workflow)
    await db.commit()
    return {"message": "工作流已删除"}

@router.post("/{workflow_id}/execute")
async def execute_workflow(
    workflow_id: int,
    initial_inputs: dict = {},
    db: AsyncSession = Depends(get_db)
):
    """执行工作流"""
    result = await db.execute(select(Workflow).where(Workflow.id == workflow_id))
    workflow = result.scalar_one_or_none()
    if not workflow:
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    # 创建执行记录
    execution = WorkflowExecution(
        workflow_id=workflow_id,
        status=TaskStatus.RUNNING
    )
    db.add(execution)
    await db.commit()
    await db.refresh(execution)
    
    # 执行工作流
    try:
        exec_result = await workflow_engine.execute_workflow(
            workflow_id=workflow_id,
            nodes=workflow.nodes,
            edges=workflow.edges,
            initial_inputs=initial_inputs
        )
        
        execution.status = TaskStatus.COMPLETED if exec_result.get('success') else TaskStatus.FAILED
        execution.result = exec_result
        execution.finished_at = datetime.utcnow()
        
        if not exec_result.get('success'):
            execution.error_message = exec_result.get('error')
        
    except Exception as e:
        execution.status = TaskStatus.FAILED
        execution.error_message = str(e)
        execution.finished_at = datetime.utcnow()
        exec_result = {"success": False, "error": str(e)}
    
    await db.commit()
    
    return {
        "execution_id": execution.id,
        **exec_result
    }

@router.get("/{workflow_id}/executions")
async def list_workflow_executions(
    workflow_id: int,
    limit: int = 20,
    db: AsyncSession = Depends(get_db)
):
    """获取工作流执行历史"""
    result = await db.execute(
        select(WorkflowExecution)
        .where(WorkflowExecution.workflow_id == workflow_id)
        .order_by(WorkflowExecution.started_at.desc())
        .limit(limit)
    )
    executions = result.scalars().all()
    
    return [
        {
            "id": e.id,
            "status": e.status,
            "started_at": e.started_at,
            "finished_at": e.finished_at,
            "error_message": e.error_message
        }
        for e in executions
    ]
