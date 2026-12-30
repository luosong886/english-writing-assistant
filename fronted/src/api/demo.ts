/**
 * 静态演示模式（VITE_DEMO_MODE=true 时启用）：
 * 用浏览器本地数据模拟后端全部接口，供纯静态托管环境展示完整页面与交互。
 * 不连接真实后端，也不调用 DeepSeek；批改结果为内置示例数据。
 */
import { AxiosError } from 'axios'
import type { AxiosResponse, InternalAxiosRequestConfig } from 'axios'
import type {
  AdminTopic,
  AuthResponse,
  Correction,
  DashboardSummary,
  Dimension,
  DimensionAvg,
  ErrorTypeCount,
  EssayDetail,
  RecentItem,
  SentenceError,
  SettingsOut,
  TopicDetail,
  TopicListItem,
  TopicListResponse,
  TrendPoint,
  User,
} from '@/types'

const DB_KEY = 'ew_demo_db_v1'
const ALLOWED_MODELS = ['deepseek-flash', 'deepseek-v4-pro']

interface DemoSeedTopic {
  title: string
  prompt: string
  level: string
  category: string
  min_words: number
  max_words: number
}

const SEED_TOPICS: DemoSeedTopic[] = [
  {
    title: 'The Importance of Learning from Mistakes',
    prompt:
      'Directions: For this part, you are allowed 30 minutes to write an essay on "The Importance of Learning from Mistakes". You should write at least 120 words but no more than 180 words. In your essay, you should: 1) explain why learning from mistakes matters; 2) give one example from your own study or life; 3) state what you have learned from it.',
    level: 'CET4',
    category: '议论文',
    min_words: 120,
    max_words: 180,
  },
  {
    title: 'A Letter to a Friend About Choosing a Major',
    prompt:
      'Directions: Suppose your friend Li Ming is unsure about which major to choose at university. Write a letter to him to give your advice. You should write at least 100 words but no more than 150 words. In your letter, you should: 1) show your understanding of his situation; 2) give your suggestions with reasons; 3) offer your encouragement. Do not use your real name.',
    level: 'CET4',
    category: '书信',
    min_words: 100,
    max_words: 150,
  },
  {
    title: 'How to Stay Healthy in College',
    prompt:
      'Directions: For this part, you are allowed 30 minutes to write a short essay on "How to Stay Healthy in College". You should write at least 100 words but no more than 160 words. Your essay should cover at least three aspects such as diet, exercise and sleep, and give practical suggestions to college students.',
    level: 'CET4',
    category: '说明文',
    min_words: 100,
    max_words: 160,
  },
  {
    title: 'The Impact of Artificial Intelligence on Employment',
    prompt:
      'Directions: For this part, you are allowed 30 minutes to write an essay on "The Impact of Artificial Intelligence on Employment". You should write at least 150 words but no more than 200 words. In your essay, you should: 1) describe how AI is changing the job market; 2) discuss both positive and negative effects on workers; 3) suggest how young people should prepare for these changes.',
    level: 'CET6',
    category: '议论文',
    min_words: 150,
    max_words: 200,
  },
  {
    title: 'Should University Students Take Part-time Jobs?',
    prompt:
      'Directions: For this part, you are allowed 30 minutes to write an essay on the topic "Should University Students Take Part-time Jobs?". You should write at least 150 words but no more than 200 words. You should state your opinion clearly and support it with at least two reasons and one example.',
    level: 'CET6',
    category: '议论文',
    min_words: 150,
    max_words: 200,
  },
  {
    title: 'A Letter of Complaint About an Online Course',
    prompt:
      'Directions: Suppose you bought an online English course, but the videos often failed to play and the teacher did not answer your questions. Write a letter of complaint to the course platform. You should write at least 120 words but no more than 180 words. In your letter, you should: 1) state the problem clearly; 2) describe the inconvenience it caused you; 3) ask for a solution.',
    level: 'CET6',
    category: '应用文',
    min_words: 120,
    max_words: 180,
  },
  {
    title: "College Students' Reading Habits (Chart Description)",
    prompt:
      'Directions: Write an essay based on the following chart. The chart shows that, in a survey of 1,000 college students, 62% read mainly on mobile phones, 28% prefer paper books, and 10% listen to audiobooks. In your essay, you should: 1) interpret the chart; 2) analyze the possible reasons for the change; 3) give your comments. You should write about 160-200 words.',
    level: '考研',
    category: '图表描述',
    min_words: 160,
    max_words: 200,
  },
  {
    title: 'On Perseverance',
    prompt:
      'Directions: Write an essay of 160-200 words based on the following saying: "Where there is a will, there is a way." In your essay, you should: 1) explain the meaning of the saying; 2) illustrate it with an example; 3) conclude with your own understanding of perseverance.',
    level: '考研',
    category: '议论文',
    min_words: 160,
    max_words: 200,
  },
  {
    title: 'IELTS Task 1: International Students in Australia',
    prompt:
      'The line graph below shows the number of international students studying in Australia from 2010 to 2020, broken down by region: Asia, Europe and the Americas. Summarise the information by selecting and reporting the main features, and make comparisons where relevant. Write at least 150 words.',
    level: 'IELTS',
    category: '图表描述',
    min_words: 150,
    max_words: 220,
  },
  {
    title: 'IELTS Task 2: Online vs. Offline Shopping',
    prompt:
      'Some people believe that online shopping will completely replace traditional in-store shopping, while others think physical stores will always be needed. Discuss both views and give your own opinion. Give reasons for your answer and include any relevant examples from your own knowledge or experience. Write at least 250 words.',
    level: 'IELTS',
    category: '议论文',
    min_words: 250,
    max_words: 320,
  },
]

