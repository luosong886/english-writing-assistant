<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { apiGetEssay, apiRegrade } from '@/api'
import { getErrorMessage } from '@/api/http'
import {
  ERROR_TYPE_COLORS,
  ERROR_TYPE_LABELS,
  bandLabel,
  formatDateTime,
} from '@/utils/format'
import type { EssayDetail, SentenceError } from '@/types'

const route = useRoute()
const router = useRouter()

const essay = ref<EssayDetail | null>(null)
const loading = ref(true)
const loadError = ref('')
const regrading = ref(false)
const reviseOpen = ref(true)
const copyDone = ref(false)

const correction = computed(() => essay.value?.correction ?? null)

const scoreTone = computed(() => {
  const band = correction.value?.band
  if (band === 'A') return 'is-a'
  if (band === 'B') return 'is-b'
  if (band === 'C') return 'is-c'
  return 'is-d'
})

async function load() {
  loading.value = true
  loadError.value = ''
  try {
    essay.value = await apiGetEssay(String(route.params.essayId))
  } catch (e) {
    loadError.value = getErrorMessage(e, '批改结果加载失败')
    essay.value = null
  } finally {
    loading.value = false
  }
}

watch(
  () => route.params.essayId,
  (id) => {
    if (id) load()
  },
  { immediate: true },
)

async function regrade() {
  if (!essay.value || regrading.value) return
  regrading.value = true
  try {
    await apiRegrade(essay.value.id)
    ElMessage.success('批改完成')
    await load()
  } catch (e) {
    ElMessage.error(getErrorMessage(e, '批改失败，请稍后重试'))
    // 失败时刷新状态（保持 failed）
    await load()
  } finally {
    regrading.value = false
  }
}

function goRevise() {
  if (!essay.value) return
  router.push({
    name: 'write',
    params: { topicId: essay.value.topic_id },
    query: { revise: String(essay.value.id) },
  })
}

function openAttempt(essayId: number) {
  if (essayId === essay.value?.id) return
  router.push({ name: 'essay', params: { essayId } })
}

function errorTagStyle(type: string) {
  const color = ERROR_TYPE_COLORS[type] || '#4a5868'
  return { color, borderColor: color + '55', background: color + '12' }
}

/** 在原句中高亮出错片段 */
function splitByExcerpt(err: SentenceError): { before: string; hit: string; after: string } | null {
  const excerpt = err.excerpt?.trim()
  if (!excerpt) return null
  const idx = err.original.indexOf(excerpt)
  if (idx < 0) return null
  return {
    before: err.original.slice(0, idx),
    hit: excerpt,
    after: err.original.slice(idx + excerpt.length),
  }
}

async function copyRevised() {
  const text = correction.value?.revised_essay
  if (!text) return
  try {
    await navigator.clipboard.writeText(text)
    copyDone.value = true
    ElMessage.success('改写范文已复制')
    setTimeout(() => (copyDone.value = false), 2000)
  } catch {
    ElMessage.warning('当前浏览器不支持自动复制，请手动选择文本复制')
  }
}

function statusLabel(status: string): string {
  switch (status) {
    case 'corrected':
      return '已批改'
    case 'failed':
      return '批改失败'
    case 'correcting':
      return '批改中'
    case 'submitted':
      return '已提交'
    default:
      return status
  }
}
</script>

