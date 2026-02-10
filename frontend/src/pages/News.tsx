import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { 
  Rss, 
  Plus, 
  Trash2, 
  RefreshCw,
  Loader2,
  ExternalLink
} from 'lucide-react'
import { newsApi } from '../api'

export default function News() {
  const queryClient = useQueryClient()
  const [showAddSource, setShowAddSource] = useState(false)
  const [newSource, setNewSource] = useState({ name: '', url: '' })

  // 获取新闻源
  const { data: sources } = useQuery({
    queryKey: ['news-sources'],
    queryFn: () => newsApi.sources(),
  })

  // 获取新闻列表
  const { data: newsItems, isLoading } = useQuery({
    queryKey: ['news-items'],
    queryFn: () => newsApi.items(50),
  })

  // 添加新闻源
  const addSourceMutation = useMutation({
    mutationFn: (data: any) => newsApi.addSource(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['news-sources'] })
      setNewSource({ name: '', url: '' })
      setShowAddSource(false)
    },
  })

  // 删除新闻源
  const deleteSourceMutation = useMutation({
    mutationFn: (id: number) => newsApi.deleteSource(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['news-sources'] })
    },
  })

  // 抓取新闻源
  const fetchSourceMutation = useMutation({
    mutationFn: (id: number) => newsApi.fetchSource(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['news-items'] })
    },
  })

  const sourceList = sources?.data || []
  const itemList = newsItems?.data || []

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-800">新闻聚合</h1>
          <p className="text-gray-500">订阅RSS源，自动翻译新闻内容</p>
        </div>
        <button
          onClick={() => setShowAddSource(true)}
          className="flex items-center gap-2 bg-primary-600 text-white px-4 py-2 rounded-lg hover:bg-primary-700 transition-colors"
        >
          <Plus className="w-5 h-5" />
          添加新闻源
        </button>
      </div>

      {/* 添加新闻源对话框 */}
      {showAddSource && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl p-6 w-full max-w-md">
            <h3 className="text-lg font-semibold mb-4">添加新闻源</h3>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">名称</label>
                <input
                  type="text"
                  value={newSource.name}
                  onChange={(e) => setNewSource({ ...newSource, name: e.target.value })}
                  placeholder="如：科技新闻"
                  className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">RSS URL</label>
                <input
                  type="text"
                  value={newSource.url}
                  onChange={(e) => setNewSource({ ...newSource, url: e.target.value })}
                  placeholder="https://example.com/rss.xml"
                  className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                />
              </div>
            </div>
            <div className="flex gap-2 mt-6">
              <button
                onClick={() => setShowAddSource(false)}
                className="flex-1 px-4 py-2 border border-gray-200 rounded-lg hover:bg-gray-50"
              >
                取消
              </button>
              <button
                onClick={() => addSourceMutation.mutate({
                  name: newSource.name,
                  url: newSource.url,
                  source_type: 'rss',
                  auto_translate: true
                })}
                disabled={!newSource.name || !newSource.url || addSourceMutation.isPending}
                className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50"
              >
                {addSourceMutation.isPending ? '添加中...' : '添加'}
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* 新闻源列表 */}
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">新闻源</h2>
          {sourceList.length === 0 ? (
            <div className="text-center py-8">
              <Rss className="w-12 h-12 text-gray-300 mx-auto mb-2" />
              <p className="text-gray-500 text-sm">还没有添加任何新闻源</p>
            </div>
          ) : (
            <div className="space-y-3">
              {sourceList.map((source: any) => (
                <div
                  key={source.id}
                  className="p-3 bg-gray-50 rounded-lg"
                >
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <Rss className="w-4 h-4 text-orange-500" />
                      <span className="font-medium text-gray-800">{source.name}</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <button
                        onClick={() => fetchSourceMutation.mutate(source.id)}
                        disabled={fetchSourceMutation.isPending}
                        className="p-1.5 text-gray-400 hover:text-primary-600 hover:bg-primary-50 rounded transition-colors"
                        title="立即抓取"
                      >
                        <RefreshCw className={`w-4 h-4 ${fetchSourceMutation.isPending ? 'animate-spin' : ''}`} />
                      </button>
                      <button
                        onClick={() => {
                          if (confirm('确定要删除此新闻源吗？')) {
                            deleteSourceMutation.mutate(source.id)
                          }
                        }}
                        className="p-1.5 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded transition-colors"
                        title="删除"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                  <p className="text-xs text-gray-500 truncate">{source.url}</p>
                  <p className="text-xs text-gray-400 mt-1">
                    {source.last_fetched_at 
                      ? `上次抓取: ${new Date(source.last_fetched_at).toLocaleString()}`
                      : '从未抓取'
                    }
                  </p>
                </div>
              ))}
            </div>
          )}
          
          {/* 推荐RSS源 */}
          <div className="mt-6 pt-4 border-t border-gray-100">
            <h3 className="text-sm font-medium text-gray-700 mb-3">推荐RSS源</h3>
            <div className="space-y-2 text-sm">
              <div className="flex items-center justify-between text-gray-600">
                <span>Hacker News</span>
                <button
                  onClick={() => {
                    setNewSource({ name: 'Hacker News', url: 'https://hnrss.org/frontpage' })
                    setShowAddSource(true)
                  }}
                  className="text-primary-600 hover:underline"
                >
                  添加
                </button>
              </div>
              <div className="flex items-center justify-between text-gray-600">
                <span>TechCrunch</span>
                <button
                  onClick={() => {
                    setNewSource({ name: 'TechCrunch', url: 'https://techcrunch.com/feed/' })
                    setShowAddSource(true)
                  }}
                  className="text-primary-600 hover:underline"
                >
                  添加
                </button>
              </div>
              <div className="flex items-center justify-between text-gray-600">
                <span>The Verge</span>
                <button
                  onClick={() => {
                    setNewSource({ name: 'The Verge', url: 'https://www.theverge.com/rss/index.xml' })
                    setShowAddSource(true)
                  }}
                  className="text-primary-600 hover:underline"
                >
                  添加
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* 新闻列表 */}
        <div className="lg:col-span-2 bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">最新新闻</h2>
          {isLoading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
            </div>
          ) : itemList.length === 0 ? (
            <p className="text-gray-500 text-sm text-center py-12">
              还没有抓取到任何新闻<br />
              请先添加新闻源并点击抓取按钮
            </p>
          ) : (
            <div className="space-y-4 max-h-[600px] overflow-auto">
              {itemList.map((item: any) => (
                <a
                  key={item.id}
                  href={item.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="block p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1 min-w-0">
                      <h3 className="font-medium text-gray-800 line-clamp-2">
                        {item.title_translated || item.title}
                      </h3>
                      {item.title_translated && item.title !== item.title_translated && (
                        <p className="text-sm text-gray-500 mt-1 line-clamp-1">{item.title}</p>
                      )}
                      {item.summary && (
                        <p className="text-sm text-gray-600 mt-2 line-clamp-2">{item.summary}</p>
                      )}
                      <div className="flex items-center gap-4 mt-2 text-xs text-gray-400">
                        <span>{new Date(item.created_at).toLocaleDateString()}</span>
                        {item.is_translated && <span className="text-green-600">已翻译</span>}
                      </div>
                    </div>
                    <ExternalLink className="w-4 h-4 text-gray-400 flex-shrink-0" />
                  </div>
                </a>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
