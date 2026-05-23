<template>
  <div
    class="region-selector"
    ref="containerRef"
    @mousedown="onMouseDown"
    @mousemove="onMouseMove"
    @mouseup="onMouseUp"
    @dblclick="onDoubleClick"
    @contextmenu.prevent="finishPolygon"
    @mouseleave="onMouseLeave"
  >
    <svg class="selection-svg" :width="containerWidth" :height="containerHeight">
      <polygon
        v-if="mode === 'polygon' && polygonPoints.length > 0"
        :points="polygonPointsStr"
        class="polygon-shape"
      />
      <rect
        v-if="mode === 'rect' && rectStart && rectEnd"
        :x="rectX"
        :y="rectY"
        :width="rectWidth"
        :height="rectHeight"
        class="rect-shape"
      />
      <circle
        v-for="(pt, idx) in polygonPoints"
        :key="idx"
        :cx="pt[0]"
        :cy="pt[1]"
        r="5"
        class="polygon-point"
        :class="{ 'first-point': idx === 0 }"
      />
      <line
        v-if="mode === 'polygon' && polygonPoints.length > 0 && hoverPoint"
        :x1="polygonPoints[polygonPoints.length - 1][0]"
        :y1="polygonPoints[polygonPoints.length - 1][1]"
        :x2="hoverPoint[0]"
        :y2="hoverPoint[1]"
        class="polygon-line-temp"
      />
    </svg>

    <div v-if="hasSelection" class="selection-info">
      <span class="info-text">
        {{ mode === 'rect' ? `矩形: ${Math.round(rectWidth)}×${Math.round(rectHeight)}` : `多边形: ${polygonPoints.length}个顶点` }}
      </span>
    </div>

    <div class="selector-controls">
      <el-button-group>
        <el-button
          size="small"
          :type="mode === 'rect' ? 'primary' : 'default'"
          @click="setMode('rect')"
        >
          <el-icon><FullScreen /></el-icon>
          框选
        </el-button>
        <el-button
          size="small"
          :type="mode === 'polygon' ? 'primary' : 'default'"
          @click="setMode('polygon')"
        >
          <el-icon><Edit /></el-icon>
          圈选
        </el-button>
      </el-button-group>
      <el-button
        v-if="hasSelection"
        size="small"
        type="danger"
        @click="clearSelection"
      >
        <el-icon><Delete /></el-icon>
        清除
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'

const props = defineProps({
  mode: {
    type: String,
    default: 'rect',
    validator: (v) => ['rect', 'polygon'].includes(v)
  },
  imageWidth: { type: Number, default: 0 },
  imageHeight: { type: Number, default: 0 },
  scale: { type: Number, default: 1 }
})

const emit = defineEmits(['selection', 'clear'])

const containerRef = ref(null)
const containerWidth = ref(0)
const containerHeight = ref(0)

const currentMode = ref(props.mode)

const isDrawing = ref(false)
const rectStart = ref(null)
const rectEnd = ref(null)
const polygonPoints = ref([])
const hoverPoint = ref(null)

watch(() => props.mode, (newMode) => {
  currentMode.value = newMode
  clearSelection()
})

const hasSelection = computed(() => {
  if (currentMode.value === 'rect') {
    return rectStart.value && rectEnd.value && rectWidth.value > 5 && rectHeight.value > 5
  }
  return polygonPoints.value.length >= 3
})

const rectX = computed(() => {
  if (!rectStart.value || !rectEnd.value) return 0
  return Math.min(rectStart.value[0], rectEnd.value[0])
})

const rectY = computed(() => {
  if (!rectStart.value || !rectEnd.value) return 0
  return Math.min(rectStart.value[1], rectEnd.value[1])
})

const rectWidth = computed(() => {
  if (!rectStart.value || !rectEnd.value) return 0
  return Math.abs(rectEnd.value[0] - rectStart.value[0])
})

const rectHeight = computed(() => {
  if (!rectStart.value || !rectEnd.value) return 0
  return Math.abs(rectEnd.value[1] - rectStart.value[1])
})

const polygonPointsStr = computed(() => {
  return polygonPoints.value.map(p => p.join(',')).join(' ')
})

function updateContainerSize() {
  if (containerRef.value) {
    const rect = containerRef.value.getBoundingClientRect()
    containerWidth.value = rect.width
    containerHeight.value = rect.height
  }
}