const DIM_SPECS: Array<{ key: string; name: string; max: number }> = [
  { key: 'grammar', name: '语法', max: 25 },
  { key: 'vocabulary', name: '词汇', max: 20 },
  { key: 'structure', name: '结构', max: 20 },
  { key: 'content', name: '内容', max: 20 },
  { key: 'coherence', name: '连贯', max: 15 },
]

interface DemoEssay {
  id: number
  topic_id: number
  attempt_no: number
  content: string
  word_count: number
  status: string
  submitted_at: string
  created_at: string
  updated_at: string
}

interface DemoDB {
  topics: AdminTopic[]
  essays: DemoEssay[]
  corrections: Correction[]
  nextEssayId: number
  nextCorrectionId: number
  nextTopicId: number
  defaultModel: string
}

function nowIso(): string {
  return new Date().toISOString()
}

function freshDb(): DemoDB {
  const now = nowIso()
  const topics: AdminTopic[] = SEED_TOPICS.map((t, i) => ({
    id: i + 1,
    title: t.title,
    prompt: t.prompt,
    level: t.level,
    category: t.category,
    min_words: t.min_words,
    max_words: t.max_words,
    is_active: 1,
    created_at: now,
    updated_at: now,
  }))
  return {
    topics,
    essays: [],
    corrections: [],
    nextEssayId: 1,
    nextCorrectionId: 1,
    nextTopicId: topics.length + 1,
    defaultModel: 'deepseek-flash',
  }
}

function loadDb(): DemoDB {
  try {
    const raw = localStorage.getItem(DB_KEY)
    if (raw) {
      const parsed = JSON.parse(raw) as DemoDB
      if (parsed && Array.isArray(parsed.topics) && parsed.topics.length && Array.isArray(parsed.essays)) {
        return parsed
      }
    }
  } catch {
    /* 损坏则重建 */
  }
  const db = freshDb()
  saveDb(db)
  return db
}

function saveDb(db: DemoDB): void {
  try {
    localStorage.setItem(DB_KEY, JSON.stringify(db))
  } catch {
    /* 忽略存储配额异常 */
  }
}

function countWords(content: string): number {
  const t = content.trim()
  if (!t) return 0
  return t.split(/\s+/).filter(Boolean).length
}

function bandOf(score: number): string {
  if (score >= 90) return 'A'
  if (score >= 75) return 'B'
  if (score >= 60) return 'C'
  return 'D'
}

function bandLabelOf(band: string): string {
  return ({ A: '优秀', B: '良好', C: '及格', D: '待提高' } as Record<string, string>)[band] ?? ''
}

function promptSummary(prompt: string): string {
  return prompt.length > 100 ? prompt.slice(0, 100) + '…' : prompt
}

