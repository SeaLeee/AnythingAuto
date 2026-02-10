import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { 
  Youtube, 
  Plus, 
  Trash2, 
  ExternalLink,
  Loader2,
  Play,
  Languages
} from 'lucide-react'
import { youtubeApi } from '../api'

export default function YouTube() {
  const queryClient = useQueryClient()
  const [channelUrl, setChannelUrl] = useState('')
  const [videoUrl, setVideoUrl] = useState('')
  const [showAddChannel, setShowAddChannel] = useState(false)
  const [showProcessVideo, setShowProcessVideo] = useState(false)
  const [selectedVideo, setSelectedVideo] = useState<any>(null)

  // 获取频道列表
  const { data: channels } = useQuery({
    queryKey: ['youtube-channels'],
    queryFn: () => youtubeApi.channels(),
  })

  // 获取视频列表
  const { data: videos, isLoading: videosLoading } = useQuery({
    queryKey: ['youtube-videos'],
    queryFn: () => youtubeApi.videos(20),
  })

  // 添加频道
  const addChannelMutation = useMutation({
    mutationFn: (url: string) => youtubeApi.addChannel({ channel_url: url }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['youtube-channels'] })
      setChannelUrl('')
      setShowAddChannel(false)
    },
  })

  // 删除频道
  const removeChannelMutation = useMutation({
    mutationFn: (id: number) => youtubeApi.removeChannel(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['youtube-channels'] })
    },
  })

  // 处理视频
  const processVideoMutation = useMutation({
    mutationFn: (url: string) => youtubeApi.process({ video_url: url, translate: true, explain: true }),
    onSuccess: (response) => {
      queryClient.invalidateQueries({ queryKey: ['youtube-videos'] })
      setVideoUrl('')
      setShowProcessVideo(false)
      setSelectedVideo(response.data)
    },
  })

  const channelList = channels?.data || []
  const videoList = videos?.data || []

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-800">YouTube管理</h1>
          <p className="text-gray-500">关注YouTube频道，自动翻译视频内容</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setShowProcessVideo(true)}
            className="flex items-center gap-2 bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700 transition-colors"
          >
            <Languages className="w-5 h-5" />
            翻译视频
          </button>
          <button
            onClick={() => setShowAddChannel(true)}
            className="flex items-center gap-2 bg-primary-600 text-white px-4 py-2 rounded-lg hover:bg-primary-700 transition-colors"
          >
            <Plus className="w-5 h-5" />
            关注频道
          </button>
        </div>
      </div>

      {/* 添加频道对话框 */}
      {showAddChannel && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl p-6 w-full max-w-md">
            <h3 className="text-lg font-semibold mb-4">添加YouTube频道</h3>
            <input
              type="text"
              value={channelUrl}
              onChange={(e) => setChannelUrl(e.target.value)}
              placeholder="输入频道URL，如 https://www.youtube.com/@ChannelName"
              className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
            <div className="flex gap-2 mt-4">
              <button
                onClick={() => setShowAddChannel(false)}
                className="flex-1 px-4 py-2 border border-gray-200 rounded-lg hover:bg-gray-50"
              >
                取消
              </button>
              <button
                onClick={() => addChannelMutation.mutate(channelUrl)}
                disabled={!channelUrl || addChannelMutation.isPending}
                className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50"
              >
                {addChannelMutation.isPending ? '添加中...' : '添加'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 处理视频对话框 */}
      {showProcessVideo && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl p-6 w-full max-w-md">
            <h3 className="text-lg font-semibold mb-4">翻译YouTube视频</h3>
            <input
              type="text"
              value={videoUrl}
              onChange={(e) => setVideoUrl(e.target.value)}
              placeholder="输入视频URL，如 https://www.youtube.com/watch?v=xxx"
              className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
            <p className="text-sm text-gray-500 mt-2">
              将提取视频字幕并翻译成中文，如配置了LLM还会生成科普解释
            </p>
            <div className="flex gap-2 mt-4">
              <button
                onClick={() => setShowProcessVideo(false)}
                className="flex-1 px-4 py-2 border border-gray-200 rounded-lg hover:bg-gray-50"
              >
                取消
              </button>
              <button
                onClick={() => processVideoMutation.mutate(videoUrl)}
                disabled={!videoUrl || processVideoMutation.isPending}
                className="flex-1 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:opacity-50 flex items-center justify-center gap-2"
              >
                {processVideoMutation.isPending ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    处理中...
                  </>
                ) : (
                  '开始处理'
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 处理结果 */}
      {selectedVideo && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl p-6 w-full max-w-2xl max-h-[80vh] overflow-auto">
            <h3 className="text-lg font-semibold mb-4">处理结果</h3>
            <div className="space-y-4">
              <div>
                <label className="text-sm text-gray-500">原标题</label>
                <p className="font-medium">{selectedVideo.title}</p>
              </div>
              {selectedVideo.title_translated && (
                <div>
                  <label className="text-sm text-gray-500">中文标题</label>
                  <p className="font-medium text-primary-600">{selectedVideo.title_translated}</p>
                </div>
              )}
              {selectedVideo.summary && (
                <div>
                  <label className="text-sm text-gray-500">内容摘要</label>
                  <p className="text-gray-700">{selectedVideo.summary}</p>
                </div>
              )}
              {selectedVideo.explanation && (
                <div>
                  <label className="text-sm text-gray-500">科普解释</label>
                  <p className="text-gray-700">{selectedVideo.explanation}</p>
                </div>
              )}
              {selectedVideo.translated_subtitle && (
                <div>
                  <label className="text-sm text-gray-500">翻译字幕（节选）</label>
                  <p className="text-gray-600 text-sm whitespace-pre-wrap">{selectedVideo.translated_subtitle}</p>
                </div>
              )}
            </div>
            <div className="flex gap-2 mt-6">
              <a
                href={selectedVideo.url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex-1 flex items-center justify-center gap-2 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700"
              >
                <ExternalLink className="w-4 h-4" />
                观看视频
              </a>
              <button
                onClick={() => setSelectedVideo(null)}
                className="flex-1 px-4 py-2 border border-gray-200 rounded-lg hover:bg-gray-50"
              >
                关闭
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* 关注的频道 */}
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">关注的频道</h2>
          {channelList.length === 0 ? (
            <p className="text-gray-500 text-sm text-center py-8">
              还没有关注任何频道
            </p>
          ) : (
            <div className="space-y-3">
              {channelList.map((channel: any) => (
                <div
                  key={channel.id}
                  className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-red-100 rounded-full flex items-center justify-center">
                      <Youtube className="w-5 h-5 text-red-600" />
                    </div>
                    <div>
                      <p className="font-medium text-gray-800">{channel.channel_name || '未知频道'}</p>
                      <p className="text-xs text-gray-500">
                        {channel.last_checked_at 
                          ? `上次检查: ${new Date(channel.last_checked_at).toLocaleString()}`
                          : '从未检查'
                        }
                      </p>
                    </div>
                  </div>
                  <button
                    onClick={() => {
                      if (confirm('确定要取消关注此频道吗？')) {
                        removeChannelMutation.mutate(channel.id)
                      }
                    }}
                    className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* 已处理的视频 */}
        <div className="lg:col-span-2 bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">已处理的视频</h2>
          {videosLoading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
            </div>
          ) : videoList.length === 0 ? (
            <p className="text-gray-500 text-sm text-center py-12">
              还没有处理过任何视频<br />
              点击右上角"翻译视频"开始
            </p>
          ) : (
            <div className="space-y-4">
              {videoList.map((video: any) => (
                <div
                  key={video.id}
                  className="flex gap-4 p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors"
                >
                  {video.thumbnail_url && (
                    <img
                      src={video.thumbnail_url}
                      alt={video.title}
                      className="w-32 h-20 object-cover rounded"
                    />
                  )}
                  <div className="flex-1 min-w-0">
                    <h3 className="font-medium text-gray-800 line-clamp-1">
                      {video.title_translated || video.title}
                    </h3>
                    {video.title_translated && video.title !== video.title_translated && (
                      <p className="text-sm text-gray-500 line-clamp-1">{video.title}</p>
                    )}
                    {video.summary && (
                      <p className="text-sm text-gray-600 mt-1 line-clamp-2">{video.summary}</p>
                    )}
                    <div className="flex items-center gap-4 mt-2 text-xs text-gray-400">
                      <span>{video.duration ? `${Math.floor(video.duration / 60)}分钟` : ''}</span>
                      <span>{new Date(video.created_at).toLocaleDateString()}</span>
                    </div>
                  </div>
                  <a
                    href={`https://www.youtube.com/watch?v=${video.video_id}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center justify-center w-10 h-10 bg-red-100 text-red-600 rounded-lg hover:bg-red-200 transition-colors"
                  >
                    <Play className="w-5 h-5" />
                  </a>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
