import http from './http'
import type {
  AdminTopic,
  AuthResponse,
  Correction,
  DashboardSummary,
  DimensionAvg,
  ErrorTypeCount,
  EssayDetail,
  RecentItem,
  SettingsOut,
  TopicDetail,
  TopicListResponse,
  TopicPayload,
  TrendPoint,
  User,
} from '@/types'

/** 批改/重试接口单独放宽超时：后端单次最长 60 秒 + 重试余量 */
const AI_TIMEOUT = 62000

// ---------- 认证 ----------

export function apiRegister(payload: { username: string; password: string; email?: string | null }) {
  return http.post<AuthResponse>('/auth/register', payload).then((r) => r.data)
}

export function apiLogin(payload: { username: string; password: string }) {
  return http.post<AuthResponse>('/auth/login', payload).then((r) => r.data)
}

export function apiMe() {
  return http.get<User>('/auth/me').then((r) => r.data)
}

// ---------- 题目（学生端） ----------

export function apiGetTopics(params: { level?: string; page?: number; page_size?: number }) {
  return http.get<TopicListResponse>('/topics', { params }).then((r) => r.data)
}

export function apiGetTopic(id: number | string) {
  return http.get<TopicDetail>(`/topics/${id}`).then((r) => r.data)
}

// ---------- 作文与批改 ----------

export function apiRevise(topicId: number | string, content: string) {
  return http
    .post<Correction>(`/topics/${topicId}/revise`, { content }, { timeout: AI_TIMEOUT })
    .then((r) => r.data)
}

export function apiRegrade(essayId: number | string) {
  return http
    .post<Correction>(`/essays/${essayId}/regrade`, {}, { timeout: AI_TIMEOUT })
    .then((r) => r.data)
}

export function apiGetEssay(id: number | string) {
  return http.get<EssayDetail>(`/essays/${id}`).then((r) => r.data)
}

// ---------- 看板 ----------

export function apiDashboardSummary() {
  return http.get<DashboardSummary>('/dashboard/summary').then((r) => r.data)
}

export function apiDashboardTrend(topicId?: number) {
  return http
    .get<TrendPoint[]>('/dashboard/trend', { params: topicId ? { topic_id: topicId } : {} })
    .then((r) => r.data)
}

export function apiDashboardDimensions() {
  return http.get<DimensionAvg[]>('/dashboard/dimensions').then((r) => r.data)
}

export function apiDashboardErrorTypes() {
  return http.get<ErrorTypeCount[]>('/dashboard/error-types').then((r) => r.data)
}

export function apiDashboardRecent(limit = 5) {
  return http.get<RecentItem[]>('/dashboard/recent', { params: { limit } }).then((r) => r.data)
}

// ---------- 管理员 ----------

export function apiAdminListTopics() {
  return http.get<AdminTopic[]>('/admin/topics').then((r) => r.data)
}

export function apiAdminCreateTopic(payload: TopicPayload) {
  return http.post<AdminTopic>('/admin/topics', payload).then((r) => r.data)
}

export function apiAdminUpdateTopic(id: number, payload: TopicPayload) {
  return http.put<AdminTopic>(`/admin/topics/${id}`, payload).then((r) => r.data)
}

export function apiAdminDeactivateTopic(id: number) {
  return http.post<AdminTopic>(`/admin/topics/${id}/deactivate`).then((r) => r.data)
}

export function apiAdminActivateTopic(id: number) {
  return http.post<AdminTopic>(`/admin/topics/${id}/activate`).then((r) => r.data)
}

export function apiAdminGetSettings() {
  return http.get<SettingsOut>('/admin/settings').then((r) => r.data)
}

export function apiAdminUpdateSettings(defaultModel: string) {
  return http
    .put<SettingsOut>('/admin/settings', { default_model: defaultModel })
    .then((r) => r.data)
}