<template>
  <div class="page-shell">
    <div class="result-top">
      <RouterLink to="/topics" class="back-link">← 返回题目列表</RouterLink>
    </div>

    <el-alert
      v-if="loadError"
      :title="loadError"
      type="error"
      :closable="false"
      show-icon
    />

    <div v-else-if="loading" class="panel loading-panel">
      <el-skeleton :rows="10" animated />
    </div>

    <template v-else-if="essay">
      <!-- 标题区 -->
      <header class="result-head">
        <div class="head-main">
          <span class="section-label">Correction Result</span>
          <h1 class="topic-title serif">{{ essay.topic_title }}</h1>
          <div class="head-meta">
            <span class="meta-pill">第 {{ essay.attempt_no }} 稿</span>
            <span>{{ essay.word_count }} 词</span>
            <span v-if="correction" class="dot">·</span>
            <span v-if="correction">模型 {{ correction.model }}</span>
            <span v-if="correction?.duration_ms" class="dot">·</span>
            <span v-if="correction?.duration_ms">耗时 {{ (correction.duration_ms / 1000).toFixed(1) }} 秒</span>
            <span class="dot">·</span>
            <span>{{ formatDateTime(essay.submitted_at || essay.created_at) }}</span>
          </div>
        </div>
        <div class="head-actions">
          <el-button @click="router.push('/topics')">返回题目列表</el-button>
          <el-button type="primary" @click="goRevise">继续修改</el-button>
        </div>
      </header>

      <!-- 同题历史稿切换 -->
      <div v-if="essay.attempts.length > 1" class="attempts panel">
        <span class="attempts-label">同题稿次</span>
        <div class="attempt-list">
          <button
            v-for="item in essay.attempts"
            :key="item.essay_id"
            type="button"
            class="attempt-tab"
            :class="{ 'is-current': item.essay_id === essay.id }"
            @click="openAttempt(item.essay_id)"
          >
            <span class="attempt-no">第 {{ item.attempt_no }} 稿</span>
            <span v-if="item.status === 'corrected' && item.total_score !== null" class="attempt-score">
              {{ item.total_score }} 分{{ item.band ? ` · ${item.band}` : '' }}
            </span>
            <span v-else class="attempt-failed">{{ statusLabel(item.status) }}</span>
          </button>
        </div>
      </div>

      <!-- 批改失败状态 -->
      <section v-if="essay.status === 'failed' || (!correction && essay.status !== 'correcting')" class="panel failed-panel">
        <div class="failed-mark">!</div>
        <h2 class="failed-title serif">本次批改未成功</h2>
        <p class="muted failed-desc">
          可能是模型返回异常或网络超时，你的作文内容已保存，没有产生无效的批改记录。点击下方按钮重新批改即可。
        </p>
        <div class="failed-actions">
          <el-button type="primary" :loading="regrading" @click="regrade">
            {{ regrading ? '重新批改中…' : '重新批改' }}
          </el-button>
          <el-button :disabled="regrading" @click="goRevise">继续修改</el-button>
        </div>
        <div class="origin-preview">
          <p class="origin-label">我的原文</p>
          <p class="essay-prose">{{ essay.content }}</p>
        </div>
      </section>

      <!-- 批改中（极少出现：并发刷新） -->
      <section v-else-if="!correction" class="panel failed-panel">
        <h2 class="failed-title serif">批改仍在进行中</h2>
        <p class="muted">请稍后刷新页面查看结果。</p>
        <el-button type="primary" @click="load">刷新</el-button>
      </section>

      <!-- 批改结果 -->
      <template v-else>
        <!-- 总分卡 -->
        <section class="panel score-hero" :class="scoreTone">
          <div class="score-main">
            <span class="score-eyebrow">总分</span>
            <div class="score-line">
              <span class="score-number serif">{{ correction.total_score }}</span>
              <span class="score-max">/ {{ correction.max_score }}</span>
            </div>
            <p class="score-note muted">由语法、词汇、结构、内容、连贯五维得分相加得出</p>
          </div>
          <div class="score-band">
            <span class="band-badge serif">{{ correction.band || '—' }}</span>
            <div class="band-text">
              <span class="band-title">{{ bandLabel(correction.band) }}</span>
              <span class="band-rule">90+ A · 75–89 B · 60–74 C · &lt;60 D</span>
            </div>
          </div>
        </section>

        <!-- 维度评分 -->
        <section class="panel block">
          <div class="block-head">
            <span class="section-label">Dimensions</span>
            <h2 class="block-title">五维评分</h2>
          </div>
          <div class="dims">
            <div v-for="dim in correction.dimensions" :key="dim.key" class="dim-row">
              <div class="dim-top">
                <span class="dim-name">{{ dim.name }}</span>
                <span class="dim-score">
                  <strong>{{ dim.score }}</strong> / {{ dim.max_score }}
                </span>
              </div>
              <div class="dim-bar">
                <div
                  class="dim-bar-fill"
                  :style="{ width: `${Math.min(100, (dim.score / dim.max_score) * 100)}%` }"
                ></div>
              </div>
              <p v-if="dim.comment" class="dim-comment">{{ dim.comment }}</p>
            </div>
          </div>
        </section>

        <!-- 评语 / 优点 / 不足 -->
        <section class="panel block">
          <div class="block-head">
            <span class="section-label">Comments</span>
            <h2 class="block-title">整体评语</h2>
          </div>
          <p class="comment-text serif">
            {{ correction.overall_comment || '本次批改未返回整体评语。' }}
          </p>
          <div class="sw-grid">
            <div class="sw-card sw-strength">
              <h3 class="sw-title">优点</h3>
              <ul v-if="correction.strengths.length">
                <li v-for="(item, i) in correction.strengths" :key="i">{{ item }}</li>
              </ul>
              <p v-else class="muted">暂无</p>
            </div>
            <div class="sw-card sw-weakness">
              <h3 class="sw-title">不足</h3>
              <ul v-if="correction.weaknesses.length">
                <li v-for="(item, i) in correction.weaknesses" :key="i">{{ item }}</li>
              </ul>
              <p v-else class="muted">暂无</p>
            </div>
          </div>
        </section>

        <!-- 逐句错误 -->
        <section class="panel block">
          <div class="block-head">
            <span class="section-label">Sentence Errors</span>
            <h2 class="block-title">逐句错误与建议</h2>
            <p class="muted block-sub">
              {{ correction.sentence_errors.length ? `共 ${correction.sentence_errors.length} 处` : '未发现明显句级错误' }}
            </p>
          </div>

          <div v-if="!correction.sentence_errors.length" class="no-errors">
            <p class="serif">这篇作文没有发现明显的句级错误，继续保持。</p>
          </div>

          <div v-else class="error-list">
            <article
              v-for="(err, idx) in correction.sentence_errors"
              :key="idx"
              class="error-card"
            >
              <header class="error-head">
                <span class="error-no">第 {{ err.sentence_index }} 句</span>
                <span class="error-type" :style="errorTagStyle(err.error_type)">
                  {{ ERROR_TYPE_LABELS[err.error_type] || err.error_type }}
                </span>
              </header>

              <div class="error-sentence">
                <span class="sentence-label">原句</span>
                <p class="sentence serif">
                  <template v-if="splitByExcerpt(err)">
                    {{ splitByExcerpt(err)!.before
                    }}<mark class="hit-original">{{ splitByExcerpt(err)!.hit }}</mark
                    >{{ splitByExcerpt(err)!.after }}
                  </template>
                  <template v-else>{{ err.original }}</template>
                </p>
              </div>

              <div v-if="err.revised_sentence" class="error-sentence">
                <span class="sentence-label is-revised">修改后</span>
                <p class="sentence serif is-revised">{{ err.revised_sentence }}</p>
              </div>

              <div v-if="err.explanation" class="error-explain">
                <span class="explain-label">讲解</span>
                <p>{{ err.explanation }}</p>
              </div>

              <div v-if="err.suggestion" class="error-suggestion">
                <span class="explain-label">建议改写</span>
                <code class="suggestion-code">{{ err.suggestion }}</code>
              </div>
            </article>
          </div>
        </section>

        <!-- 我的原文 -->
        <section class="panel block">
          <div class="block-head">
            <span class="section-label">Your Draft</span>
            <h2 class="block-title">我的原文</h2>
          </div>
          <p class="essay-prose">{{ essay.content }}</p>
        </section>

        <!-- 改写范文 -->
        <section class="panel block revised-panel">
          <div class="block-head revised-head">
            <div>
              <span class="section-label">Revised Essay</span>
              <h2 class="block-title">改写范文</h2>
            </div>
            <div class="revised-tools" v-if="correction.revised_essay">
              <el-button size="small" plain @click="copyRevised">
                {{ copyDone ? '已复制' : '复制范文' }}
              </el-button>
              <el-button size="small" text @click="reviseOpen = !reviseOpen">
                {{ reviseOpen ? '收起' : '展开' }}
              </el-button>
            </div>
          </div>
          <div v-show="reviseOpen">
            <p v-if="correction.revised_essay" class="revised-text serif">
              {{ correction.revised_essay }}
            </p>
            <p v-else class="muted">本次批改未返回改写范文。</p>
          </div>
        </section>

        <div class="bottom-actions">
          <el-button size="large" @click="router.push('/topics')">返回题目列表</el-button>
          <el-button type="primary" size="large" @click="goRevise">
            继续修改，提交第 {{ essay.attempt_no + 1 }} 稿
          </el-button>
        </div>
      </template>
    </template>

    <el-dialog
      :model-value="regrading"
      :show-close="false"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
      width="340px"
      align-center
      title="重新批改"
    >
      <div class="regrade-dialog">
        <div class="regrade-spinner"></div>
        <p>AI 教师正在重新批改，请稍候…</p>
      </div>
    </el-dialog>
  </div>
