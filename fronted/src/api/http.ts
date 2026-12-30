import axios, { AxiosError } from 'axios'
import type { InternalAxiosRequestConfig } from 'axios'
import { demoRequest } from './demo'

export const TOKEN_KEY = 'ew_token'
export const USER_KEY = 'ew_user'
/** 静态演示模式：构建时设置 VITE_DEMO_MODE=true，接口请求走浏览器本地模拟数据 */
export const IS_DEMO = import.meta.env.VITE_DEMO_MODE === 'true'

const http = axios.create({
  baseURL: '/api',
  timeout: 15000,
  ...(IS_DEMO ? { adapter: demoRequest } : {}),
})

http.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

let onUnauthorized: (() => void) | null = null

export function setUnauthorizedHandler(handler: () => void) {
  onUnauthorized = handler
}

http.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      const url = error.config?.url ?? ''
      // 登录/注册接口的 401 是凭证错误，由页面自己展示，不触发全局跳转
      const isAuthCall = url.includes('/auth/login') || url.includes('/auth/register')
      if (!isAuthCall) {
        onUnauthorized?.()
      }
    }
    return Promise.reject(error)
  },
)

/** 从 axios 错误中提取可读的中文提示。 */
export function getErrorMessage(error: unknown, fallback = '操作失败，请稍后重试'): string {
  if (axios.isAxiosError(error)) {
    if (error.code === 'ECONNABORTED') {
      return '请求超时，请稍后重试'
    }
    const data = error.response?.data as { detail?: unknown } | undefined
    const detail = data?.detail
    if (typeof detail === 'string' && detail.trim()) {
      return detail
    }
    if (Array.isArray(detail)) {
      const msgs = detail
        .map((item) => {
          if (item && typeof item === 'object' && 'msg' in item) {
            return String((item as { msg: unknown }).msg)
          }
          return ''
        })
        .filter(Boolean)
      if (msgs.length) return msgs.join('；')
    }
    if (!error.response) {
      return '无法连接服务器，请确认后端已启动'
    }
    if (error.response.status >= 500) {
      return '服务器开小差了，请稍后重试'
    }
  }
  if (error instanceof Error && error.message) {
    return error.message
  }
  return fallback
}

export default http
