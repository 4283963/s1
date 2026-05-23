<template>
  <div class="compare-workbench">
    <div class="workbench-header">
      <div class="header-info">
        <el-button text @click="$router.back()">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
        <h2 class="workbench-title">对比工作台</h2>
        <span v-if="imageRecord" class="file-name">
          {{ imageRecord.originalFilename }}
        </span>
      </div>

      <div class="header-controls">
        <el-button
          v-if="imageRecord?.processingStatus === 'UPLOADED'"
          type="primary"
          :loading="processing"
          @click="handleProcess"
        >
          开始处理
        </el-button>
        <el-button
          v-if="imageRecord?.processingStatus === 'PROCESSED'"
          type="success"
          @click="handleDownload"
        >
          <el-icon><Download /></el-icon>
          下载处理结果
        </el-button>

        <el-divider direction="vertical" />

        <el-radio-group v-model="viewMode" size="default">
          <el-radio-button value="compare">滑动对比</el-radio-button>
          <el-radio-button value="split">左右分屏</el-radio-button>
          <el-radio-button value="original">仅原图</el-radio-button>
          <el-radio-button value="processed">仅处理后</el-radio-button>
        </el-radio-group>

        <el-divider direction="vertical" />

        <el-button
          :type="sealMode ? 'warning' : 'default'"
          @click="toggleSealMode"
        >
          <el-icon><MagicStick /></el-icon>
          {{ sealMode ? '取消提取' : '提取印章' }}
        </el-button>

        <el-dropdown
          v-if="sealMode"
          trigger="click"
          @command="setSelectionMode"
        >
          <el-button>
            {{ selectionMode === 'rect' ? '框选' : '圈选' }}
            <el-icon><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="rect">
                <el-icon><FullScreen /></el-icon>
                矩形框选
              </el-dropdown-item>
              <el-dropdown-item command="polygon">
                <el-icon><Edit /></el-icon>
                多边形圈选
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <el-button
          v-if="sealMode"
          type="info"
          @click="clearSelection"
        >
          <el-icon><Delete /></el-icon>
          清除选区
        </el-button>
      </div>
    </div>

    <div v-if="imageRecord?.processingStatus === 'PROCESSED'" class="viewer-container">
      <div v-if="viewMode === 'compare'" class="compare-slider-container" ref="compareContainerRef">
        <div class="compare-layer compare-layer-original">
          <TileViewer
            ref="originalViewerRef"
            :image-id="imageId"
            :original="true"
            :tile-size="tileSize"
          />
        </div>
        <div class="compare-layer compare-layer-processed">
          <div
            class="compare-clip"
            :style="{ width: sliderPosition + '%' }"
          >
            <TileViewer
              ref="processedViewerRef"
              :image-id="imageId"
              :original="false"
              :tile-size="tileSize"
            />
          </div>
        </div>
        <div
          class="compare-divider"
          :style="{ left: sliderPosition + '%' }"
          @mousedown="startDrag"
          @touchstart="startDrag"
        >
          <div class="compare-handle">
            <el-icon :size="20"><DArrowLeft /></el-icon>
            <el-icon :size="20"><DArrowRight /></el-icon>
          </div>
        </div>
        <div class="compare-labels">
          <div class="label-original">原图</div>
          <div class="label-processed">处理后</div>
        </div>

        <RegionSelector
          v-if="sealMode"
          ref="regionSelectorRef"
          :mode="selectionMode"
          :image-width="imageWidth"
          :image-height="imageHeight"
          :scale="currentScale"
          @selection="handleSelection"
          @clear="handleClearSelection"
        />
      </div>

      <div v-else-if="viewMode === 'split'" class="split-container">
        <div class="split-pane">
          <div class="pane-label">原图</div>
          <TileViewer
            ref="originalViewerRef"
            :image-id="imageId"
            :original="true"
            :tile-size="tileSize"
          />
        </div>
        <div class="split-divider" />
        <div class="split-pane">
          <div class="pane-label">处理后</div>
          <TileViewer
            ref="processedViewerRef"
            :image-id="imageId"
            :original="false"
            :tile-size="tileSize"
          />
          <RegionSelector
            v-if="sealMode"
            ref="regionSelectorRef"
            :mode="selectionMode"
            :image-width="imageWidth"
            :image-height="imageHeight"
            :scale="currentScale"
            @selection="handleSelection"
            @clear="handleClearSelection"
          />
        </div>
      </div>

      <div v-else-if="viewMode === 'original'" class="single-container">
        <TileViewer
          ref="originalViewerRef"
          :image-id="imageId"
          :original="true"
          :tile-size="tileSize"
        />
        <RegionSelector
          v-if="sealMode"
          ref="regionSelectorRef"
          :mode="selectionMode"
          :image-width="imageWidth"
          :image-height="imageHeight"
          :scale="currentScale"
          @selection="handleSelection"
          @clear="handleClearSelection"
        />
      </div>

      <div v-else class="single-container">
        <TileViewer
          ref="processedViewerRef"
          :image-id="imageId"
          :original="false"
          :tile-size="tileSize"
        />
        <RegionSelector
          v-if="sealMode"
          ref="regionSelectorRef"
          :mode="selectionMode"
          :image-width="imageWidth"
          :image-height="imageHeight"
          :scale="currentScale"
          @selection="handleSelection"
          @clear="handleClearSelection"
        />
      </div>
    </div>

    <div v-else-if="imageRecord?.processingStatus === 'UPLOADED'" class="empty-state">
      <el-empty description="该扫描件尚未处理，请点击「开始处理」按钮">
        <el-button type="primary" :loading="processing" @click="handleProcess">
          开始处理
        </el-button>
      </el-empty>
    </div>

    <div v-else-if="imageRecord?.processingStatus === 'PROCESSING'" class="empty-state">
      <el-empty description="正在处理中，请稍候...">
        <el-icon class="loading-icon" :size="48"><Loading /></el-icon>
      </el-empty>
    </div>

    <div v-else class="empty-state">
      <el-empty description="加载中..." />
    </div>

    <SealResultDialog
      v-model="showSealDialog"
      :image-id="imageId"
      :selection-data="currentSelection"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { imageApi } from '@/api'