</template>

<style scoped>
.result-top {
  margin-bottom: 14px;
}

.back-link {
  font-size: 13.5px;
  color: var(--muted);
}

.back-link:hover {
  color: var(--navy);
}

.loading-panel {
  padding: 32px;
}

.result-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

.topic-title {
  font-size: 30px;
  line-height: 1.3;
  margin: 6px 0 10px;
}

.head-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 13px;
  color: var(--muted);
}

.meta-pill {
  background: var(--navy-soft);
  color: var(--navy);
  border: 1px solid var(--navy-line);
  padding: 2px 10px;
  border-radius: 999px;
  font-weight: 600;
}

.dot {
  color: var(--rule-strong);
}

.head-actions {
  display: flex;
  gap: 10px;
}

/* 稿次切换 */
.attempts {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 18px;
  margin-bottom: 18px;
  overflow-x: auto;
}

.attempts-label {
  font-size: 12.5px;
  color: var(--muted);
  white-space: nowrap;
}

.attempt-list {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.attempt-tab {
  display: flex;
  align-items: center;
  gap: 8px;
  border: 1px solid var(--rule-strong);
  background: var(--surface);
  border-radius: 999px;
  padding: 5px 14px;
  font-family: inherit;
  font-size: 13px;
  color: var(--body);
  cursor: pointer;
  transition: all 0.15s ease;
  white-space: nowrap;
}

.attempt-tab:hover {
  border-color: var(--navy);
  color: var(--navy);
}

.attempt-tab.is-current {
  background: var(--navy);
  border-color: var(--navy);
  color: #fff;
}

.attempt-score {
  color: var(--ok);
  font-weight: 600;
}

.attempt-tab.is-current .attempt-score {
  color: #d6f0e0;
}

.attempt-failed {
  color: var(--danger);
  font-size: 12px;
}

.attempt-tab.is-current .attempt-failed {
  color: #ffd7d2;
}

/* 失败状态 */
.failed-panel {
  padding: 48px 32px;
  text-align: center;
}

.failed-mark {
  width: 48px;
  height: 48px;
  margin: 0 auto 16px;
  border-radius: 50%;
  background: var(--danger-soft);
  color: var(--danger);
  display: grid;
  place-items: center;
  font-size: 24px;
  font-weight: 700;
}

.failed-title {
  font-size: 24px;
  margin-bottom: 10px;
}

.failed-desc {
  max-width: 460px;
  margin: 0 auto 22px;
}

.failed-actions {
  display: flex;
  justify-content: center;
  gap: 10px;
  margin-bottom: 32px;
}

.origin-preview {
  text-align: left;
  border-top: 1px solid var(--rule);
  padding-top: 22px;
  max-width: 760px;
  margin: 0 auto;
}

.origin-label {
  font-size: 12px;
  letter-spacing: 0.1em;
  color: var(--muted);
  margin-bottom: 10px;
}

/* 分数卡 */
.score-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 30px 34px;
  margin-bottom: 20px;
  border-left: 5px solid var(--navy);
  flex-wrap: wrap;
}

