import { Outlet, NavLink } from 'react-router-dom'
import { 
  Home, 
  GitBranch, 
  Youtube, 
  Newspaper, 
  Settings,
  Zap
} from 'lucide-react'

const navItems = [
  { path: '/', label: '首页', icon: Home },
  { path: '/workflows', label: '工作流', icon: GitBranch },
  { path: '/youtube', label: 'YouTube', icon: Youtube },
  { path: '/news', label: '新闻', icon: Newspaper },
  { path: '/settings', label: '设置', icon: Settings },
]

export default function Layout() {
  return (
    <div className="min-h-screen flex">
      {/* 侧边栏 */}
      <aside className="w-64 bg-gray-900 text-white flex flex-col">
        <div className="p-4 border-b border-gray-700">
          <div className="flex items-center gap-2">
            <Zap className="w-8 h-8 text-yellow-400" />
            <div>
              <h1 className="text-lg font-bold">AnythingAuto</h1>
              <p className="text-xs text-gray-400">自动化工作流平台</p>
            </div>
          </div>
        </div>
        
        <nav className="flex-1 p-4">
          <ul className="space-y-2">
            {navItems.map((item) => (
              <li key={item.path}>
                <NavLink
                  to={item.path}
                  end={item.path === '/'}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-4 py-2.5 rounded-lg transition-colors ${
                      isActive
                        ? 'bg-primary-600 text-white'
                        : 'text-gray-300 hover:bg-gray-800 hover:text-white'
                    }`
                  }
                >
                  <item.icon className="w-5 h-5" />
                  <span>{item.label}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
        
        <div className="p-4 border-t border-gray-700 text-xs text-gray-500">
          v1.0.0 · 本地运行中
        </div>
      </aside>
      
      {/* 主内容区 */}
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  )
}
