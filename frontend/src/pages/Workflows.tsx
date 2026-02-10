import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { 
  Plus, 
  Play, 
  Edit, 
  Trash2, 
  Clock,
  CheckCircle,
  XCircle,
  MoreVertical
} from 'lucide-react'
import { workflowApi } from '../api'

export default function Workflows() {
  const queryClient = useQueryClient()
  const [selectedWorkflow, setSelectedWorkflow] = useState<number | null>(null)

  const { data: workflows, isLoading } = useQuery({
    queryKey: ['workflows'],
    queryFn: () => workflowApi.list(),
  })

  const executeMutation = useMutation({
    mutationFn: (id: number) => workflowApi.execute(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workflows'] })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => workflowApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workflows'] })
    },
  })

  const workflowList = workflows?.data || []

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-800">工作流管理</h1>
          <p className="text-gray-500">创建和管理自动化工作流</p>
        </div>
        <Link
          to="/workflows/new"
          className="flex items-center gap-2 bg-primary-600 text-white px-4 py-2 rounded-lg hover:bg-primary-700 transition-colors"
        >
          <Plus className="w-5 h-5" />
          新建工作流
        </Link>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
        </div>
      ) : workflowList.length === 0 ? (
        <div className="bg-white rounded-xl p-12 text-center border border-gray-100">
          <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <Plus className="w-8 h-8 text-gray-400" />
          </div>
          <h3 className="text-lg font-semibold text-gray-800 mb-2">还没有工作流</h3>
          <p className="text-gray-500 mb-4">点击上方按钮创建第一个工作流</p>
          <Link
            to="/workflows/new"
            className="inline-flex items-center gap-2 bg-primary-600 text-white px-4 py-2 rounded-lg hover:bg-primary-700"
          >
            <Plus className="w-5 h-5" />
            创建工作流
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {workflowList.map((workflow: any) => (
            <div
              key={workflow.id}
              className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 hover:shadow-md transition-shadow"
            >
              <div className="flex items-start justify-between mb-4">
                <div>
                  <h3 className="font-semibold text-gray-800">{workflow.name}</h3>
                  <p className="text-sm text-gray-500 line-clamp-2">
                    {workflow.description || '暂无描述'}
                  </p>
                </div>
                <div className="relative">
                  <button
                    onClick={() => setSelectedWorkflow(selectedWorkflow === workflow.id ? null : workflow.id)}
                    className="p-1 hover:bg-gray-100 rounded"
                  >
                    <MoreVertical className="w-5 h-5 text-gray-400" />
                  </button>
                  {selectedWorkflow === workflow.id && (
                    <div className="absolute right-0 mt-1 w-32 bg-white rounded-lg shadow-lg border border-gray-100 py-1 z-10">
                      <Link
                        to={`/workflows/${workflow.id}`}
                        className="flex items-center gap-2 px-3 py-2 text-sm text-gray-700 hover:bg-gray-50"
                      >
                        <Edit className="w-4 h-4" />
                        编辑
                      </Link>
                      <button
                        onClick={() => {
                          if (confirm('确定要删除这个工作流吗？')) {
                            deleteMutation.mutate(workflow.id)
                          }
                          setSelectedWorkflow(null)
                        }}
                        className="flex items-center gap-2 px-3 py-2 text-sm text-red-600 hover:bg-red-50 w-full"
                      >
                        <Trash2 className="w-4 h-4" />
                        删除
                      </button>
                    </div>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-4 text-sm text-gray-500 mb-4">
                <span className="flex items-center gap-1">
                  <Clock className="w-4 h-4" />
                  {workflow.trigger_type === 'scheduled' ? '定时触发' : '手动触发'}
                </span>
                <span className={`flex items-center gap-1 ${workflow.enabled ? 'text-green-600' : 'text-gray-400'}`}>
                  {workflow.enabled ? (
                    <>
                      <CheckCircle className="w-4 h-4" />
                      已启用
                    </>
                  ) : (
                    <>
                      <XCircle className="w-4 h-4" />
                      已禁用
                    </>
                  )}
                </span>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={() => executeMutation.mutate(workflow.id)}
                  disabled={executeMutation.isPending}
                  className="flex-1 flex items-center justify-center gap-2 bg-primary-50 text-primary-600 py-2 rounded-lg hover:bg-primary-100 transition-colors disabled:opacity-50"
                >
                  <Play className="w-4 h-4" />
                  立即执行
                </button>
                <Link
                  to={`/workflows/${workflow.id}`}
                  className="flex items-center justify-center gap-2 bg-gray-50 text-gray-600 py-2 px-4 rounded-lg hover:bg-gray-100 transition-colors"
                >
                  <Edit className="w-4 h-4" />
                </Link>
              </div>

              <div className="mt-4 pt-4 border-t border-gray-100 text-xs text-gray-400">
                更新于 {new Date(workflow.updated_at).toLocaleString()}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