.score-hero.is-a {
  border-left-color: #1f7a4d;
}

.score-hero.is-b {
  border-left-color: var(--navy);
}

.score-hero.is-c {
  border-left-color: #a15c07;
}

.score-hero.is-d {
  border-left-color: var(--danger);
}

.score-eyebrow {
  font-size: 12.5px;
  letter-spacing: 0.14em;
  color: var(--muted);
}

.score-line {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin: 4px 0 6px;
}

.score-number {
  font-size: 64px;
  line-height: 1;
  color: var(--ink);
  font-weight: 700;
}

.score-max {
  font-size: 18px;
  color: var(--muted);
}

.score-note {
  font-size: 12.5px;
}

.score-band {
  display: flex;
  align-items: center;
  gap: 16px;
}

.band-badge {
  width: 68px;
  height: 68px;
  border-radius: 16px;
  display: grid;
  place-items: center;
  font-size: 36px;
  font-weight: 700;
  color: #fff;
  background: var(--navy);
}

.is-a .band-badge {
  background: #1f7a4d;
}

.is-c .band-badge {
  background: #a15c07;
}

.is-d .band-badge {
  background: var(--danger);
}

.band-text {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.band-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--ink);
}

.band-rule {
  font-size: 12px;
  color: var(--muted);
}

/* 通用块 */
.block {
  padding: 26px 30px;
  margin-bottom: 20px;
}

.block-head {
  margin-bottom: 18px;
}

.block-title {
  font-size: 22px;
  margin-top: 2px;
}

.block-sub {
  font-size: 13px;
  margin-top: 4px;
}

/* 维度 */
.dims {
  display: grid;
  gap: 18px;
}

.dim-top {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 6px;
}

.dim-name {
  font-weight: 600;
  color: var(--ink);
  font-size: 15px;
}

.dim-score {
  font-size: 13.5px;
  color: var(--muted);
}

.dim-score strong {
  font-size: 18px;
  color: var(--navy);
}

