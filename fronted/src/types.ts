export interface User {
  id: number
  username: string
  email: string | null
  display_name: string | null
  role: 'student' | 'admin' | string
  created_at: string
}

export interface AuthResponse {
  token: string
  user: User
}

export type Level = 'CET4' | 'CET6' | '考研' | 'IELTS'

export interface TopicListItem {
  id: number
  title: string
  prompt_summary: string
  level: string
  category: string | null
  min_words: number
  max_words: number
  is_answered: boolean
  best_score: number | null
}

export interface TopicListResponse {
  items: TopicListItem[]
  total: number
  page: number
  page_size: number
}

export interface TopicDetail {
  id: number
  title: string
  prompt: string
  level: string
  category: string | null
  min_words: number
  max_words: number
}

export interface AdminTopic extends TopicDetail {
  is_active: number
  created_at: string
  updated_at: string
}

export interface TopicPayload {
  title: string
  prompt: string
  level: Level
  category: string | null
  min_words: number
  max_words: number
}

export interface SettingsOut {
  default_model: 'deepseek-flash' | 'deepseek-v4-pro' | string
  allowed_models: string[]
}

export interface Dimension {
  key: string
  name: string
  score: number
  max_score: number
  comment: string | null
}

export interface SentenceError {
  sentence_index: number
  original: string
  error_type: string
  excerpt: string | null
  explanation: string | null
  suggestion: string | null
  revised_sentence: string | null
}

export interface Correction {
  id: number
  essay_id: number
  model: string
  total_score: number
  max_score: number
  band: string | null
  dimensions: Dimension[]
  overall_comment: string | null
  strengths: string[]
  weaknesses: string[]
  sentence_errors: SentenceError[]
  revised_essay: string | null
  word_count: number
  duration_ms: number | null
  created_at: string
}

export interface AttemptItem {
  essay_id: number
  attempt_no: number
  status: string
  total_score: number | null
  band: string | null
}

export interface EssayDetail {
  id: number
  topic_id: number
  topic_title: string
  attempt_no: number
  word_count: number
  status: string
  total_score: number | null
  band: string | null
  submitted_at: string | null
  created_at: string
  content: string
  updated_at: string
  correction: Correction | null
  attempts: AttemptItem[]
}

export interface DashboardSummary {
  total_corrections: number
  avg_score: number
  max_score: number
  practice_days: number
}

export interface TrendPoint {
  date: string
  essay_id: number
  total_score: number
}

export interface DimensionAvg {
  dimension_key: string
  dimension_name: string
  avg_ratio: number
}

export interface ErrorTypeCount {
  error_type: string
  count: number
}

export interface RecentItem {
  essay_id: number
  correction_id: number
  topic_id: number
  topic_title: string
  attempt_no: number
  total_score: number
  band: string | null
  created_at: string
}
