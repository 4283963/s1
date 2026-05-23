<template>
  <div class="upload-page">
    <div class="page-header">
      <h2 class="page-title">上传古籍扫描件</h2>
    </div>

    <el-row :gutter="24">
      <el-col :span="12">
        <el-card class="upload-card">
          <template #header>
            <span class="card-title">文件上传</span>
          </template>

          <el-upload
            class="upload-area"
            drag
            :auto-upload="false"
            :limit="1"
            :on-change="handleFileChange"
            :show-file-list="false"
            accept=".jpg,.jpeg,.png,.tif,.tiff,.bmp"
          >
            <el-icon class="upload-icon"><UploadFilled /></el-icon>
            <div class="upload-text">
              将扫描件拖到此处，或<em>点击上传</em>
            </div>
            <template #tip>
              <div class="upload-tip">
                支持 JPG / PNG / TIFF / BMP 格式，单文件建议不超过 100MB
              </div>
            </template>
          </el-upload>

          <div v-if="selectedFile" class="file-info">
            <el-icon><Document /></el-icon>
            <span class="file-name">{{ selectedFile.name }}</span>
            <span class="file-size">({{ formatSize(selectedFile.size) }})</span>
          </div>
        </el-card>
      </el-col>

      <el-col :span="12">
        <el-card class="upload-card">
          <template #header>
            <span class="card-title">元数据登记</span>
          </template>

          <el-form :model="metadata" label-width="100px" label-position="left">
            <el-form-item label="古籍名称">
              <el-input
                v-model="metadata.bookName"
                placeholder="如：四库全书"
                clearable
              />
            </el-form-item>
            <el-form-item label="卷号">
              <el-input
                v-model="metadata.volumeNumber"
                placeholder="如：甲"
                clearable
              />
            </el-form-item>
            <el-form-item label="页码">
              <el-input-number
                v-model="metadata.pageNumber"
                :min="1"
                placeholder="页码"
              />
            </el-form-item>
            <el-form-item label="备注">
              <el-input
                v-model="metadata.description"
                type="textarea"
                :rows="3"
                placeholder="可填写残损情况、出处等信息"
              />
            </el-form-item>
          </el-form>

          <el-button
            type="primary"
            size="large"
            class="submit-btn"
            :loading="uploading"
            :disabled="!selectedFile"
            @click="handleUpload"
          >
            上传并保存
          </el-button>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useImageStore } from '@/stores/image'

const router = useRouter()
const store = useImageStore()

const selectedFile = ref(null)
const uploading = ref(false)
const metadata = reactive({
  bookName: '',
  volumeNumber: '',
  pageNumber: null,
  description: ''
})

function handleFileChange(file) {
  selectedFile.value = file.raw
}

async function handleUpload() {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择要上传的文件')
    return
  }

  uploading.value = true
  try {
    const result = await store.uploadImage(selectedFile.value, {
      bookName: metadata.bookName || undefined,
      volumeNumber: metadata.volumeNumber || undefined,
      pageNumber: metadata.pageNumber || undefined,
      description: metadata.description || undefined
    })
    ElMessage.success(`上传成功：${result.originalFilename}`)
    router.push('/')
  } catch (e) {
    ElMessage.error('上传失败：' + (e.response?.data?.detail || e.message))
  } finally {
    uploading.value = false
  }
}

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}
</script>

<style lang="scss" scoped>
.upload-page {
  .page-header {
    margin-bottom: 24px;

    .page-title {
      font-size: 22px;
      color: #c8a96e;
      margin: 0;
      letter-spacing: 1px;
    }
  }
}

.upload-card {
  background: rgba(30, 25, 20, 0.8);
  border: 1px solid rgba(200, 169, 110, 0.3);
  border-radius: 8px;

  :deep(.el-card__header) {
    background: rgba(40, 32, 24, 0.6);
    border-bottom: 1px solid rgba(200, 169, 110, 0.2);
  }

  .card-title {
    color: #c8a96e;
    font-weight: 600;
  }
}

.upload-area {
  :deep(.el-upload-dragger) {
    background: rgba(40, 32, 24, 0.4);
    border: 2px dashed rgba(200, 169, 110, 0.4);
    border-radius: 8px;
    padding: 40px 20px;

    &:hover {
      border-color: #c8a96e;
      background: rgba(200, 169, 110, 0.1);
    }
  }

  .upload-icon {
    font-size: 48px;
    color: #c8a96e;
  }

  .upload-text {
    margin-top: 12px;
    color: #e8dcc4;

    em {
      color: #c8a96e;
      font-style: normal;
    }
  }

  .upload-tip {
    color: #9a8a6e;
    font-size: 12px;
    margin-top: 8px;
  }
}

.file-info {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 16px;
  padding: 12px;
  background: rgba(200, 169, 110, 0.1);
  border-radius: 6px;
  color: #c8a96e;

  .file-name {
    color: #e8dcc4;
    font-weight: 500;
  }

  .file-size {
    color: #9a8a6e;
    font-size: 12px;
  }
}

.submit-btn {
  width: 100%;
  margin-top: 16px;
}
</style>
