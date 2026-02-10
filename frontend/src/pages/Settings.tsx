import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { 
  Bell, 
  MessageCircle,
  Send,
  CheckCircle,
  XCircle,
  Loader2,
  ExternalLink
} from 'lucide-react'
import { systemApi } from '../api'

export default function Settings() {
  const [testMessage, setTestMessage] = useState('Hello from AnythingAuto!')

  // 获取系统状态
  const { data: status, refetch } = useQuery({
    queryKey: ['system-status'],
    queryFn: () => systemApi.status(),
  })

  // 测试推送
  const testPushMutation = useMutation({
    mutationFn: (message: string) => systemApi.testPush(message),
  })

  const config = status?.data?.config || {}

  return (
    <div className="p-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">设置</h1>
        <p className="text-gray-500">配置推送通知和系统设置</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Discord配置 */}
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 bg-indigo-100 rounded-lg flex items-center justify-center">
              <MessageCircle className="w-5 h-5 text-indigo-600" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-gray-800">Discord推送</h2>
              <p className="text-sm text-gray-500">通过Webhook推送消息到Discord</p>
            </div>
          </div>
          
          <div className="space-y-4">
            <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
              <span className="text-gray-700">配置状态</span>
              <span className={`flex items-center gap-1 ${config.discord_configured ? 'text-green-600' : 'text-red-500'}`}>
                {config.discord_configured ? (
                  <>
                    <CheckCircle className="w-4 h-4" />
                    已配置
                  </>
                ) : (
                  <>
                    <XCircle className="w-4 h-4" />
                    未配置
                  </>
                )}
              </span>
            </div>
            
            <div className="p-4 bg-blue-50 rounded-lg">
              <h4 className="font-medium text-blue-800 mb-2">配置说明</h4>
              <ol className="text-sm text-blue-700 space-y-1 list-decimal list-inside">
                <li>打开Discord，进入你想接收消息的服务器</li>
                <li>右键点击频道 → 编辑频道 → 整合</li>
                <li>点击"创建Webhook" → 复制Webhook URL</li>
                <li>在 backend/.env 中设置 DISCORD_WEBHOOK_URL</li>
                <li>重启后端服务</li>
              </ol>
              <a
                href="https://support.discord.com/hc/zh-tw/articles/228383668"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-blue-600 text-sm mt-2 hover:underline"
              >
                查看官方教程
                <ExternalLink className="w-3 h-3" />
              </a>
            </div>

            {config.discord_configured && (
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">测试推送</label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={testMessage}
                    onChange={(e) => setTestMessage(e.target.value)}
                    placeholder="输入测试消息"
                    className="flex-1 px-4 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  />
                  <button
                    onClick={() => testPushMutation.mutate(testMessage)}
                    disabled={testPushMutation.isPending}
                    className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700 disabled:opacity-50"
                  >
                    {testPushMutation.isPending ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Send className="w-4 h-4" />
                    )}
                    发送
                  </button>
                </div>
                {testPushMutation.isSuccess && (
                  <p className="text-sm text-green-600 mt-2">✓ 推送成功！请检查Discord频道</p>
                )}
                {testPushMutation.isError && (
                  <p className="text-sm text-red-600 mt-2">✗ 推送失败，请检查配置</p>
                )}
              </div>
            )}
          </div>
        </div>

        {/* 推送时间配置 */}
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
              <Bell className="w-5 h-5 text-green-600" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-gray-800">推送时间</h2>
              <p className="text-sm text-gray-500">设置每日摘要推送时间</p>
            </div>
          </div>
          
          <div className="space-y-4">
            <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
              <span className="text-gray-700">每日推送时间</span>
              <span className="font-medium text-gray-800">{config.daily_push_time || '08:00'}</span>
            </div>
            
            <div className="p-4 bg-yellow-50 rounded-lg">
              <h4 className="font-medium text-yellow-800 mb-2">修改推送时间</h4>
              <p className="text-sm text-yellow-700">
                在 backend/.env 中设置以下变量：
              </p>
              <code className="block text-sm bg-yellow-100 p-2 rounded mt-2 text-yellow-800">
                DAILY_PUSH_HOUR=8<br/>
                DAILY_PUSH_MINUTE=0
              </code>
            </div>
          </div>
        </div>

        {/* LLM配置 */}
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center">
              <span className="text-lg">🤖</span>
            </div>
            <div>
              <h2 className="text-lg font-semibold text-gray-800">LLM配置</h2>
              <p className="text-sm text-gray-500">用于智能翻译和科普解释</p>
            </div>
          </div>
          
          <div className="space-y-4">
            <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
              <span className="text-gray-700">配置状态</span>
              <span className={`flex items-center gap-1 ${config.openai_configured ? 'text-green-600' : 'text-gray-400'}`}>
                {config.openai_configured ? (
                  <>
                    <CheckCircle className="w-4 h-4" />
                    已配置
                  </>
                ) : (
                  <>
                    <XCircle className="w-4 h-4" />
                    未配置（可选）
                  </>
                )}
              </span>
            </div>
            
            <div className="p-4 bg-purple-50 rounded-lg">
              <h4 className="font-medium text-purple-800 mb-2">配置说明</h4>
              <p className="text-sm text-purple-700 mb-2">
                配置LLM后，可以在翻译时自动生成科普解释和内容摘要。支持OpenAI兼容API。
              </p>
              <code className="block text-sm bg-purple-100 p-2 rounded text-purple-800">
                OPENAI_API_KEY=sk-xxx<br/>
                OPENAI_BASE_URL=https://api.openai.com/v1<br/>
                LLM_MODEL=gpt-3.5-turbo
              </code>
            </div>
          </div>
        </div>

        {/* 手机访问 */}
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 bg-orange-100 rounded-lg flex items-center justify-center">
              <span className="text-lg">📱</span>
            </div>
            <div>
              <h2 className="text-lg font-semibold text-gray-800">手机访问</h2>
              <p className="text-sm text-gray-500">在手机上查看每日推送</p>
            </div>
          </div>
          
          <div className="space-y-4">
            <div className="p-4 bg-orange-50 rounded-lg">
              <h4 className="font-medium text-orange-800 mb-2">推荐方式</h4>
              <ol className="text-sm text-orange-700 space-y-2 list-decimal list-inside">
                <li>
                  <strong>Discord App</strong>（推荐）<br/>
                  安装Discord手机App，加入你创建的服务器，每天会收到推送通知
                </li>
                <li>
                  <strong>浏览器访问</strong><br/>
                  服务启动后，手机浏览器访问 http://你的电脑IP:8000
                </li>
                <li>
                  <strong>内网穿透</strong><br/>
                  使用 ngrok、frp 等工具，可在外网访问
                </li>
              </ol>
            </div>
          </div>
        </div>
      </div>

      {/* 数据目录 */}
      <div className="mt-6 bg-white rounded-xl p-6 shadow-sm border border-gray-100">
        <h2 className="text-lg font-semibold text-gray-800 mb-4">数据存储</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
          <div className="p-3 bg-gray-50 rounded-lg">
            <span className="text-gray-500">数据库</span>
            <p className="font-mono text-gray-800 mt-1">backend/data/anythingauto.db</p>
          </div>
          <div className="p-3 bg-gray-50 rounded-lg">
            <span className="text-gray-500">字幕缓存</span>
            <p className="font-mono text-gray-800 mt-1">backend/data/subtitles/</p>
          </div>
          <div className="p-3 bg-gray-50 rounded-lg">
            <span className="text-gray-500">配置文件</span>
            <p className="font-mono text-gray-800 mt-1">backend/.env</p>
          </div>
        </div>
      </div>
    </div>
  )
}
