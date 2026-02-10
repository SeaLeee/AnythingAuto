import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { 
  Play, 
  Clock, 
  CheckCircle, 
  AlertCircle,
  Youtube,
  Newspaper,
  GitBranch,
  Bell
} from 'lucide-react'
import { systemApi, newsApi } from '../api'

export default function Dashboard() {
  const { data: status } = useQuery({
    queryKey: ['system-status'],
    queryFn: () => systemApi.status(),
    refetchInterval: 30000,
  })

  const { data: digest } = useQuery({
    queryKey: ['digest'],
    queryFn: () => newsApi.digest(10),
  })

  const systemStatus = status?.data
  const digestData = digest?.data

  return (
    <div className="p-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">仪表盘</h1>
        <p className="text-gray-500">欢迎使用 AnythingAuto 自动化工作流平台</p>
      </div>

      {/* 快捷操作卡片 */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <Link
          to="/workflows/new"
          className="bg-white rounded-xl p-6 shadow-sm hover:shadow-md transition-shadow border border-gray-100"
        >
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
              <GitBranch className="w-6 h-6 text-blue-600" />
            </div>
            <div>
              <h3 className="font-semibold text-gray-800">创建工作流</h3>
              <p className="text-sm text-gray-500">可视化编辑自动化流程</p>
            </div>
          </div>
        </Link>

        <Link
          to="/youtube"
          className="bg-white rounded-xl p-6 shadow-sm hover:shadow-md transition-shadow border border-gray-100"
        >
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-red-100 rounded-lg flex items-center justify-center">
              <Youtube className="w-6 h-6 text-red-600" />
            </div>
            <div>
              <h3 className="font-semibold text-gray-800">YouTube管理</h3>
              <p className="text-sm text-gray-500">关注频道、翻译视频</p>
            </div>
          </div>
        </Link>

        <Link
          to="/news"
          className="bg-white rounded-xl p-6 shadow-sm hover:shadow-md transition-shadow border border-gray-100"
        >
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center">
              <Newspaper className="w-6 h-6 text-green-600" />
            </div>
            <div>
              <h3 className="font-semibold text-gray-800">新闻聚合</h3>
              <p className="text-sm text-gray-500">RSS订阅、自动翻译</p>
            </div>
          </div>
        </Link>

        <Link
          to="/settings"
          className="bg-white rounded-xl p-6 shadow-sm hover:shadow-md transition-shadow border border-gray-100"
        >
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center">
              <Bell className="w-6 h-6 text-purple-600" />
            </div>
            <div>
              <h3 className="font-semibold text-gray-800">推送设置</h3>
              <p className="text-sm text-gray-500">Discord、Telegram配置</p>
            </div>
          </div>
        </Link>
      </div>

      {/* 系统状态 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">系统状态</h2>
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-gray-600">服务状态</span>
              <span className="flex items-center gap-1 text-green-600">
                <CheckCircle className="w-4 h-4" />
                运行中
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-gray-600">调度器</span>
              <span className={`flex items-center gap-1 ${systemStatus?.scheduler_running ? 'text-green-600' : 'text-gray-400'}`}>
                {systemStatus?.scheduler_running ? (
                  <>
                    <CheckCircle className="w-4 h-4" />
                    已启动
                  </>
                ) : (
                  <>
                    <AlertCircle className="w-4 h-4" />
                    未启动
                  </>
                )}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-gray-600">Discord推送</span>
              <span className={systemStatus?.config?.discord_configured ? 'text-green-600' : 'text-gray-400'}>
                {systemStatus?.config?.discord_configured ? '已配置' : '未配置'}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-gray-600">每日推送时间</span>
              <span className="text-gray-800">{systemStatus?.config?.daily_push_time || '08:00'}</span>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">定时任务</h2>
          <div className="space-y-3">
            {systemStatus?.scheduled_jobs?.map((job: any) => (
              <div key={job.id} className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0">
                <div>
                  <p className="font-medium text-gray-800">{job.name}</p>
                  <p className="text-xs text-gray-500">
                    下次执行: {job.next_run_time ? new Date(job.next_run_time).toLocaleString() : '未安排'}
                  </p>
                </div>
                <Clock className="w-4 h-4 text-gray-400" />
              </div>
            )) || (
              <p className="text-gray-500 text-sm">暂无定时任务</p>
            )}
          </div>
        </div>

        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">快捷操作</h2>
          <div className="space-y-3">
            <button
              onClick={() => systemApi.triggerYouTubeCheck()}
              className="w-full flex items-center justify-center gap-2 bg-red-50 text-red-600 py-2.5 rounded-lg hover:bg-red-100 transition-colors"
            >
              <Play className="w-4 h-4" />
              立即检查YouTube更新
            </button>
            <button
              onClick={() => systemApi.triggerDailyDigest()}
              className="w-full flex items-center justify-center gap-2 bg-blue-50 text-blue-600 py-2.5 rounded-lg hover:bg-blue-100 transition-colors"
            >
              <Bell className="w-4 h-4" />
              立即推送每日摘要
            </button>
          </div>
        </div>
      </div>

      {/* 今日摘要 */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-800">今日摘要</h2>
          <span className="text-sm text-gray-500">{digestData?.date}</span>
        </div>
        
        <div className="space-y-4">
          {digestData?.items?.length > 0 ? (
            digestData.items.slice(0, 5).map((item: any, index: number) => (
              <div key={index} className="flex gap-4 p-4 bg-gray-50 rounded-lg">
                {item.thumbnail && (
                  <img
                    src={item.thumbnail}
                    alt={item.title}
                    className="w-24 h-16 object-cover rounded"
                  />
                )}
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className={`text-xs px-2 py-0.5 rounded ${
                      item.type === 'video' ? 'bg-red-100 text-red-600' : 'bg-blue-100 text-blue-600'
                    }`}>
                      {item.type === 'video' ? 'YouTube' : '新闻'}
                    </span>
                  </div>
                  <a
                    href={item.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-medium text-gray-800 hover:text-primary-600 line-clamp-1"
                  >
                    {item.title}
                  </a>
                  {item.summary && (
                    <p className="text-sm text-gray-500 mt-1 line-clamp-2">{item.summary}</p>
                  )}
                </div>
              </div>
            ))
          ) : (
            <p className="text-gray-500 text-center py-8">暂无今日内容，请先添加YouTube频道或新闻源</p>
          )}
        </div>
      </div>
    </div>
  )
}