function getMousePos(e) {
  const rect = containerRef.value.getBoundingClientRect()
  return [
    e.clientX - rect.left,
    e.clientY - rect.top
  ]
}

function setMode(mode) {
  currentMode.value = mode
  clearSelection()
}

function clearSelection() {
  rectStart.value = null
  rectEnd.value = null
  polygonPoints.value = []
  hoverPoint.value = null
  emit('clear')
}

function onMouseDown(e) {
  if (e.button !== 0) return

  const pos = getMousePos(e)

  if (currentMode.value === 'rect') {
    isDrawing.value = true
    rectStart.value = pos
    rectEnd.value = pos
  } else if (currentMode.value === 'polygon') {
    if (polygonPoints.value.length > 0) {
      const firstPt = polygonPoints.value[0]
      const dist = Math.sqrt((pos[0] - firstPt[0]) ** 2 + (pos[1] - firstPt[1]) ** 2)
      if (dist < 15 && polygonPoints.value.length >= 3) {
        finishPolygon()
        return
      }
    }
    polygonPoints.value.push(pos)
  }
}

function onMouseMove(e) {
  const pos = getMousePos(e)
  hoverPoint.value = pos

  if (currentMode.value === 'rect' && isDrawing.value) {
    rectEnd.value = pos
  }
}

function onMouseUp(e) {
  if (currentMode.value === 'rect' && isDrawing.value) {
    isDrawing.value = false
    if (hasSelection.value) {
      emitSelection()
    }
  }
}

function onDoubleClick(e) {
  if (currentMode.value === 'polygon' && polygonPoints.value.length >= 3) {
    finishPolygon()
  }
}

function finishPolygon() {
  if (polygonPoints.value.length >= 3) {
    emitSelection()
  }
}

function onMouseLeave() {
  hoverPoint.value = null
}

function emitSelection() {
  if (currentMode.value === 'rect') {
    const x = Math.round(rectX.value / props.scale)
    const y = Math.round(rectY.value / props.scale)
    const w = Math.round(rectWidth.value / props.scale)
    const h = Math.round(rectHeight.value / props.scale)

    emit('selection', {
      type: 'rect',
      roi: [x, y, w, h]
    })
  } else {
    const scaledPoints = polygonPoints.value.map(
      ([x, y]) => [Math.round(x / props.scale), Math.round(y / props.scale)]
    )

    emit('selection', {
      type: 'polygon',
      polygon: scaledPoints
    })
  }
}

onMounted(() => {
  updateContainerSize()
  window.addEventListener('resize', updateContainerSize)
})

onUnmounted(() => {
  window.removeEventListener('resize', updateContainerSize)
})

defineExpose({
  clearSelection,
  hasSelection
})
</script>

<style lang="scss" scoped>
.region-selector {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 200;
  cursor: crosshair;
  user-select: none;
}

.selection-svg {
  position: absolute;
  top: 0;
  left: 0;
  pointer-events: none;
}

.rect-shape {
  fill: rgba(200, 169, 110, 0.2);
  stroke: #c8a96e;
  stroke-width: 2;
  stroke-dasharray: 8, 4;
  vector-effect: non-scaling-stroke;
}

.polygon-shape {
  fill: rgba(200, 169, 110, 0.2);
  stroke: #c8a96e;
  stroke-width: 2;
  stroke-dasharray: 8, 4;
  vector-effect: non-scaling-stroke;
}

.polygon-line-temp {
  stroke: rgba(200, 169, 110, 0.6);
  stroke-width: 1.5;
  stroke-dasharray: 4, 4;
  vector-effect: non-scaling-stroke;
}

.polygon-point {
  fill: #c8a96e;
  stroke: #1a1612;
  stroke-width: 2;
  vector-effect: non-scaling-stroke;

  &.first-point {
    fill: #ff6b6b;
  }
}

.selection-info {
  position: absolute;
  top: 60px;
  left: 50%;
  transform: translateX(-50%);
  padding: 6px 16px;
  background: rgba(26, 20, 16, 0.9);
  border: 1px solid rgba(200, 169, 110, 0.5);
  border-radius: 4px;
  pointer-events: none;

  .info-text {
    color: #c8a96e;
    font-size: 12px;
    font-weight: 500;
  }
}

.selector-controls {
  position: absolute;
  top: 12px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  gap: 8px;
  background: rgba(26, 20, 16, 0.95);
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid rgba(200, 169, 110, 0.3);
}
</style>
