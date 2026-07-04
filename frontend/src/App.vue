<template>
  <div id="app" class="app-container">
    <router-view v-if="!isLoading" />
    <div v-else class="app-loading">
      <el-icon class="is-loading" :size="48">
        <Loading />
      </el-icon>
      <p class="loading-text">AITS 平台加载中...</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { Loading } from '@element-plus/icons-vue'

const isLoading = ref(true)

onMounted(() => {
  // Brief loading state to allow initial setup
  setTimeout(() => {
    isLoading.value = false
  }, 300)
})
</script>

<style lang="scss" scoped>
.app-container {
  width: 100%;
  height: 100vh;
  overflow: hidden;
}

.app-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);

  .el-icon {
    color: #ffffff;
  }

  .loading-text {
    margin-top: 16px;
    color: rgba(255, 255, 255, 0.9);
    font-size: 16px;
    letter-spacing: 2px;
  }
}
</style>
