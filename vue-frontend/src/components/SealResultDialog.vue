<template>
  <el-dialog
    v-model="visible"
    title="印章提取结果"
    width="600px"
    :close-on-click-modal="false"
    class="seal-result-dialog"
  >
    <div v-if="loading" class="loading-container">
      <el-icon class="loading-icon" :size="48"><Loading /></el-icon>
      <span class="loading-text">正在提取印章...</span>
    </div>

    <div v-else-if="sealResult" class="result-container">
      <div class="seal-preview">
        <div class="preview-wrapper">
          <img
            :src="sealPreviewUrl"
            alt="提取的印章"
            class="seal-image"
          />
        </div>
        <div class="seal-info">
          <el-descriptions :column="2" size="small">
            <el-descriptions-item label="尺寸">
              {{ sealResult.width }} × {{ sealResult.height }}
            </el-descriptions-item>
            <el-descriptions-item label="格式">
              PNG (透明背景)
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </div>
    </div>

    <div v-else-if="seals.length > 0" class="seals-list">
      <div class="list-title">历史提取的印章</div>
      <div class="seals-grid">
        <div
          v-for="seal in seals"
          :key="seal.filename"
          class="seal-item"
          @click="downloadSeal(seal.filename)"
        >
          <img
            :src="`/api-py/image/download-seal/${seal.filename}`"
            :alt="seal"
            class="seal-thumb"
          />
          <div class="seal-meta">
            {{ seal.width }}×{{ seal.height }}
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">关闭</el-button>
        <el-button
          v-if="sealResult"
          type="primary"
          @click="downloadSeal(sealResult.filename)"
        >
          <el-icon><Download /></el-icon>
          下载印章
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { imageApi } from '@/api'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  imageId: { type: String, default: '' },
  selectionData: { type: Object, default: null }
})

const emit = defineEmits(['update:modelValue'])

const visible = ref(props.modelValue)
const loading = ref(false)
const sealResult = ref(null)
const sealPreviewUrl = ref('')
const seals = ref([])

watch(() => props.modelValue, (val) => {
  visible.value = val
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

watch(() => props.selectionData, async (data) => {
  if (data && visible.value) {
    await extractSeal(data)
  }
}, { deep: true })

watch(visible, async (val) => {
  if (val) {
    sealResult.value = null
    if (props.selectionData) {
      await extractSeal(props.selectionData)
    } else {
      await loadSeals()
    }
  }
})

async function extractSeal(selection) {
  loading.value = true
  try {
    const params = {}
    if (selection.type === 'rect') {
      params.roi = selection.roi
    } else if (selection.type === 'polygon') {
      params.polygon = selection.polygon
    }

    const { data } = await imageApi.extractSeal(props.imageId, params)
    sealResult.value = data
    sealPreviewUrl.value = `/api-py/image/download-seal/${data.filename}`
    await loadSeals()
  } catch (e) {
    ElMessage.error('印章提取失败')
  } finally {
    loading.value = false
  }
}

async function loadSeals() {
  try {
    const { data } = await imageApi.listSeals(props.imageId)
    seals.value = data || []
  } catch (e) {
    console.warn('加载印章列表失败', e)
  }
}

async function downloadSeal(filename) {
  try {
    const { data } = await imageApi.downloadSeal(filename)
    const url = URL.createObjectURL(data)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('下载成功')
  } catch (e) {
    ElMessage.error('下载失败')
  }
}

function handleClose() {
  visible.value = false
}
</script>

<style lang="scss" scoped>
.seal-result-dialog {
  :deep(.el-dialog) {
    background: rgba(30, 25, 20, 0.98);
    border: 1px solid rgba(200, 169, 110, 0.3);

    .el-dialog__title {
      color: #c8a96e;
    }

    .el-dialog__headerbtn .el-dialog__close {
      color: #c8a96e;
    }
  }
}

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;

  .loading-icon {
    color: #c8a96e;
    animation: spin 1s linear infinite;
    margin-bottom: 16px;
  }

  .loading-text {
    color: #9a8a6e;
  }
}

.result-container {
  .seal-preview {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 20px;
  }

  .preview-wrapper {
    width: 200px;
    height: 200px;
    background-image:
      linear-gradient(45deg, #3a3028 25%, transparent 25%),
      linear-gradient(-45deg, #3a3028 25%, transparent 25%),
      linear-gradient(45deg, transparent 75%, #3a3028 75%),
      linear-gradient(-45deg, transparent 75%, #3a3028 75%);
    background-size: 20px 20px;
    background-position: 0 0, 0 10px, 10px -10px, -10px 0;
    border: 2px solid rgba(200, 169, 110, 0.3);
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
  }

  .seal-image {
    max-width: 100%;
    max-height: 100%;
    object-fit: contain;
  }

  .seal-info {
    width: 100%;

    :deep(.el-descriptions__label) {
      color: #9a8a6e;
      background: rgba(40, 32, 24, 0.5);
    }

    :deep(.el-descriptions__content) {
      color: #c8a96e;
      background: rgba(40, 32, 24, 0.3);
    }
  }
}

.seals-list {
  .list-title {
    color: #c8a96e;
    font-size: 14px;
    font-weight: 500;
    margin-bottom: 16px;
  }

  .seals-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
    gap: 16px;
  }

  .seal-item {
    cursor: pointer;
    transition: transform 0.2s;

    &:hover {
      transform: scale(1.05);

      .seal-thumb {
        border-color: #c8a96e;
      }
    }
  }

  .seal-thumb {
    width: 100%;
    height: 100px;
    object-fit: contain;
    background: rgba(40, 32, 24, 0.5);
    border: 1px solid rgba(200, 169, 110, 0.2);
    border-radius: 4px;
    transition: border-color 0.2s;
  }

  .seal-meta {
    text-align: center;
    color: #9a8a6e;
    font-size: 11px;
    margin-top: 4px;
  }
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
</style>
