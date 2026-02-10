import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
})

// 工作流相关
export const workflowApi = {
  list: () => api.get('/workflows'),
  get: (id: number) => api.get(`/workflows/${id}`),
  create: (data: any) => api.post('/workflows', data),
  update: (id: number, data: any) => api.put(`/workflows/${id}`, data),
  delete: (id: number) => api.delete(`/workflows/${id}`),
  execute: (id: number, inputs?: any) => api.post(`/workflows/${id}/execute`, inputs || {}),
  executions: (id: number) => api.get(`/workflows/${id}/executions`),
  nodeDefinitions: () => api.get('/workflows/node-definitions'),
}

// YouTube相关
export const youtubeApi = {
  channels: () => api.get('/youtube/channels'),
  addChannel: (data: any) => api.post('/youtube/channels', data),
  removeChannel: (id: number) => api.delete(`/youtube/channels/${id}`),
  videos: (limit = 20, offset = 0) => api.get(`/youtube/videos?limit=${limit}&offset=${offset}`),
  video: (id: number) => api.get(`/youtube/videos/${id}`),
  process: (data: any) => api.post('/youtube/process', data),
  info: (url: string) => api.get(`/youtube/info?url=${encodeURIComponent(url)}`),
}

// 新闻相关
export const newsApi = {
  sources: () => api.get('/news/sources'),
  addSource: (data: any) => api.post('/news/sources', data),
  deleteSource: (id: number) => api.delete(`/news/sources/${id}`),
  fetchSource: (id: number) => api.post(`/news/sources/${id}/fetch`),
  items: (limit = 50, offset = 0, sourceId?: number) => {
    let url = `/news/items?limit=${limit}&offset=${offset}`
    if (sourceId) url += `&source_id=${sourceId}`
    return api.get(url)
  },
  digest: (limit = 20) => api.get(`/news/digest?limit=${limit}`),
}

// 系统相关
export const systemApi = {
  status: () => api.get('/system/status'),
  testPush: (message: string, provider = 'discord') => 
    api.post('/system/push/test', { message, provider }),
  triggerYouTubeCheck: () => api.post('/system/tasks/youtube-check'),
  triggerDailyDigest: () => api.post('/system/tasks/daily-digest'),
  tasks: () => api.get('/system/tasks'),
  pauseTask: (id: string) => api.post(`/system/tasks/${id}/pause`),
  resumeTask: (id: string) => api.post(`/system/tasks/${id}/resume`),
}

export default api
