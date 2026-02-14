<!-- frontend/src/components/ChatBox.vue -->
<template>
  <div class="chat-container">
    <div class="chat-messages" ref="messagesContainer">
      <div
        v-for="(msg, index) in messages"
        :key="index"
        :class="['message', msg.role]"
      >
        <div class="message-content">
          <div v-if="msg.role === 'assistant'" class="assistant-header">
            <span class="bot-icon">🤖</span>
            <span class="bot-name">IT 运维助手</span>
          </div>
          <div class="text">{{ msg.content }}</div>

          <!-- 推理路径展示 -->
          <div v-if="msg.reasoningPath && msg.reasoningPath.length > 0" class="reasoning-path">
            <div class="reasoning-title">🔍 推理过程：</div>
            <div
              v-for="step in msg.reasoningPath"
              :key="step.step"
              class="reasoning-step"
            >
              <span class="step-number">{{ step.step }}</span>
              <span class="step-action">{{ step.action }}</span>
              <span class="step-result">{{ step.result }}</span>
            </div>
          </div>

          <!-- 故障等级标签 -->
          <div v-if="msg.severity" class="severity-tag" :class="msg.severity.toLowerCase()">
            故障等级: {{ msg.severity }}
          </div>
        </div>
      </div>
      <div v-if="loading" class="message assistant">
        <div class="message-content loading">
          <span class="typing-indicator">正在分析中</span>
        </div>
      </div>
    </div>

    <div class="chat-input">
      <input
        v-model="inputText"
        @keyup.enter="sendMessage"
        placeholder="输入问题，如：电商平台突然访问变慢，帮我查一下可能是什么原因？"
        :disabled="loading"
      />
      <button @click="sendMessage" :disabled="loading || !inputText.trim()">
        发送
      </button>
    </div>

    <div class="quick-questions">
      <span>快捷问题：</span>
      <button
        v-for="q in quickQuestions"
        :key="q"
        @click="askQuestion(q)"
        class="quick-btn"
      >
        {{ q }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import { chat } from '../api'

const emit = defineEmits(['analysisComplete'])

const messages = ref([])
const inputText = ref('')
const loading = ref(false)
const messagesContainer = ref(null)

const quickQuestions = [
  '电商平台访问变慢',
  '支付网关有什么问题',
  '检查所有P1故障'
]

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const sendMessage = async () => {
  const question = inputText.value.trim()
  if (!question || loading.value) return

  // 添加用户消息
  messages.value.push({
    role: 'user',
    content: question
  })
  inputText.value = ''
  scrollToBottom()

  loading.value = true

  try {
    const response = await chat(question)
    const data = response.data

    // 添加助手回复
    messages.value.push({
      role: 'assistant',
      content: data.answer,
      reasoningPath: data.reasoning_path,
      severity: data.incident_severity
    })

    // 触发分析完成事件，传递相关节点
    emit('analysisComplete', {
      relatedNodes: data.related_nodes,
      severity: data.incident_severity
    })

  } catch (error) {
    messages.value.push({
      role: 'assistant',
      content: '抱歉，分析过程中出现错误：' + error.message
    })
  } finally {
    loading.value = false
    scrollToBottom()
  }
}

const askQuestion = (question) => {
  inputText.value = question
  sendMessage()
}

defineExpose({
  clearMessages: () => {
    messages.value = []
  }
})
</script>

<style scoped>
.chat-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}

.message {
  margin-bottom: 16px;
}

.message.user {
  text-align: right;
}

.message.user .message-content {
  background: #e3f2fd;
  display: inline-block;
  text-align: left;
}

.message.assistant .message-content {
  background: #f5f5f5;
  max-width: 100%;
}

.message-content {
  padding: 12px 16px;
  border-radius: 12px;
  word-wrap: break-word;
}

.assistant-header {
  display: flex;
  align-items: center;
  margin-bottom: 8px;
  padding-bottom: 8px;
  border-bottom: 1px solid #e0e0e0;
}

.bot-icon {
  font-size: 20px;
  margin-right: 8px;
}

.bot-name {
  font-weight: bold;
  color: #1976d2;
}

.text {
  line-height: 1.6;
  white-space: pre-wrap;
}

.reasoning-path {
  margin-top: 12px;
  padding: 12px;
  background: #fff;
  border-radius: 8px;
  border-left: 3px solid #1976d2;
}

.reasoning-title {
  font-weight: bold;
  margin-bottom: 8px;
  color: #1976d2;
}

.reasoning-step {
  display: flex;
  align-items: flex-start;
  margin-bottom: 8px;
  font-size: 13px;
}

.step-number {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  background: #1976d2;
  color: #fff;
  border-radius: 50%;
  font-size: 12px;
  margin-right: 8px;
  flex-shrink: 0;
}

.step-action {
  font-weight: bold;
  margin-right: 8px;
  min-width: 60px;
}

.step-result {
  color: #666;
}

.severity-tag {
  display: inline-block;
  margin-top: 12px;
  padding: 4px 12px;
  border-radius: 16px;
  font-size: 12px;
  font-weight: bold;
}

.severity-tag.p1 {
  background: #ffebee;
  color: #c62828;
}

.severity-tag.p2 {
  background: #fff3e0;
  color: #e65100;
}

.severity-tag.p3 {
  background: #fff8e1;
  color: #f57f17;
}

.chat-input {
  display: flex;
  padding: 16px;
  border-top: 1px solid #e0e0e0;
  gap: 8px;
}

.chat-input input {
  flex: 1;
  padding: 12px 16px;
  border: 1px solid #e0e0e0;
  border-radius: 24px;
  font-size: 14px;
  outline: none;
}

.chat-input input:focus {
  border-color: #1976d2;
}

.chat-input button {
  padding: 12px 24px;
  background: #1976d2;
  color: #fff;
  border: none;
  border-radius: 24px;
  cursor: pointer;
  font-size: 14px;
}

.chat-input button:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.quick-questions {
  padding: 8px 16px;
  border-top: 1px solid #e0e0e0;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.quick-questions span {
  font-size: 12px;
  color: #999;
}

.quick-btn {
  padding: 4px 12px;
  background: #f5f5f5;
  border: 1px solid #e0e0e0;
  border-radius: 16px;
  font-size: 12px;
  cursor: pointer;
}

.quick-btn:hover {
  background: #e3f2fd;
  border-color: #1976d2;
}

.loading .typing-indicator::after {
  content: '...';
  animation: dots 1.5s infinite;
}

@keyframes dots {
  0%, 20% { content: '.'; }
  40% { content: '..'; }
  60%, 100% { content: '...'; }
}
</style>