.dim-bar {
  height: 8px;
  border-radius: 999px;
  background: #edf0f5;
  overflow: hidden;
}

.dim-bar-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--navy) 0%, #3f6aa8 100%);
  transition: width 0.4s ease;
}

.dim-comment {
  margin-top: 6px;
  font-size: 13.5px;
  color: var(--body);
}

/* 评语 */
.comment-text {
  font-size: 17px;
  line-height: 1.9;
  color: var(--ink);
  padding: 16px 20px;
  background: #f8fafd;
  border-left: 3px solid var(--navy-line);
  border-radius: 0 8px 8px 0;
  margin-bottom: 20px;
  white-space: pre-wrap;
}

.sw-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.sw-card {
  border-radius: 10px;
  padding: 16px 20px;
  border: 1px solid var(--rule);
}

.sw-strength {
  background: var(--ok-soft);
  border-color: #cfe8da;
}

.sw-weakness {
  background: var(--warn-soft);
  border-color: #f0dfc2;
}

.sw-title {
  font-size: 15px;
  font-family: var(--font-sans);
  margin-bottom: 8px;
}

.sw-strength .sw-title {
  color: var(--ok);
}

.sw-weakness .sw-title {
  color: var(--warn);
}

.sw-card ul {
  margin: 0;
  padding-left: 18px;
  display: grid;
  gap: 6px;
  font-size: 14px;
  color: var(--body);
}

/* 逐句错误 */
.error-list {
  display: grid;
  gap: 16px;
}

.error-card {
  border: 1px solid var(--rule);
  border-radius: 12px;
  padding: 18px 20px;
  background: #fcfdff;
}

.error-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.error-no {
  font-size: 13px;
  font-weight: 600;
  color: var(--ink);
}

.error-type {
  font-size: 12px;
  padding: 2px 10px;
  border-radius: 999px;
  border: 1px solid;
  font-weight: 600;
}

.error-sentence {
  margin-bottom: 10px;
}

.sentence-label {
  display: inline-block;
  font-size: 11.5px;
  letter-spacing: 0.06em;
  color: var(--muted);
  margin-bottom: 3px;
}

.sentence {
  font-size: 16px;
  line-height: 1.75;
  color: var(--ink);
  word-break: break-word;
}

.hit-original {
  background: #fde2df;
  color: var(--danger);
  padding: 1px 3px;
  border-radius: 3px;
  font-weight: 600;
}

.sentence-label.is-revised {
  color: var(--ok);
}

.sentence.is-revised {
  color: #165c3a;
  background: var(--ok-soft);
  padding: 8px 12px;
  border-radius: 8px;
}

.error-explain,
.error-suggestion {
  display: flex;
  gap: 10px;
  align-items: baseline;
  margin-top: 8px;
  font-size: 13.5px;
}

.explain-label {
  flex-shrink: 0;
  font-size: 12px;
  color: var(--muted);
  background: #f2f4f7;
  padding: 1px 8px;
  border-radius: 4px;
}

.suggestion-code {
  font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', monospace;
  font-size: 13px;
  background: var(--navy-soft);
  color: var(--navy-deep);
  padding: 2px 8px;
  border-radius: 4px;
  word-break: break-word;
}

.no-errors {
  padding: 20px;
  text-align: center;
  color: var(--ok);
  background: var(--ok-soft);
  border-radius: 10px;
  font-size: 16px;
}

/* 原文与范文 */
.essay-prose {
  font-family: var(--font-serif);
  font-size: 16.5px;
  line-height: 1.95;
  color: var(--ink);
  white-space: pre-wrap;
  word-break: break-word;
}

.revised-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.revised-tools {
  display: flex;
  gap: 6px;
}

.revised-text {
  font-size: 16.5px;
  line-height: 1.95;
  color: var(--ink);
  white-space: pre-wrap;
  word-break: break-word;
  padding: 18px 22px;
  background: #f8fafd;
  border: 1px dashed var(--navy-line);
  border-radius: 10px;
}

.bottom-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 8px;
}

.regrade-dialog {
  text-align: center;
  padding: 10px 0;
}

.regrade-spinner {
  width: 38px;
  height: 38px;
  margin: 0 auto 14px;
  border-radius: 50%;
  border: 3px solid var(--navy-line);
  border-top-color: var(--navy);
  animation: spin 0.9s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 720px) {
  .block {
    padding: 20px 18px;
  }

  .sw-grid {
    grid-template-columns: 1fr;
  }

  .score-hero {
    padding: 22px 20px;
  }

  .score-number {
    font-size: 52px;
  }

  .head-actions {
    width: 100%;
  }
}
</style>