import TileViewer from '@/components/TileViewer.vue'
import RegionSelector from '@/components/RegionSelector.vue'
import SealResultDialog from '@/components/SealResultDialog.vue'

const route = useRoute()
const imageId = ref(route.params.imageId)
const imageRecord = ref(null)
const processing = ref(false)
const viewMode = ref('compare')
const tileSize = ref(256)
const imageWidth = ref(0)
const imageHeight = ref(0)
const currentScale = ref(1)

const originalViewerRef = ref(null)
const processedViewerRef = ref(null)
const compareContainerRef = ref(null)
const regionSelectorRef = ref(null)

const sliderPosition = ref(50)
const isDragging = ref(false)

const sealMode = ref(false)
const selectionMode = ref('rect')
const currentSelection = ref(null)
const showSealDialog = ref(false)

let rafId = null

onMounted(() => {
  loadImageInfo()
  loadTilesMeta()
  window.addEventListener('mousemove', onDrag, { passive: false })
  window.addEventListener('mouseup', stopDrag)
  window.addEventListener('touchmove', onDrag, { passive: false })
  window.addEventListener('touchend', stopDrag)
})

onUnmounted(() => {
  window.removeEventListener('mousemove', onDrag)
  window.removeEventListener('mouseup', stopDrag)
  window.removeEventListener('touchmove', onDrag)
  window.removeEventListener('touchend', stopDrag)
  if (rafId) {
    cancelAnimationFrame(rafId)
  }
})

async function loadImageInfo() {
  try {
    const { data } = await imageApi.get(imageId.value)
    imageRecord.value = data
    imageWidth.value = data.width || 0
    imageHeight.value = data.height || 0
  } catch (e) {
    ElMessage.error('加载图片信息失败')
  }
}

async function loadTilesMeta() {
  try {
    const { data } = await imageApi.getTilesMeta(imageId.value)
    tileSize.value = data.tileSize || 256
  } catch (e) {
    console.warn('加载瓦片元数据失败', e)
  }
}

function startDrag(e) {
  if (sealMode.value) return
  isDragging.value = true
  e.preventDefault()
}

function stopDrag() {
  isDragging.value = false
}

function onDrag(e) {
  if (!isDragging.value || !compareContainerRef.value) return
  if (sealMode.value) return

  if (rafId) return
  rafId = requestAnimationFrame(() => {
    rafId = null

    const container = compareContainerRef.value
    const rect = container.getBoundingClientRect()

    let clientX
    if (e.touches && e.touches.length > 0) {
      clientX = e.touches[0].clientX
    } else {
      clientX = e.clientX
    }

    const x = clientX - rect.left
    const percent = Math.max(0, Math.min(100, (x / rect.width) * 100))
    sliderPosition.value = percent
  })
}

async function handleProcess() {
  processing.value = true
  try {
    await imageApi.process(imageId.value, {})
    ElMessage.success('处理完成')
    loadImageInfo()
  } catch (e) {
    ElMessage.error('处理失败')
  } finally {
    processing.value = false
  }
}

