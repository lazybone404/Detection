import { createRouter, createWebHashHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/train'
  },
  {
    path: '/train',
    name: 'Train',
    component: () => import('@/views/TrainView.vue')
  },
  {
    path: '/infer',
    name: 'Infer',
    component: () => import('@/views/InferView.vue')
  },
  {
    path: '/dataset',
    name: 'Dataset',
    component: () => import('@/views/DatasetView.vue')
  },
  {
    path: '/model_manage',
    name: 'ModelManage',
    component: () => import('@/views/ModelManageView.vue')
  },
  {
    path: '/metrics',
    name: 'Metrics',
    component: () => import('@/views/MetricsView.vue')
  }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

export default router