/** 演示用"通行证"：base64 编码用户名与角色（仅本地演示，不具备真实安全性）。 */
function makeToken(username: string, role: string): string {
  return 'demo.' + encodeURIComponent(JSON.stringify({ u: username, r: role }))
}

interface TokenPayload {
  u: string
  r: string
}

function readToken(config: InternalAxiosRequestConfig): TokenPayload | null {
  const h = config.headers as unknown as { get?: (k: string) => unknown; Authorization?: string } | undefined
  const raw = typeof h?.get === 'function' ? h.get('Authorization') : h?.Authorization
  if (typeof raw !== 'string' || !raw.startsWith('Bearer demo.')) return null
  try {
    const json = decodeURIComponent(raw.slice('Bearer demo.'.length))
    const parsed = JSON.parse(json) as TokenPayload
    if (parsed && parsed.u) return parsed
  } catch {
    /* ignore */
  }
  return null
}

function makeUser(p: TokenPayload): User {
  return {
    id: p.r === 'admin' ? 1 : 2,
    username: p.u,
    email: null,
    display_name: p.u,
    role: p.r,
    created_at: nowIso(),
  }
}

function ok<T>(config: InternalAxiosRequestConfig, data: T, status = 200): AxiosResponse<T> {
  return { data, status, statusText: 'OK', headers: {}, config } as AxiosResponse<T>
}

function fail(config: InternalAxiosRequestConfig, status: number, detail: unknown): never {
  const response = { data: { detail }, status, statusText: '', headers: {}, config } as AxiosResponse
  throw new AxiosError(typeof detail === 'string' ? detail : '请求失败', String(status), config, undefined, response)
}

function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

function splitSentences(content: string): string[] {
  const matches = content.match(/[^.!?]+[.!?]+/g)
  if (matches && matches.length) return matches.map((s) => s.trim()).filter(Boolean)
  return [content.trim()].filter(Boolean)
}

function polish(text: string): string {
  let t = text.trim()
  t = t.replace(/\bvery\b/g, 'extremely')
  t = t.replace(/\bI think\b/g, 'In my view')
  t = t.replace(/\bI believe\b/g, 'I am convinced')
  t = t.replace(/\ba lot of\b/g, 'plenty of')
  if (t === text.trim()) {
    t = /^in conclusion/i.test(t) ? 'Overall, ' + t.charAt(0).toLowerCase() + t.slice(1) : 'In conclusion, ' + t.charAt(0).toLowerCase() + t.slice(1)
  }
  return t
}

function buildErrors(content: string): SentenceError[] {
  const sentences = splitSentences(content)
  const errors: SentenceError[] = []
  sentences.forEach((s, i) => {
    if (errors.length >= 3) return
    if (/\bvery\b/.test(s)) {
      errors.push({
        sentence_index: i + 1,
        original: s,
        error_type: 'word_choice',
        excerpt: 'very',
        explanation: 'very 语气较弱、使用较泛，建议换用更精确的副词，如 extremely / particularly。',
        suggestion: 'extremely',
        revised_sentence: s.replace(/\bvery\b/, 'extremely'),
      })
    } else if (/\bI think\b/.test(s)) {
      errors.push({
        sentence_index: i + 1,
        original: s,
        error_type: 'expression',
        excerpt: 'I think',
        explanation: 'I think 表达较口语化，可换用 In my view / From my perspective 使行文更书面。',
        suggestion: 'In my view',
        revised_sentence: s.replace('I think', 'In my view'),
      })
    } else if (/\bi\b/.test(s)) {
      errors.push({
        sentence_index: i + 1,
        original: s,
        error_type: 'grammar',
        excerpt: 'i',
        explanation: '人称代词 I 在句中任何位置都应大写。',
        suggestion: 'I',
        revised_sentence: s.replace(/\bi\b/, 'I'),
      })
    }
  })
  if (errors.length === 0 && sentences.length) {
    const last = sentences[sentences.length - 1] ?? ''
    const already = /^(in conclusion|overall|to sum up)/i.test(last)
    errors.push({
      sentence_index: sentences.length,
      original: last,
      error_type: 'structure',
      excerpt: last.split(/\s+/).slice(0, 3).join(' '),
      explanation: '结尾句缺少过渡表达，加上总结性连接词能让收束更自然、层次更清晰。',
      suggestion: already ? 'To sum up' : 'In conclusion',
      revised_sentence: already
        ? last
        : 'In conclusion, ' + last.charAt(0).toLowerCase() + last.slice(1),
    })
  }
  return errors
}