async function handleDownload() {
  try {
    const { data } = await imageApi.downloadProcessed(imageId.value)
    const url = URL.createObjectURL(data)
    const a = document.createElement('a')
    a.href = url
    a.download = `${imageId.value}_processed.jpg`
    a.click()
    URL.revokeObjectURL(url)
  } catch (e) {
    ElMessage.error('下载失败')
  }
}

function toggleSealMode() {
  sealMode.value = !sealMode.value
  if (!sealMode.value) {
    clearSelection()
  }
}

function setSelectionMode(mode) {
  selectionMode.value = mode
  clearSelection()
}

function clearSelection() {
  currentSelection.value = null
  if (regionSelectorRef.value) {
    regionSelectorRef.value.clearSelection()
  }
}

function handleSelection(selection) {
  currentSelection.value = selection
  showSealDialog.value = true
}

function handleClearSelection() {
  currentSelection.value = null
}
</script>

<style lang="scss" scoped>
.compare-workbench {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 120px);
}

.workbench-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  background: rgba(30, 25, 20, 0.9);
  border: 1px solid rgba(200, 169, 110, 0.3);
  border-radius: 8px;
  margin-bottom: 16px;

  .header-info {
    display: flex;
    align-items: center;
    gap: 16px;

    .workbench-title {
      font-size: 18px;
      color: #c8a96e;
      margin: 0;
    }

    .file-name {
      color: #9a8a6e;
      font-size: 14px;
    }
  }

  .header-controls {
    display: flex;
    align-items: center;
    gap: 12px;
  }
}

.viewer-container {
  flex: 1;
  display: flex;
  background: rgba(20, 16, 12, 0.9);
  border: 1px solid rgba(200, 169, 110, 0.3);
  border-radius: 8px;
  overflow: hidden;
  min-height: 400px;
  position: relative;
}

.compare-slider-container {
  flex: 1;
  position: relative;
  overflow: hidden;
  cursor: default;

  .compare-layer {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    overflow: hidden;
  }

  .compare-layer-processed {
    .compare-clip {
      width: 100%;
      height: 100%;
      overflow: hidden;
    }
  }

  .compare-divider {
    position: absolute;
    top: 0;
    bottom: 0;
    width: 4px;
    background: linear-gradient(
      to right,
      transparent 0%,
      rgba(200, 169, 110, 0.8) 20%,
      rgba(200, 169, 110, 1) 50%,
      rgba(200, 169, 110, 0.8) 80%,
      transparent 100%
    );
    cursor: ew-resize;
    z-index: 100;
    transform: translateX(-2px);
    box-shadow: 0 0 20px rgba(200, 169, 110, 0.5);
    transition: box-shadow 0.2s;

    &:hover {
      box-shadow: 0 0 30px rgba(200, 169, 110, 0.8);

      .compare-handle {
        transform: translateY(-50%) scale(1.1);
      }
    }
  }

  .compare-handle {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    display: flex;
    align-items: center;
    justify-content: center;
    width: 48px;
    height: 48px;
    background: rgba(200, 169, 110, 0.95);
    border-radius: 50%;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
    color: #1a1612;
    gap: 2px;
    transition: transform 0.2s;
    user-select: none;
  }

  .compare-labels {
    position: absolute;
    top: 12px;
    left: 12px;
    right: 12px;
    display: flex;
    justify-content: space-between;
    pointer-events: none;
    z-index: 50;

    .label-original,
    .label-processed {
      padding: 4px 12px;
      background: rgba(200, 169, 110, 0.85);
      color: #1a1612;
      font-size: 12px;
      font-weight: 600;
      border-radius: 4px;
    }
  }
}

.split-container {
  flex: 1;
  display: flex;

  .split-pane {
    flex: 1;
    position: relative;
    display: flex;
    flex-direction: column;

    .pane-label {
      position: absolute;
      top: 12px;
      left: 12px;
      z-index: 10;
      padding: 4px 12px;
      background: rgba(200, 169, 110, 0.85);
      color: #1a1612;
      font-size: 12px;
      font-weight: 600;
      border-radius: 4px;
    }
  }

  .split-divider {
    width: 2px;
    background: rgba(200, 169, 110, 0.5);
  }
}

.single-container {
  flex: 1;
  display: flex;
  position: relative;
}

.empty-state {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(20, 16, 12, 0.9);
  border: 1px solid rgba(200, 169, 110, 0.3);
  border-radius: 8px;

  :deep(.el-empty__description) {
    color: #9a8a6e;
  }

  .loading-icon {
    color: #c8a96e;
    animation: spin 1s linear infinite;
  }
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
</style>
