import { createRouter, createWebHashHistory, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { IS_DEMO } from '@/api/http'

const router = createRouter({
  // 静态演示版使用 hash 路由（/#/topics），任意静态托管刷新深层页面都不会 404；
  // 正常前后端分离开发/部署仍用 history 路由。
  history: IS_DEMO ? createWebHashHistory(import.meta.env.BASE_URL) : createWebHistory(import.meta.env.BASE_URL),
  scrollBehavior: () => ({ top: 0 }),
  routes: [
    {
      path: '/',
      component: () => import('@/layouts/MainLayout.vue'),
      meta: { requiresAuth: true },
      children: [
        { path: '', redirect: '/topics' },
        {
          path: 'topics',
          name: 'topics',
          component: () => import('@/views/TopicsView.vue'),
          meta: { title: '作文题目' },
        },
        {
          path: 'write/:topicId',
          name: 'write',
          component: () => import('@/views/WriteView.vue'),
          meta: { title: '写作' },
        },
        {
          path: 'essays/:essayId',
          name: 'essay',
          component: () => import('@/views/ResultView.vue'),
          meta: { title: '批改结果' },
        },
        {
          path: 'dashboard',
          name: 'dashboard',
          component: () => import('@/views/DashboardView.vue'),
          meta: { title: '学习看板' },
        },
        {
          path: 'admin/topics',
          name: 'admin-topics',
          component: () => import('@/views/AdminTopicsView.vue'),
          meta: { title: '题目管理', requiresAdmin: true },
        },
      ],
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      meta: { guestOnly: true, title: '登录' },
    },
    {
      path: '/register',
      name: 'register',
      component: () => import('@/views/RegisterView.vue'),
      meta: { guestOnly: true, title: '注册' },
    },
    { path: '/:pathMatch(.*)*', redirect: '/topics' },
  ],
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.requiresAdmin && auth.user?.role !== 'admin') {
    return { name: 'topics' }
  }
  if (to.meta.guestOnly && auth.isLoggedIn) {
    return { name: 'topics' }
  }
  return true
})

router.afterEach((to) => {
  const title = typeof to.meta.title === 'string' ? to.meta.title : ''
  document.title = title ? `${title} · 英语写作批改助手` : '英语写作批改助手'
})

export default router
