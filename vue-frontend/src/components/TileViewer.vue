<template>
  <div
    class="tile-viewer"
    ref="containerRef"
    @scroll.passive="handleScroll"
    @wheel.passive="handleWheel"
  >
    <canvas
      ref="canvasRef"
      class="tile-canvas"
      :width="canvasWidth"
      :height="canvasHeight"
    />

    <div class="viewer-controls">
      <div class="zoom-controls">
        <el-button-group>
          <el-button size="small" @click="zoomOut">
            <el-icon><ZoomOut /></el-icon>
          </el-button>
          <el-button size="small" @click="resetZoom">
            {{ zoomPercent }}%
          </el-button>
          <el-button size="small" @click="zoomIn">
            <el-icon><ZoomIn /></el-icon>
          </el-button>
        </el-button-group>
      </div>
      <div class="level-info">
        L{{ currentLevel }}/{{ levels.length - 1 }}
        <span class="tile-info">({{ cols }}×{{ rows }})</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'

const props = defineProps({
  imageId: { type: String, required: true },
  original: { type: Boolean, default: false },
  tileSize: { type: Number, default: 256 }
})

const emit = defineEmits(['ready'])

const containerRef = ref(null)
const canvasRef = ref(null)
const levels = ref([])
const currentLevel = ref(0)
const zoom = ref(1)
const scrollPos = ref({ top: 0, left: 0 })
const tileCache = ref(new Map())
const loadingTiles = ref(new Set())
const needsRender = ref(true)
let rafId = null
let ctx = null

const TILE_CACHE_MAX = 512

const zoomPercent = computed(() => Math.round(zoom.value * 100))

const currentLevelData = computed(() => {
  return levels.value[currentLevel.value] || { width: 0, height: 0, cols: 0, rows: 0 }
})

const cols = computed(() => currentLevelData.value.cols || 0)
const rows = computed(() => currentLevelData.value.rows || 0)

const canvasWidth = computed(() => (currentLevelData.value.width || 0) * zoom.value)
const canvasHeight = computed(() => (currentLevelData.value.height || 0) * zoom.value)

function handleScroll() {
  if (!containerRef.value) return
  scrollPos.value = {
    top: containerRef.value.scrollTop,
    left: containerRef.value.scrollLeft
  }
  scheduleRender()
}

function handleWheel(e) {
  if (e.ctrlKey || e.metaKey) {
    e.preventDefault()
    if (e.deltaY < 0) {
      zoomIn()
    } else {
      zoomOut()
    }
  }
}

function scheduleRender() {
  if (rafId) return
  rafId = requestAnimationFrame(() => {
    rafId = null
    render()
  })
}

function render() {
  if (!canvasRef.value || !containerRef.value || cols.value === 0) return

  if (!ctx) {
    ctx = canvasRef.value.getContext('2d', { alpha: false })
  }

  const canvas = canvasRef.value
  const container = containerRef.value

  const viewTop = scrollPos.value.top
  const viewLeft = scrollPos.value.left
  const viewBottom = viewTop + container.clientHeight
  const viewRight = viewLeft + container.clientWidth

  const imgTop = viewTop / zoom.value
  const imgLeft = viewLeft / zoom.value
  const imgBottom = viewBottom / zoom.value
  const imgRight = viewRight / zoom.value

  const startRow = Math.max(0, Math.floor(imgTop / props.tileSize) - 1)
  const endRow = Math.min(rows.value - 1, Math.ceil(imgBottom / props.tileSize) + 1)
  const startCol = Math.max(0, Math.floor(imgLeft / props.tileSize) - 1)
  const endCol = Math.min(cols.value - 1, Math.ceil(imgRight / props.tileSize) + 1)

  ctx.fillStyle = '#1a1410'
  ctx.fillRect(0, 0, canvas.width, canvas.height)

  const drawTileSize = props.tileSize * zoom.value

  for (let r = startRow; r <= endRow; r++) {
    for (let c = startCol; c <= endCol; c++) {
      const key = `${currentLevel.value}-${r}-${c}`
      const x = c * drawTileSize
      const y = r * drawTileSize

      if (tileCache.value.has(key)) {
        const cachedImg = tileCache.value.get(key)
        if (cachedImg && cachedImg.complete && cachedImg.naturalWidth > 0) {
          ctx.drawImage(cachedImg, x, y, drawTileSize, drawTileSize)
        }
      } else if (!loadingTiles.value.has(key)) {
        loadTile(key, r, c)
      }
    }
  }
}

function loadTile(key, row, col) {
  if (loadingTiles.value.has(key) || tileCache.value.has(key)) return

  loadingTiles.value.add(key)

  const img = new Image()
  img.decoding = 'async'
  img.src = `/api-py/image/tile/${props.imageId}/${currentLevel.value}/${row}/${col}?original=${props.original}`

  img.onload = () => {
    loadingTiles.value.delete(key)
    tileCache.value.set(key, img)

    if (tileCache.value.size > TILE_CACHE_MAX) {
      const firstKey = tileCache.value.keys().next().value
      tileCache.value.delete(firstKey)
    }

    scheduleRender()
  }

  img.onerror = () => {
    loadingTiles.value.delete(key)
  }
}

