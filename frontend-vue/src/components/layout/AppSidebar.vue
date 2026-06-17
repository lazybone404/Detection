<template>
  <el-aside width="230px" class="app-sidebar">
    <!-- Logo 区域 -->
    <div class="sidebar-brand">
      <div class="brand-icon">
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="3"/>
          <path d="M12 2v4m0 12v4M2 12h4m12 0h4"/>
          <circle cx="5" cy="5" r="1.5"/>
          <circle cx="19" cy="5" r="1.5"/>
          <circle cx="5" cy="19" r="1.5"/>
          <circle cx="19" cy="19" r="1.5"/>
        </svg>
      </div>
      <div class="brand-text">
        <span class="brand-name">MedVision</span>
        <span class="brand-sub">医学影像平台</span>
      </div>
    </div>

    <!-- 导航 -->
    <nav class="sidebar-nav">
      <router-link
        v-for="item in navItems"
        :key="item.path"
        :to="item.path"
        :class="['nav-item', { active: isActive(item.path) }]"
      >
        <span class="nav-icon">
          <el-icon :size="18"><component :is="item.icon" /></el-icon>
        </span>
        <span class="nav-label">{{ item.label }}</span>
        <span v-if="isActive(item.path)" class="nav-indicator" />
      </router-link>
    </nav>

    <!-- 底部信息 -->
    <div class="sidebar-footer">
      <span class="footer-version">v2.0 · Vue</span>
    </div>
  </el-aside>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'
import {
  Monitor,
  Search,
  Folder,
  Setting,
  DataAnalysis
} from '@element-plus/icons-vue'

const route = useRoute()

const navItems = [
  { path: '/train', label: '模型训练', icon: Monitor },
  { path: '/infer', label: '模型推理', icon: Search },
  { path: '/dataset', label: '数据集', icon: Folder },
  { path: '/model_manage', label: '模型管理', icon: Setting },
  { path: '/metrics', label: '指标分析', icon: DataAnalysis }
]

function isActive(targetPath: string): boolean {
  if (targetPath === '/train') {
    return route.path === '/' || route.path === '/train'
  }
  return route.path === targetPath
}
</script>

<style scoped>
.app-sidebar {
  background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
  min-height: 100vh;
  position: fixed;
  left: 0;
  top: 0;
  bottom: 0;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  border-right: 1px solid rgba(255,255,255,0.06);
}

/* ===== Brand ===== */
.sidebar-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 22px 20px 18px;
  border-bottom: 1px solid rgba(255,255,255,0.08);
}

.brand-icon {
  color: #818cf8;
  display: flex;
  align-items: center;
}

.brand-text {
  display: flex;
  flex-direction: column;
}

.brand-name {
  font-size: 16px;
  font-weight: 700;
  color: #f1f5f9;
  line-height: 1.3;
  letter-spacing: 0.5px;
}

.brand-sub {
  font-size: 11px;
  color: #94a3b8;
  letter-spacing: 0.5px;
}

/* ===== Nav ===== */
.sidebar-nav {
  flex: 1;
  padding: 12px 10px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border-radius: 10px;
  text-decoration: none;
  color: #94a3b8;
  font-size: 14px;
  font-weight: 500;
  position: relative;
  transition: all 0.15s ease;
}

.nav-item:hover {
  color: #e2e8f0;
  background: rgba(255,255,255,0.06);
}

.nav-item.active {
  color: #f1f5f9;
  background: rgba(99,102,241,0.18);
  box-shadow: 0 2px 8px rgba(0,0,0,0.15);
}

.nav-icon {
  display: flex;
  align-items: center;
  width: 20px;
  justify-content: center;
}

.nav-label {
  flex: 1;
}

.nav-indicator {
  position: absolute;
  right: 8px;
  top: 50%;
  transform: translateY(-50%);
  width: 4px;
  height: 20px;
  border-radius: 2px;
  background: #818cf8;
}

/* ===== Footer ===== */
.sidebar-footer {
  padding: 14px 20px;
  border-top: 1px solid rgba(255,255,255,0.08);
  text-align: center;
}

.footer-version {
  font-size: 11px;
  color: #64748b;
  letter-spacing: 0.5px;
}
</style>