function simulateGrade(db: DemoDB, essay: DemoEssay): Correction {
  const attempt = essay.attempt_no
  const baseTable = [76, 84, 90]
  const total = baseTable[attempt - 1] ?? 88
  const band = bandOf(total)

  const dimensions: Dimension[] = []
  let used = 0
  DIM_SPECS.forEach((spec, idx) => {
    const raw = Math.round(((total * spec.max) / 100) * 10) / 10
    const score = idx === DIM_SPECS.length - 1 ? Math.round((total - used) * 10) / 10 : raw
    if (idx !== DIM_SPECS.length - 1) used += score
    dimensions.push({
      key: spec.key,
      name: spec.name,
      score,
      max_score: spec.max,
      comment:
        idx === 0
          ? '语法整体正确，时态和主谓一致使用得当，个别句式可以更丰富。'
          : idx === 1
            ? '词汇使用准确、有一定多样性，可继续积累更地道的搭配。'
            : idx === 2
              ? '结构清晰，有开头、主体和结尾，段落层次可再明确一些。'
              : idx === 3
                ? '内容切题，要点基本完整，论据可以更具体。'
                : '衔接词使用自然，句与句之间过渡顺畅。',
    })
  })

  const errors = buildErrors(essay.content)
  const model = db.defaultModel
  const correction: Correction = {
    id: db.nextCorrectionId++,
    essay_id: essay.id,
    model,
    total_score: total,
    max_score: 100,
    band,
    dimensions,
    overall_comment: `这是一篇${bandLabelOf(band)}（${band}）水平的作文，总分 ${total} 分。文章围绕题目展开，结构较为完整，语言表达基本准确。建议在词汇多样性、句式变化和段落衔接上继续打磨，尤其注意避免口语化表达。`,
    strengths: ['观点明确，切合题意', '段落结构完整，逻辑较清晰', '基本语法掌握较好'],
    weaknesses: ['部分表达偏口语化，可改用书面搭配', '句式以简单句为主，可适当使用从句', '个别句子缺少过渡词，衔接不够自然'],
    sentence_errors: errors,
    revised_essay: polish(essay.content),
    word_count: essay.word_count,
    duration_ms: 1800,
    created_at: nowIso(),
  }
  return correction
}

function correctionOf(db: DemoDB, essayId: number): Correction | undefined {
  return db.corrections.find((c) => c.essay_id === essayId)
}

function essayTitle(db: DemoDB, topicId: number): string {
  return db.topics.find((t) => t.id === topicId)?.title ?? ''
}

function attemptsOf(db: DemoDB, topicId: number): EssayDetail['attempts'] {
  return db.essays
    .filter((e) => e.topic_id === topicId)
    .sort((a, b) => a.attempt_no - b.attempt_no)
    .map((e) => {
      const c = correctionOf(db, e.id)
      return {
        essay_id: e.id,
        attempt_no: e.attempt_no,
        status: e.status,
        total_score: c ? c.total_score : null,
        band: c ? c.band : null,
      }
    })
}

function nextAttemptNo(db: DemoDB, topicId: number): number {
  const nos = db.essays.filter((e) => e.topic_id === topicId).map((e) => e.attempt_no)
  return (nos.length ? Math.max(...nos) : 0) + 1
}

function essayDetail(db: DemoDB, essay: DemoEssay): EssayDetail {
  const c = correctionOf(db, essay.id)
  return {
    id: essay.id,
    topic_id: essay.topic_id,
    topic_title: essayTitle(db, essay.topic_id),
    attempt_no: essay.attempt_no,
    word_count: essay.word_count,
    status: essay.status,
    total_score: c ? c.total_score : null,
    band: c ? c.band : null,
    submitted_at: essay.submitted_at,
    created_at: essay.created_at,
    content: essay.content,
    updated_at: essay.updated_at,
    correction: c ?? null,
    attempts: attemptsOf(db, essay.topic_id),
  }
}

