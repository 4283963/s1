<template>
  <el-container class="app-container">
    <el-header class="app-header">
      <div class="header-left">
        <el-icon :size="28" color="#c8a96e"><Document /></el-icon>
        <span class="app-title">古籍残卷修复工作台</span>
      </div>
      <el-menu
        mode="horizontal"
        :router="true"
        :default-active="activeMenu"
        class="app-menu"
        background-color="transparent"
        text-color="#e8dcc4"
        active-text-color="#c8a96e"
      >
        <el-menu-item index="/">
          <el-icon><Picture /></el-icon>
          <span>图片列表</span>
        </el-menu-item>
        <el-menu-item index="/upload">
          <el-icon><Upload /></el-icon>
          <span>上传扫描件</span>
        </el-menu-item>
      </el-menu>
    </el-header>
    <el-main class="app-main">
      <router-view />
    </el-main>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const activeMenu = computed(() => route.path)
</script>

<style lang="scss">
.app-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #1a1612 0%, #2a2018 100%);
}

.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: rgba(26, 22, 18, 0.95);
  border-bottom: 2px solid #c8a96e;
  padding: 0 24px;

  .header-left {
    display: flex;
    align-items: center;
    gap: 12px;

    .app-title {
      font-size: 20px;
      font-weight: 600;
      color: #c8a96e;
      letter-spacing: 2px;
    }
  }
}

.app-menu {
  border: none;
  flex: 1;
  margin-left: 40px;
}

.app-main {
  padding: 24px;
}
</style>
