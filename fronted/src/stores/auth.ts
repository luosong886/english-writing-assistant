import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { TOKEN_KEY, USER_KEY, setUnauthorizedHandler } from '@/api/http'
import { apiLogin, apiMe, apiRegister } from '@/api'
import type { User } from '@/types'

function readUser(): User | null {
  try {
    const raw = localStorage.getItem(USER_KEY)
    return raw ? (JSON.parse(raw) as User) : null
  } catch {
    return null
  }
}

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string>(localStorage.getItem(TOKEN_KEY) || '')
  const user = ref<User | null>(readUser())

  const isLoggedIn = computed(() => Boolean(token.value))
  const isAdmin = computed(() => user.value?.role === 'admin')
  const displayName = computed(() => user.value?.display_name || user.value?.username || '')

  function setSession(newToken: string, newUser: User) {
    token.value = newToken
    user.value = newUser
    localStorage.setItem(TOKEN_KEY, newToken)
    localStorage.setItem(USER_KEY, JSON.stringify(newUser))
  }

  function clearSession() {
    token.value = ''
    user.value = null
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  }

  async function login(username: string, password: string) {
    const res = await apiLogin({ username, password })
    setSession(res.token, res.user)
    return res.user
  }

  async function register(payload: { username: string; password: string; email?: string | null }) {
    const res = await apiRegister(payload)
    setSession(res.token, res.user)
    return res.user
  }

  async function refreshMe() {
    if (!token.value) return null
    const me = await apiMe()
    user.value = me
    localStorage.setItem(USER_KEY, JSON.stringify(me))
    return me
  }

  return {
    token,
    user,
    isLoggedIn,
    isAdmin,
    displayName,
    setSession,
    clearSession,
    login,
    register,
    refreshMe,
  }
})

/** 注册全局 401 处理（在 main.ts 中调用一次，避免 store 与 router 循环依赖） */
export function bindUnauthorizedHandler(handler: () => void) {
  setUnauthorizedHandler(handler)
}
