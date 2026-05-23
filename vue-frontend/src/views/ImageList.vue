<template>
  <div class="image-list-page">
    <div class="page-header">
      <h2 class="page-title">扫描件管理</h2>
      <el-button type="primary" @click="$router.push('/upload')">
        <el-icon><Upload /></el-icon>
        上传扫描件
      </el-button>
    </div>

    <el-table
      :data="images"
      v-loading="loading"
      class="image-table"
      stripe
      style="width: 100%"
    >
      <el-table-column prop="originalFilename" label="文件名" min-width="200" />
      <el-table-column label="所属古籍" min-width="150">
        <template #default="{ row }">
          {{ row.bookName || '—' }}
          <template v-if="row.volumeNumber">· 卷{{ row.volumeNumber }}</template>
          <template v-if="row.pageNumber">· 第{{ row.pageNumber }}页</template>
        </template>
      </el-table-column>
      <el-table-column label="尺寸" width="120">
        <template #default="{ row }">
          {{ row.width }} × {{ row.height }}
        </template>
      </el-table-column>
      <el-table-column label="处理状态" width="120">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.processingStatus)">
            {{ statusText(row.processingStatus) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="uploadedAt" label="上传时间" width="180">
        <template #default="{ row }">
          {{ formatDate(row.uploadedAt) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="280" fixed="right">
        <template #default="{ row }">
          <el-button
            v-if="row.processingStatus === 'UPLOADED'"
            type="primary"
            size="small"
            @click="handleProcess(row)"
          >
            开始处理
          </el-button>
          <el-button
            type="success"
            size="small"
            @click="$router.push(`/compare/${row.imageId}`)"
            :disabled="row.processingStatus !== 'PROCESSED'"
          >
            对比查看
          </el-button>
          <el-button
            type="danger"
            size="small"
            @click="handleDelete(row)"
          >
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useImageStore } from '@/stores/image'
import { imageApi } from '@/api'

const store = useImageStore()
const images = ref([])
const loading = ref(false)

onMounted(() => {
  loadImages()
})

async function loadImages() {
  loading.value = true
  try {
    await store.fetchImages()
    images.value = store.images
  } finally {
    loading.value = false
  }
}

async function handleProcess(row) {
  try {
    await ElMessageBox.confirm(
      '确定要对该扫描件执行去底色和对比度增强处理吗？',
      '图像处理',
      { confirmButtonText: '开始处理', cancelButtonText: '取消', type: 'info' }
    )
    await store.processImage(row.imageId, {})
    ElMessage.success('图像处理完成')
    loadImages()
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('图像处理失败')
    }
  }
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(
      `确定要删除「${row.originalFilename}」吗？此操作不可恢复。`,
      '删除确认',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' }
    )
    await store.deleteImage(row.imageId)
    ElMessage.success('删除成功')
    loadImages()
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

function statusTagType(status) {
  const map = {
    UPLOADED: 'info',
    PROCESSING: 'warning',
    PROCESSED: 'success',
    FAILED: 'danger'
  }
  return map[status] || 'info'
}

function statusText(status) {
  const map = {
    UPLOADED: '待处理',
    PROCESSING: '处理中',
    PROCESSED: '已处理',
    FAILED: '处理失败'
  }
  return map[status] || status
}

function formatDate(dateStr) {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleString('zh-CN')
}
</script>

<style lang="scss" scoped>
.image-list-page {
  .page-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 24px;

    .page-title {
      font-size: 22px;
      color: #c8a96e;
      margin: 0;
      letter-spacing: 1px;
    }
  }
}

.image-table {
  background: rgba(30, 25, 20, 0.8);
  border-radius: 8px;

  :deep(.el-table__header th) {
    background: rgba(40, 32, 24, 0.9) !important;
    color: #c8a96e !important;
  }

  :deep(.el-table__row) {
    background: transparent !important;
    color: #e8dcc4 !important;
  }

  :deep(.el-table__row--striped td) {
    background: rgba(40, 32, 24, 0.3) !important;
  }
}
</style>
