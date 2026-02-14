<!-- frontend/src/App.vue -->
<template>
  <div class="app">
    <header class="header">
      <h1>🔧 企业 IT 智能运维助手</h1>
      <p class="subtitle">基于 GraphRAG 的根因分析系统</p>
    </header>

    <main class="main">
      <div class="left-panel">
        <div class="panel-header">
          <h2>📊 系统架构图谱</h2>
          <button @click="refreshGraph" class="refresh-btn">刷新</button>
        </div>
        <GraphView
          ref="graphRef"
          :highlight-nodes="highlightNodes"
          @node-click="handleNodeClick"
        />
      </div>

      <div class="right-panel">
        <div class="panel-header">
          <h2>💬 智能对话</h2>
          <button @click="clearChat" class="clear-btn">清空对话</button>
        </div>
        <ChatBox
          ref="chatRef"
          @analysis-complete="handleAnalysisComplete"
        />
      </div>
    </main>

    <!-- 节点详情弹窗 -->
    <div v-if="selectedNode" class="node-detail-modal" @click.self="selectedNode = null">
      <div class="node-detail">
        <h3>{{ getNodeIcon(selectedNode.label) }} {{ selectedNode.name }}</h3>
        <p><strong>类型:</strong> {{ selectedNode.label }}</p>
        <p><strong>属性:</strong></p>
        <ul>
          <li v-for="(value, key) in selectedNode.properties" :key="key">
            {{ key }}: {{ value }}
          </li>
        </ul>
        <button @click="selectedNode = null" class="close-btn">关闭</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import GraphView from './components/GraphView.vue'
import ChatBox from './components/ChatBox.vue'

const graphRef = ref(null)
const chatRef = ref(null)
const highlightNodes = ref([])
const selectedNode = ref(null)

const getNodeIcon = (label) => {
  const icons = {
    Application: '📱',
    Service: '⚙️',
    Server: '🖥️',
    Database: '🗄️',
    Incident: '⚠️'
  }
  return icons[label] || '📦'
}

const refreshGraph = () => {
  graphRef.value?.refresh()
}

const clearChat = () => {
  chatRef.value?.clearMessages()
  highlightNodes.value = []
}

const handleNodeClick = (node) => {
  selectedNode.value = node
}

const handleAnalysisComplete = (result) => {
  // 高亮相关节点
  highlightNodes.value = result.relatedNodes || []
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
  background: #f0f2f5;
}

.app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.header {
  background: linear-gradient(135deg, #1976d2 0%, #1565c0 100%);
  color: #fff;
  padding: 20px 30px;
  text-align: center;
}

.header h1 {
  font-size: 24px;
  margin-bottom: 8px;
}

.header .subtitle {
  font-size: 14px;
  opacity: 0.9;
}

.main {
  flex: 1;
  display: flex;
  padding: 20px;
  gap: 20px;
  height: calc(100vh - 100px);
}

.left-panel,
.right-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #fff;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #e0e0e0;
}

.panel-header h2 {
  font-size: 16px;
  color: #333;
}

.refresh-btn,
.clear-btn {
  padding: 6px 16px;
  border: 1px solid #e0e0e0;
  background: #fff;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
}

.refresh-btn:hover,
.clear-btn:hover {
  background: #f5f5f5;
}

.node-detail-modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.node-detail {
  background: #fff;
  padding: 24px;
  border-radius: 12px;
  max-width: 400px;
  width: 90%;
}

.node-detail h3 {
  margin-bottom: 16px;
  font-size: 18px;
}

.node-detail p {
  margin-bottom: 8px;
}

.node-detail ul {
  margin: 8px 0 16px 20px;
}

.node-detail li {
  margin-bottom: 4px;
}

.close-btn {
  width: 100%;
  padding: 10px;
  background: #1976d2;
  color: #fff;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}
</style>
