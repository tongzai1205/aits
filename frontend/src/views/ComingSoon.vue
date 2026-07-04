<template>
  <div class="coming-soon-page">
    <div class="coming-soon-content">
      <el-icon :size="80" color="var(--primary-color)">
        <SetUp />
      </el-icon>
      <h2 class="coming-soon-title">功能开发中</h2>
      <p class="coming-soon-desc">
        {{ pageTitle }}功能正在紧张开发中，敬请期待！
      </p>
      <div class="coming-soon-features">
        <el-tag
          v-for="feature in features"
          :key="feature"
          size="large"
          effect="plain"
          class="feature-tag"
        >
          {{ feature }}
        </el-tag>
      </div>
      <el-button type="primary" size="large" @click="$router.push('/dashboard')">
        <el-icon><HomeFilled /></el-icon>
        返回首页
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { SetUp, HomeFilled } from '@element-plus/icons-vue'

const route = useRoute()

const pageTitle = computed(() => route.meta.title || '该')

const featureMap = {
  'API测试': ['接口管理', '用例自动生成', '批量执行', '测试报告'],
  'Web测试': ['页面元素定位', 'UI自动化', '截图对比', '兼容性测试'],
  '定时任务': ['定时执行', 'CI/CD集成', '通知提醒', '执行历史'],
}

const features = computed(() => featureMap[route.meta.title] || ['更多功能即将上线'])
</script>

<style lang="scss" scoped>
.coming-soon-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: calc(100vh - var(--header-height) - 40px);
}

.coming-soon-content {
  text-align: center;
  padding: 60px 40px;
  background: var(--bg-white);
  border-radius: var(--radius-large);
  box-shadow: var(--shadow-card);
  max-width: 520px;
}

.coming-soon-title {
  font-size: 24px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 24px 0 12px;
}

.coming-soon-desc {
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 24px;
}

.coming-soon-features {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  margin-bottom: 32px;

  .feature-tag {
    font-size: 13px;
  }
}
</style>
