// frontend/src/api/index.js
import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 获取完整图谱
export const getGraph = () => api.get('/graph')

// 获取子图
export const getSubgraph = (nodeIds) => api.post('/graph/subgraph', { node_ids: nodeIds })

// 发送对话消息
export const chat = (question) => api.post('/chat', { question })

export default api
