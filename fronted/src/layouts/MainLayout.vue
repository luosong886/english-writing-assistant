<script setup lang="ts">
import { onMounted } from 'vue'
import { RouterLink, RouterView, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

onMounted(async () => {
  // 刷新页面后用 token 重新拉取用户信息，保证角色与登录态一致
  if (!auth.token) return
  try {
    await auth.refreshMe()
  } catch {
    // 401 由全局拦截器处理；网络错误不强制退出
  }
})

function logout() {
  auth.clearSession()
  ElMessage.success('已退出登录')
  router.push({ name: 'login' })
}
</script>

<template>
  <div class="layout">
    <header class="topbar">
      <div class="topbar-inner">
        <RouterLink to="/topics" class="brand">
          <span class="brand-seal serif">写</span>
          <span class="brand-text">
            <span class="brand-title serif">英语写作批改助手</span>
            <span class="brand-sub">Writing Studio</span>
          </span>
        </RouterLink>

        <nav class="nav">
          <RouterLink to="/topics" class="nav-link" active-class="is-active">作文题目</RouterLink>
          <RouterLink to="/dashboard" class="nav-link" active-class="is-active">学习看板</RouterLink>
          <RouterLink
            v-if="auth.isAdmin"
            to="/admin/topics"
            class="nav-link"
            active-class="is-active"
          >
            题目管理
          </RouterLink>
        </nav>

        <div class="account">
          <span class="account-name">{{ auth.displayName }}</span>
          <span class="role-chip" :class="{ 'is-admin': auth.isAdmin }">
            {{ auth.isAdmin ? '管理员' : '学生' }}
          </span>
          <el-button text size="small" class="logout-btn" @click="logout">退出</el-button>
        </div>
      </div>
    </header>

    <main class="content">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
.layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 20;
  background: rgba(255, 255, 255, 0.94);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--rule);
}

.topbar-inner {
  width: min(1160px, 100% - 48px);
  margin: 0 auto;
  height: 68px;
  display: flex;
  align-items: center;
  gap: 36px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  color: inherit;
  text-decoration: none;
  flex-shrink: 0;
}

.brand:hover {
  text-decoration: none;
}

.brand-seal {
  width: 38px;
  height: 38px;
  display: grid;
  place-items: center;
  background: var(--navy);
  color: #fff;
  font-size: 20px;
  border-radius: 9px;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.25);
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.brand-title {
  font-size: 18px;
  color: var(--ink);
  letter-spacing: 0.02em;
}

.brand-sub {
  font-size: 11px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--muted);
}

.nav {
  display: flex;
  align-items: center;
  gap: 6px;
  flex: 1;
}

.nav-link {
  position: relative;
  padding: 8px 14px;
  color: var(--body);
  font-size: 14.5px;
  font-weight: 500;
  border-radius: 8px;
  text-decoration: none;
  transition: background 0.15s ease, color 0.15s ease;
}

.nav-link:hover {
  background: var(--navy-soft);
  color: var(--navy);
  text-decoration: none;
}

.nav-link.is-active {
  color: var(--navy);
  font-weight: 600;
}

.nav-link.is-active::after {
  content: '';
  position: absolute;
  left: 14px;
  right: 14px;
  bottom: 1px;
  height: 2px;
  border-radius: 2px;
  background: var(--navy);
}

.account {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}

.account-name {
  font-size: 14px;
  color: var(--ink);
  font-weight: 500;
  max-width: 140px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.role-chip {
  font-size: 11.5px;
  padding: 2px 9px;
  border-radius: 999px;
  background: var(--navy-soft);
  color: var(--navy);
  border: 1px solid var(--navy-line);
}

.role-chip.is-admin {
  background: #fdf3e3;
  color: #8a4b06;
  border-color: #f0d9b5;
}

.logout-btn {
  color: var(--muted);
}

.content {
  flex: 1;
}

@media (max-width: 860px) {
  .topbar-inner {
    width: min(1160px, 100% - 28px);
    height: auto;
    min-height: 60px;
    flex-wrap: wrap;
    gap: 8px 16px;
    padding: 10px 0;
  }

  .nav {
    order: 3;
    flex-basis: 100%;
    overflow-x: auto;
  }

  .brand-sub {
    display: none;
  }

  .account {
    margin-left: auto;
  }
}
</style>
