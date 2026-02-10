import { memo } from 'react'
import { Handle, Position, NodeProps } from 'reactflow'

interface CustomNodeData {
  type: string
  label: string
  icon?: string
  config?: Record<string, any>
}

function CustomNode({ data, selected }: NodeProps<CustomNodeData>) {
  return (
    <div
      className={`bg-white rounded-lg shadow-md border-2 transition-colors min-w-[180px] ${
        selected ? 'border-primary-500' : 'border-gray-200'
      }`}
    >
      <Handle
        type="target"
        position={Position.Top}
        className="!bg-primary-500 !w-3 !h-3"
      />
      
      <div className="p-3">
        <div className="flex items-center gap-2 mb-1">
          <span className="text-lg">{data.icon || '📦'}</span>
          <span className="font-medium text-gray-800 text-sm">{data.label}</span>
        </div>
        <div className="text-xs text-gray-500">{data.type}</div>
      </div>
      
      <Handle
        type="source"
        position={Position.Bottom}
        className="!bg-primary-500 !w-3 !h-3"
      />
    </div>
  )
}

export default memo(CustomNode)
