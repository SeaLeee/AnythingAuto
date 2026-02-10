import { useState, useCallback, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import ReactFlow, {
  Node,
  Edge,
  addEdge,
  Connection,
  useNodesState,
  useEdgesState,
  Background,
  Controls,
  MiniMap,
  Panel,
} from 'reactflow'
import 'reactflow/dist/style.css'
import { Save, Play, ArrowLeft, Plus } from 'lucide-react'
import { workflowApi } from '../api'
import CustomNode from '../components/CustomNode'

const nodeTypes = {
  custom: CustomNode,
}

export default function WorkflowEditor() {
  const { id } = useParams()
  const navigate = useNavigate()
  const isNew = !id || id === 'new'

  const [workflowName, setWorkflowName] = useState('新工作流')
  const [workflowDescription, setWorkflowDescription] = useState('')
  const [nodes, setNodes, onNodesChange] = useNodesState([])
  const [edges, setEdges, onEdgesChange] = useEdgesState([])
  const [showNodePanel, setShowNodePanel] = useState(false)

  // 获取节点定义
  const { data: nodeDefinitions } = useQuery({
    queryKey: ['node-definitions'],
    queryFn: () => workflowApi.nodeDefinitions(),
  })

  // 获取工作流详情
  const { data: workflow } = useQuery({
    queryKey: ['workflow', id],
    queryFn: () => workflowApi.get(Number(id)),
    enabled: !isNew,
  })

  // 加载工作流数据
  useEffect(() => {
    if (workflow?.data) {
      setWorkflowName(workflow.data.name)
      setWorkflowDescription(workflow.data.description || '')
      
      // 转换节点格式
      const loadedNodes = workflow.data.nodes.map((node: any) => ({
        ...node,
        type: 'custom',
      }))
      setNodes(loadedNodes)
      setEdges(workflow.data.edges)
    }
  }, [workflow, setNodes, setEdges])

  // 保存工作流
  const saveMutation = useMutation({
    mutationFn: (data: any) => {
      if (isNew) {
        return workflowApi.create(data)
      }
      return workflowApi.update(Number(id), data)
    },
    onSuccess: (response) => {
      if (isNew) {
        navigate(`/workflows/${response.data.id}`)
      }
    },
  })

  // 执行工作流
  const executeMutation = useMutation({
    mutationFn: () => workflowApi.execute(Number(id)),
  })

  const onConnect = useCallback(
    (params: Connection) => setEdges((eds) => addEdge(params, eds)),
    [setEdges]
  )

  const handleSave = () => {
    const data = {
      name: workflowName,
      description: workflowDescription,
      nodes: nodes.map((node) => ({
        id: node.id,
        type: node.type,
        position: node.position,
        data: node.data,
      })),
      edges: edges.map((edge) => ({
        id: edge.id,
        source: edge.source,
        target: edge.target,
        sourceHandle: edge.sourceHandle,
        targetHandle: edge.targetHandle,
      })),
    }
    saveMutation.mutate(data)
  }

  const addNode = (nodeType: string, definition: any) => {
    const newNode: Node = {
      id: `node_${Date.now()}`,
      type: 'custom',
      position: { x: 250, y: nodes.length * 150 + 50 },
      data: {
        type: nodeType,
        label: definition.name,
        icon: definition.icon,
        config: {},
      },
    }
    setNodes((nds) => [...nds, newNode])
    setShowNodePanel(false)
  }

  const categories = nodeDefinitions?.data?.categories || {}

  return (
    <div className="h-screen flex flex-col">
      {/* 顶部工具栏 */}
      <div className="bg-white border-b border-gray-200 px-4 py-3 flex items-center justify-between">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate('/workflows')}
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <ArrowLeft className="w-5 h-5 text-gray-600" />
          </button>
          <div>
            <input
              type="text"
              value={workflowName}
              onChange={(e) => setWorkflowName(e.target.value)}
              className="text-lg font-semibold text-gray-800 border-0 focus:ring-0 focus:outline-none bg-transparent"
              placeholder="工作流名称"
            />
            <input
              type="text"
              value={workflowDescription}
              onChange={(e) => setWorkflowDescription(e.target.value)}
              className="text-sm text-gray-500 border-0 focus:ring-0 focus:outline-none bg-transparent w-64"
              placeholder="添加描述..."
            />
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleSave}
            disabled={saveMutation.isPending}
            className="flex items-center gap-2 bg-primary-600 text-white px-4 py-2 rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-50"
          >
            <Save className="w-4 h-4" />
            保存
          </button>
          {!isNew && (
            <button
              onClick={() => executeMutation.mutate()}
              disabled={executeMutation.isPending}
              className="flex items-center gap-2 bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700 transition-colors disabled:opacity-50"
            >
              <Play className="w-4 h-4" />
              执行
            </button>
          )}
        </div>
      </div>

      {/* 编辑器主体 */}
      <div className="flex-1 relative">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          nodeTypes={nodeTypes}
          fitView
        >
          <Background />
          <Controls />
          <MiniMap />
          
          <Panel position="top-left" className="m-2">
            <button
              onClick={() => setShowNodePanel(!showNodePanel)}
              className="flex items-center gap-2 bg-white px-4 py-2 rounded-lg shadow-md hover:shadow-lg transition-shadow"
            >
              <Plus className="w-5 h-5" />
              添加节点
            </button>
          </Panel>
        </ReactFlow>

        {/* 节点选择面板 */}
        {showNodePanel && (
          <div className="absolute left-4 top-16 w-72 bg-white rounded-xl shadow-xl border border-gray-100 max-h-[70vh] overflow-auto z-10">
            <div className="p-4 border-b border-gray-100">
              <h3 className="font-semibold text-gray-800">选择节点</h3>
            </div>
            <div className="p-2">
              {Object.entries(categories).map(([category, nodeList]: [string, any]) => (
                <div key={category} className="mb-4">
                  <h4 className="text-xs font-semibold text-gray-500 uppercase px-2 mb-2">
                    {category}
                  </h4>
                  <div className="space-y-1">
                    {nodeList.map((node: any) => (
                      <button
                        key={node.type}
                        onClick={() => addNode(node.type, node)}
                        className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-gray-50 transition-colors text-left"
                      >
                        <span className="text-xl">{node.icon}</span>
                        <span className="text-sm text-gray-700">{node.name}</span>
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 执行结果提示 */}
        {executeMutation.isSuccess && (
          <div className="absolute bottom-4 right-4 bg-green-100 text-green-800 px-4 py-2 rounded-lg shadow">
            工作流执行完成！
          </div>
        )}
      </div>
    </div>
  )
}