function zoomIn() {
  if (currentLevel.value > 0) {
    const container = containerRef.value
    const centerX = (scrollPos.value.left + container.clientWidth / 2) / zoom.value
    const centerY = (scrollPos.value.top + container.clientHeight / 2) / zoom.value

    currentLevel.value--
    zoom.value = 1
    tileCache.value.clear()
    loadingTiles.value.clear()

    nextTick(() => {
      if (container) {
        container.scrollLeft = centerX * zoom.value - container.clientWidth / 2
        container.scrollTop = centerY * zoom.value - container.clientHeight / 2
      }
      scheduleRender()
    })
  } else if (zoom.value < 2) {
    zoom.value = Math.min(2, zoom.value + 0.25)
    tileCache.value.clear()
    scheduleRender()
  }
}

function zoomOut() {
  if (zoom.value > 1) {
    zoom.value = Math.max(1, zoom.value - 0.25)
    tileCache.value.clear()
    scheduleRender()
  } else if (currentLevel.value < levels.value.length - 1) {
    const container = containerRef.value
    const centerX = (scrollPos.value.left + container.clientWidth / 2) / zoom.value
    const centerY = (scrollPos.value.top + container.clientHeight / 2) / zoom.value

    currentLevel.value++
    zoom.value = 1
    tileCache.value.clear()
    loadingTiles.value.clear()

    nextTick(() => {
      if (container) {
        container.scrollLeft = centerX * zoom.value - container.clientWidth / 2
        container.scrollTop = centerY * zoom.value - container.clientHeight / 2
      }
      scheduleRender()
    })
  }
}

function resetZoom() {
  currentLevel.value = 0
  zoom.value = 1
  tileCache.value.clear()
  loadingTiles.value.clear()
  if (containerRef.value) {
    containerRef.value.scrollTop = 0
    containerRef.value.scrollLeft = 0
  }
  scheduleRender()
}

function preloadTiles(centerRow, centerCol, radius = 2) {
  for (let dr = -radius; dr <= radius; dr++) {
    for (let dc = -radius; dc <= radius; dc++) {
      const r = centerRow + dr
      const c = centerCol + dc
      if (r >= 0 && r < rows.value && c >= 0 && c < cols.value) {
        const key = `${currentLevel.value}-${r}-${c}`
        if (!tileCache.value.has(key) && !loadingTiles.value.has(key)) {
          loadTile(key, r, c)
        }
      }
    }
  }
}

async function loadLevels() {
  try {
    const res = await fetch(`/api-py/image/tiles-meta/${props.imageId}`)
    const data = await res.json()
    levels.value = data.levels || []
    currentLevel.value = 0
    emit('ready', data)
    nextTick(() => {
      scheduleRender()
      if (containerRef.value) {
        const centerRow = Math.floor((rows.value || 1) / 2)
        const centerCol = Math.floor((cols.value || 1) / 2)
        preloadTiles(centerRow, centerCol, 3)
      }
    })
  } catch (e) {
    console.error('加载瓦片层级失败', e)
    levels.value = [{ level: 0, width: 0, height: 0, cols: 0, rows: 0 }]
  }
}

onMounted(() => {
  loadLevels()
})

watch(() => props.imageId, () => {
  tileCache.value.clear()
  loadingTiles.value.clear()
  loadLevels()
})

onUnmounted(() => {
  if (rafId) {
    cancelAnimationFrame(rafId)
  }
  tileCache.value.clear()
  loadingTiles.value.clear()
})

defineExpose({
  zoomIn,
  zoomOut,
  resetZoom,
  getContext: () => ctx,
  getCanvas: () => canvasRef.value
})
</script>

<style lang="scss" scoped>
.tile-viewer {
  flex: 1;
  position: relative;
  overflow: auto;
  background: #1a1410;
  background-image:
    linear-gradient(45deg, #221a14 25%, transparent 25%),
    linear-gradient(-45deg, #221a14 25%, transparent 25%),
    linear-gradient(45deg, transparent 75%, #221a14 75%),
    linear-gradient(-45deg, transparent 75%, #221a14 75%);
  background-size: 20px 20px;
  background-position: 0 0, 0 10px, 10px -10px, -10px 0;

  &::-webkit-scrollbar {
    width: 12px;
    height: 12px;
  }

  &::-webkit-scrollbar-track {
    background: #1a1410;
  }

  &::-webkit-scrollbar-thumb {
    background: #4a3a2a;
    border-radius: 6px;
    border: 2px solid #1a1410;

    &:hover {
      background: #5a4a3a;
    }
  }
}

.tile-canvas {
  display: block;
}

.viewer-controls {
  position: absolute;
  bottom: 16px;
  right: 16px;
  display: flex;
  gap: 12px;
  align-items: center;
  background: rgba(26, 20, 16, 0.9);
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid rgba(200, 169, 110, 0.3);

  .level-info {
    color: #c8a96e;
    font-size: 12px;

    .tile-info {
      color: #9a8a6e;
      margin-left: 8px;
    }
  }
}
</style>