function activeTopics(db: DemoDB): AdminTopic[] {
  return db.topics.filter((t) => t.is_active === 1)
}

function toListItem(db: DemoDB, t: AdminTopic): TopicListItem {
  const topicCorr = db.essays
    .filter((e) => e.topic_id === t.id)
    .map((e) => correctionOf(db, e.id))
    .filter((c): c is Correction => !!c)
  const best = topicCorr.length ? Math.max(...topicCorr.map((c) => c.total_score)) : null
  return {
    id: t.id,
    title: t.title,
    prompt_summary: promptSummary(t.prompt),
    level: t.level,
    category: t.category,
    min_words: t.min_words,
    max_words: t.max_words,
    is_answered: topicCorr.length > 0,
    best_score: best,
  }
}

function toTopicDetail(t: AdminTopic): TopicDetail {
  return {
    id: t.id,
    title: t.title,
    prompt: t.prompt,
    level: t.level,
    category: t.category,
    min_words: t.min_words,
    max_words: t.max_words,
  }
}

export async function demoRequest(config: InternalAxiosRequestConfig): Promise<AxiosResponse> {
  const db = loadDb()
  const method = (config.method ?? 'get').toLowerCase()
  const url = (config.url ?? '').replace(/^\/+/, '').replace(/\/+$/, '')
  const params = (config.params ?? {}) as Record<string, unknown>
  let body: Record<string, unknown> = {}
  if (typeof config.data === 'string' && config.data) {
    try {
      body = JSON.parse(config.data) as Record<string, unknown>
    } catch {
      body = {}
    }
  } else if (config.data && typeof config.data === 'object') {
    body = config.data as Record<string, unknown>
  }

  const auth = readToken(config)
  const requireAuth = (): TokenPayload => {
    if (!auth) fail(config, 401, '未登录')
    return auth as TokenPayload
  }
  const requireAdmin = (): TokenPayload => {
    const p = requireAuth()
    if (p.r !== 'admin') fail(config, 403, '无权限，仅管理员可操作')
    return p
  }

  // ---------- 认证 ----------
  if (method === 'post' && url === 'auth/register') {
    const username = String(body.username ?? '').trim()
    const password = String(body.password ?? '')
    if (!username) fail(config, 422, [{ msg: '用户名不能为空' }])
    if (password.length < 6) fail(config, 422, [{ msg: '密码长度至少 6 位' }])
    const role = 'student'
    const token = makeToken(username, role)
    const resp: AuthResponse = { token, user: makeUser({ u: username, r: role }) }
    return ok(config, resp)
  }
  if (method === 'post' && url === 'auth/login') {
    const username = String(body.username ?? '').trim()
    const password = String(body.password ?? '')
    if (!username || !password) fail(config, 401, '用户名或密码错误')
    const role = username === 'admin' ? 'admin' : 'student'
    const token = makeToken(username, role)
    const resp: AuthResponse = { token, user: makeUser({ u: username, r: role }) }
    return ok(config, resp)
  }
  if (method === 'get' && url === 'auth/me') {
    const p = requireAuth()
    return ok(config, makeUser(p))
  }

  // ---------- 题目（学生端） ----------
  if (method === 'get' && url === 'topics') {
    const level = typeof params.level === 'string' ? params.level : ''
    const page = Math.max(1, Number(params.page) || 1)
    const pageSize = Math.max(1, Number(params.page_size) || 20)
    let list = activeTopics(db)
    if (level) list = list.filter((t) => t.level === level)
    const total = list.length
    const slice = list.slice((page - 1) * pageSize, page * pageSize)
    const resp: TopicListResponse = {
      items: slice.map((t) => toListItem(db, t)),
      total,
      page,
      page_size: pageSize,
    }
    return ok(config, resp)
  }
  let m = url.match(/^topics\/(\d+)$/)
  if (method === 'get' && m) {
    const topic = activeTopics(db).find((t) => t.id === Number(m![1]))
    if (!topic) fail(config, 404, '题目不存在或已下架')
    return ok(config, toTopicDetail(topic!))
  }

  // ---------- 提交批改 ----------
  m = url.match(/^topics\/(\d+)\/revise$/)
  if (method === 'post' && m) {
    requireAuth()
    const topicId = Number(m[1])
    const topic = activeTopics(db).find((t) => t.id === topicId)
    if (!topic) fail(config, 404, '题目不存在或已下架')
    const content = String(body.content ?? '').trim()
    const n = countWords(content)
    if (n < topic!.min_words || n > topic!.max_words) {
      fail(config, 422, `字数需在 ${topic!.min_words}～${topic!.max_words} 词之间，当前为 ${n} 词`)
    }
    await delay(1600)
    const now = nowIso()
    const essay: DemoEssay = {
      id: db.nextEssayId++,
      topic_id: topicId,
      attempt_no: nextAttemptNo(db, topicId),
      content,
      word_count: n,
      status: 'corrected',
      submitted_at: now,
      created_at: now,
      updated_at: now,
    }
    db.essays.push(essay)
    const correction = simulateGrade(db, essay)
    db.corrections.push(correction)
    saveDb(db)
    return ok(config, correction)
  }

  m = url.match(/^essays\/(\d+)\/regrade$/)
  if (method === 'post' && m) {
    requireAuth()
    const essay = db.essays.find((e) => e.id === Number(m![1]))
    if (!essay) fail(config, 404, '作文不存在')
    const c = correctionOf(db, essay!.id)
    if (!c) fail(config, 400, '仅批改失败的作文可重试')
    return ok(config, c)
  }
  m = url.match(/^essays\/(\d+)$/)
  if (method === 'get' && m) {
    requireAuth()
    const essay = db.essays.find((e) => e.id === Number(m![1]))
    if (!essay) fail(config, 404, '作文不存在')
    return ok(config, essayDetail(db, essay!))
  }

  // ---------- 看板 ----------
  if (method === 'get' && url.startsWith('dashboard/')) {
    requireAuth()
    const rows = db.corrections
      .map((c) => ({ c, e: db.essays.find((x) => x.id === c.essay_id) }))
      .filter((r): r is { c: Correction; e: DemoEssay } => !!r.e)
      .sort((a, b) => a.c.created_at.localeCompare(b.c.created_at) || a.c.id - b.c.id)

    if (url === 'dashboard/summary') {
      const count = rows.length
      const scores = rows.map((r) => r.c.total_score)
      const days = new Set(rows.map((r) => r.c.created_at.slice(0, 10)))
      const resp: DashboardSummary = count
        ? {
            total_corrections: count,
            avg_score: Math.round((scores.reduce((a, b) => a + b, 0) / count) * 10) / 10,
            max_score: Math.max(...scores),
            practice_days: days.size,
          }
        : { total_corrections: 0, avg_score: 0, max_score: 0, practice_days: 0 }
      return ok(config, resp)
    }
    if (url === 'dashboard/trend') {
      const resp: TrendPoint[] = rows.map((r) => ({
        date: r.c.created_at.slice(0, 10),
        essay_id: r.e.id,
        total_score: r.c.total_score,
      }))
      return ok(config, resp)
    }
    if (url === 'dashboard/dimensions') {
      const resp: DimensionAvg[] = DIM_SPECS.map((spec) => {
        const ratios = rows
          .map((r) => r.c.dimensions.find((d) => d.key === spec.key))
          .filter((d): d is Dimension => !!d)
          .map((d) => d.score / d.max_score)
        return {
          dimension_key: spec.key,
          dimension_name: spec.name,
          avg_ratio: ratios.length ? Math.round((ratios.reduce((a, b) => a + b, 0) / ratios.length) * 10000) / 10000 : 0,
        }
      })
      return ok(config, resp)
    }
    if (url === 'dashboard/error-types') {
      const counts = new Map<string, number>()
      rows.forEach((r) =>
        r.c.sentence_errors.forEach((e) => counts.set(e.error_type, (counts.get(e.error_type) ?? 0) + 1)),
      )
      const resp: ErrorTypeCount[] = Array.from(counts.entries())
        .map(([error_type, count]) => ({ error_type, count }))
        .sort((a, b) => b.count - a.count)
      return ok(config, resp)
    }
    if (url === 'dashboard/recent') {
      const limit = Math.min(20, Math.max(1, Number(params.limit) || 5))
      const recentRows = [...rows].reverse().slice(0, limit)
      const resp: RecentItem[] = recentRows.map((r) => ({
        essay_id: r.e.id,
        correction_id: r.c.id,
        topic_id: r.e.topic_id,
        topic_title: essayTitle(db, r.e.topic_id),
        attempt_no: r.e.attempt_no,
        total_score: r.c.total_score,
        band: r.c.band,
        created_at: r.c.created_at,
      }))
      return ok(config, resp)
    }
    // 兼容未匹配的 dashboard 路径
  }

  // ---------- 管理员 ----------
  if (url.startsWith('admin/')) {
    requireAdmin()
    if (method === 'get' && url === 'admin/topics') {
      return ok(config, [...db.topics].sort((a, b) => a.id - b.id))
    }
    if (method === 'post' && url === 'admin/topics') {
      const title = String(body.title ?? '').trim()
      const prompt = String(body.prompt ?? '').trim()
      const level = String(body.level ?? '')
      const minWords = Number(body.min_words)
      const maxWords = Number(body.max_words)
      if (!title || !prompt) fail(config, 422, [{ msg: '标题和要求不能为空' }])
      if (!['CET4', 'CET6', '考研', 'IELTS'].includes(level)) fail(config, 422, [{ msg: '难度不合法' }])
      if (!(minWords >= 1 && maxWords <= 2000 && minWords <= maxWords)) {
        fail(config, 422, [{ msg: 'min_words 不能大于 max_words，且字数范围需在 1～2000 之间' }])
      }
      const now = nowIso()
      const topic: AdminTopic = {
        id: db.nextTopicId++,
        title,
        prompt,
        level,
        category: body.category ? String(body.category) : null,
        min_words: minWords,
        max_words: maxWords,
        is_active: 1,
        created_at: now,
        updated_at: now,
      }
      db.topics.push(topic)
      saveDb(db)
      return ok(config, topic, 201)
    }
    m = url.match(/^admin\/topics\/(\d+)$/)
    if (method === 'put' && m) {
      const topic = db.topics.find((t) => t.id === Number(m![1]))
      if (!topic) fail(config, 404, '题目不存在')
      const minWords = Number(body.min_words)
      const maxWords = Number(body.max_words)
      if (!(minWords >= 1 && maxWords <= 2000 && minWords <= maxWords)) {
        fail(config, 422, [{ msg: 'min_words 不能大于 max_words，且字数范围需在 1～2000 之间' }])
      }
      Object.assign(topic!, {
        title: String(body.title ?? topic!.title).trim(),
        prompt: String(body.prompt ?? topic!.prompt).trim(),
        level: String(body.level ?? topic!.level),
        category: body.category ? String(body.category) : null,
        min_words: minWords,
        max_words: maxWords,
        updated_at: nowIso(),
      })
      saveDb(db)
      return ok(config, topic!)
    }
    m = url.match(/^admin\/topics\/(\d+)\/(deactivate|activate)$/)
    if (method === 'post' && m) {
      const topic = db.topics.find((t) => t.id === Number(m![1]))
      if (!topic) fail(config, 404, '题目不存在')
      topic!.is_active = m[2] === 'activate' ? 1 : 0
      topic!.updated_at = nowIso()
      saveDb(db)
      return ok(config, topic!)
    }
    if (method === 'get' && url === 'admin/settings') {
      const resp: SettingsOut = { default_model: db.defaultModel, allowed_models: ALLOWED_MODELS }
      return ok(config, resp)
    }
    if (method === 'put' && url === 'admin/settings') {
      const model = String(body.default_model ?? '')
      if (!ALLOWED_MODELS.includes(model)) {
        fail(config, 422, [{ msg: 'default_model 只能是 deepseek-flash 或 deepseek-v4-pro' }])
      }
      db.defaultModel = model
      saveDb(db)
      const resp: SettingsOut = { default_model: db.defaultModel, allowed_models: ALLOWED_MODELS }
      return ok(config, resp)
    }
  }

  return fail(config, 404, '演示模式下未实现的接口：' + method.toUpperCase() + ' /api/' + url)
}
