<!-- frontend/src/components/GraphView.vue -->
<template>
  <div class="graph-container">
    <svg ref="svg" class="graph-svg"></svg>
    <div v-if="loading" class="loading">加载中...</div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import * as d3 from 'd3'
import { getGraph } from '../api'

const props = defineProps({
  highlightNodes: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['nodeClick'])

const svg = ref(null)
const loading = ref(true)
const graphData = ref({ nodes: [], edges: [] })

// 节点颜色映射
const nodeColors = {
  Application: '#4CAF50',
  Service: '#2196F3',
  Server: '#FF9800',
  Database: '#9C27B0',
  Incident: '#F44336'
}

// 节点图标映射
const nodeIcons = {
  Application: '📱',
  Service: '⚙️',
  Server: '🖥️',
  Database: '🗄️',
  Incident: '⚠️'
}

const renderGraph = () => {
  if (!svg.value || graphData.value.nodes.length === 0) return

  const width = svg.value.clientWidth
  const height = svg.value.clientHeight

  // 清除旧内容
  d3.select(svg.value).selectAll('*').remove()

  const g = d3.select(svg.value)
    .append('g')

  // 缩放功能
  const zoom = d3.zoom()
    .scaleExtent([0.1, 4])
    .on('zoom', (event) => {
      g.attr('transform', event.transform)
    })

  d3.select(svg.value).call(zoom)

  // 创建箭头标记
  g.append('defs').selectAll('marker')
    .data(['arrow'])
    .enter().append('marker')
    .attr('id', 'arrow')
    .attr('viewBox', '0 -5 10 10')
    .attr('refX', 20)
    .attr('refY', 0)
    .attr('markerWidth', 6)
    .attr('markerHeight', 6)
    .attr('orient', 'auto')
    .append('path')
    .attr('d', 'M0,-5L10,0L0,5')
    .attr('fill', '#999')

  // 力导向模拟
  const simulation = d3.forceSimulation(graphData.value.nodes)
    .force('link', d3.forceLink(graphData.value.edges).id(d => d.id).distance(150))
    .force('charge', d3.forceManyBody().strength(-500))
    .force('center', d3.forceCenter(width / 2, height / 2))
    .force('collision', d3.forceCollide().radius(40))

  // 绘制边
  const link = g.append('g')
    .selectAll('line')
    .data(graphData.value.edges)
    .enter().append('line')
    .attr('stroke', '#999')
    .attr('stroke-opacity', 0.6)
    .attr('stroke-width', 2)
    .attr('marker-end', 'url(#arrow)')

  // 边标签
  const linkLabel = g.append('g')
    .selectAll('text')
    .data(graphData.value.edges)
    .enter().append('text')
    .attr('font-size', 10)
    .attr('fill', '#666')
    .attr('text-anchor', 'middle')
    .text(d => d.type)

  // 绘制节点
  const node = g.append('g')
    .selectAll('g')
    .data(graphData.value.nodes)
    .enter().append('g')
    .attr('cursor', 'pointer')
    .call(d3.drag()
      .on('start', dragstarted)
      .on('drag', dragged)
      .on('end', dragended))
    .on('click', (event, d) => {
      emit('nodeClick', d)
    })

  // 节点圆形
  node.append('circle')
    .attr('r', 25)
    .attr('fill', d => nodeColors[d.label] || '#ccc')
    .attr('stroke', d => props.highlightNodes.includes(d.name) ? '#fff' : 'none')
    .attr('stroke-width', d => props.highlightNodes.includes(d.name) ? 4 : 0)
    .attr('class', d => props.highlightNodes.includes(d.name) ? 'highlighted' : '')

  // 节点图标
  node.append('text')
    .attr('text-anchor', 'middle')
    .attr('dy', '-0.2em')
    .attr('font-size', '16px')
    .text(d => nodeIcons[d.label] || '📦')

  // 节点名称
  node.append('text')
    .attr('text-anchor', 'middle')
    .attr('dy', '2.5em')
    .attr('font-size', '12px')
    .attr('fill', '#333')
    .text(d => d.name)

  // 更新位置
  simulation.on('tick', () => {
    link
      .attr('x1', d => d.source.x)
      .attr('y1', d => d.source.y)
      .attr('x2', d => d.target.x)
      .attr('y2', d => d.target.y)

    linkLabel
      .attr('x', d => (d.source.x + d.target.x) / 2)
      .attr('y', d => (d.source.y + d.target.y) / 2)

    node.attr('transform', d => `translate(${d.x},${d.y})`)
  })

  // 拖拽函数
  function dragstarted(event, d) {
    if (!event.active) simulation.alphaTarget(0.3).restart()
    d.fx = d.x
    d.fy = d.y
  }

  function dragged(event, d) {
    d.fx = event.x
    d.fy = event.y
  }

  function dragended(event, d) {
    if (!event.active) simulation.alphaTarget(0)
    d.fx = null
    d.fy = null
  }
}

const fetchGraph = async () => {
  loading.value = true
  try {
    const response = await getGraph()
    graphData.value = response.data
    renderGraph()
  } catch (error) {
    console.error('获取图谱失败:', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchGraph()
})

watch(() => props.highlightNodes, () => {
  renderGraph()
}, { deep: true })

defineExpose({
  refresh: fetchGraph
})
</script>

<style scoped>
.graph-container {
  width: 100%;
  height: 100%;
  position: relative;
  background: #f5f5f5;
  border-radius: 8px;
  overflow: hidden;
}

.graph-svg {
  width: 100%;
  height: 100%;
}

.loading {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  color: #666;
}

.highlighted {
  filter: drop-shadow(0 0 8px rgba(255, 255, 255, 0.8));
  animation: pulse 1.5s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}
</style>
