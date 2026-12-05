import { createRouter, createWebHistory } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      component: () => import('@/views/login/index.vue'),
    },
    {
      path: '/',
      component: () => import('@/layouts/MainLayout.vue'),
      children: [
        { path: '', redirect: '/system/user' },
        {
          path: 'system/user',
          component: () => import('@/views/system/user/index.vue'),
        },
        {
          path: 'system/menu',
          component: () => import('@/views/system/menu/index.vue'),
        },
        {
          path: 'system/permission',
          component: () => import('@/views/system/permission/index.vue'),
        },
        {
          path: 'system/role',
          component: () => import('@/views/system/role/index.vue'),
        },
        {
          path: 'system/dict',
          component: () => import('@/views/system/dict/index.vue'),
        },
      ],
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach((to) => {
  const store = useAuthStore()
  // 已登录访问登录页 → 回首页
  if (to.path === '/login') {
    return store.token ? { path: '/' } : true
  }
  // 未登录访问管理页 → 登录页并记录回跳地址（FR-002/FR-003）
  if (!store.token) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  return true
})

export { router }
