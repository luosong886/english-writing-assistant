<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { apiGetEssay, apiGetTopic, apiRevise } from '@/api'
import { getErrorMessage } from '@/api/http'
import { LEVEL_LABELS, countWords } from '@/utils/format'
import type { TopicDetail } from '@/types'

const route = useRoute()
const router = useRouter()

const topicId = computed(() => String(route.params.topicId))
const reviseFrom = computed(() =>
  typeof route.query.revise === 'string' ? route.query.revise : '',
)

const topic = ref<TopicDetail | null>(null)
const content = ref('')
const loadingTopic = ref(true)
const loadError = ref('')
const submitting = ref(false)
const submitError = ref('')
const attemptHint = ref<number | null>(null)
const prefilling = ref(false)

const wordCount = computed(() => countWords(content.value))
const inRange = computed(() => {
  if (!topic.value) return false
  return wordCount.value >= topic.value.min_words && wordCount.value <= topic.value.max_words
})
const rangeState = computed<'low' | 'ok' | 'high'>(() => {
  if (!topic.value) return 'low'
  if (wordCount.value < topic.value.min_words) return 'low'
  if (wordCount.value > topic.value.max_words) return 'high'
  return 'ok'
})
const progressPercent = computed(() => {
  if (!topic.value) return 0
  return Math.min(100, Math.round((wordCount.value / topic.value.max_words) * 100))
})

async function loadPrefill(essayId: string) {
  prefilling.value = true
  try {
    const essay = await apiGetEssay(essayId)
    content.value = essay.content
    attemptHint.value = essay.attempt_no + 1
  } catch (e) {
    ElMessage.warning(getErrorMessage(e, '未能载入上一稿内容，已按新稿处理'))
  } finally {
    prefilling.value = false
  }
}

onMounted(async () => {
  loadingTopic.value = true
  try {
    topic.value = await apiGetTopic(topicId.value)
    if (reviseFrom.value) {
      await loadPrefill(reviseFrom.value)
    }
  } catch (e) {
    loadError.value = getErrorMessage(e, '题目加载失败')
  } finally {
    loadingTopic.value = false
  }
})

async function submit() {
  if (!topic.value || submitting.value) return
  submitError.value = ''
  if (wordCount.value === 0) {
    submitError.value = '请先完成作文内容再提交'
    return
  }
  if (!inRange.value) {
    submitError.value =
      rangeState.value === 'low'
        ? `字数不足：要求至少 ${topic.value.min_words} 词，当前 ${wordCount.value} 词`
        : `字数超出：要求不超过 ${topic.value.max_words} 词，当前 ${wordCount.value} 词`
    return
  }
  submitting.value = true
  try {
    const correction = await apiRevise(topic.value.id, content.value)
    ElMessage.success('批改完成')
    router.push({ name: 'essay', params: { essayId: correction.essay_id } })
  } catch (e) {
    // 批改失败（502）时后端会带上已保存的 essay_id，跳转到结果页展示失败状态与“重新批改”
    const data = (e as { response?: { data?: { essay_id?: number; detail?: string } } })
      ?.response?.data
    if (data?.essay_id) {
      ElMessage.error(data.detail || '批改失败，请重试')
      router.push({ name: 'essay', params: { essayId: data.essay_id } })
      return
    }
    submitError.value = getErrorMessage(e, '提交失败，请稍后重试')
  } finally {
    submitting.value = false
  }
}

function goTopic() {
  // 清空当前输入，继续为同一题目写新稿
  content.value = ''
  attemptHint.value = null
  submitError.value = ''
  router.replace({ name: 'write', params: { topicId: topicId.value } })
}
</script>

<template>
  <div class="page-shell">
    <div class="write-top">
      <RouterLink to="/topics" class="back-link">← 返回题目列表</RouterLink>
    </div>

    <el-alert
      v-if="loadError"
      :title="loadError"
      type="error"
      :closable="false"
      show-icon
      class="mb-16"
    />

    <div v-else-if="loadingTopic" class="panel loading-panel">
      <el-skeleton :rows="8" animated />
    </div>

    <div v-else-if="topic" class="write-grid">
      <!-- 左侧：题目要求 -->
      <aside class="panel topic-panel">
        <div class="topic-head">
          <span class="level-badge">{{ LEVEL_LABELS[topic.level] || topic.level }}</span>
          <span v-if="topic.category" class="category">{{ topic.category }}</span>
        </div>
        <h1 class="topic-title serif">{{ topic.title }}</h1>
        <div class="topic-rule"></div>
        <div class="prompt-block serif">
          <p class="prompt-label">写作要求</p>
          <p class="prompt-text">{{ topic.prompt }}</p>
        </div>
        <div class="topic-foot">
          <span>字数要求</span>
          <strong>{{ topic.min_words }}–{{ topic.max_words }} 词</strong>
        </div>
      </aside>

      <!-- 右侧：编辑区 -->
      <section class="panel editor-panel">
        <header class="editor-head">
          <div>
            <span class="section-label">Your Essay</span>
            <h2 class="editor-title">
              {{ attemptHint ? `修改后提交 · 第 ${attemptHint} 稿` : '撰写作文' }}
            </h2>
          </div>
          <span v-if="attemptHint" class="attempt-chip">基于第 {{ attemptHint - 1 }} 稿修改</span>
        </header>

        <div v-if="prefilling" class="prefill-tip muted">正在载入上一稿内容…</div>

        <el-input
          v-model="content"
          type="textarea"
          class="essay-input"
          :autosize="{ minRows: 14, maxRows: 30 }"
          resize="vertical"
          placeholder="在这里用英文写作文…（段落之间空一行，词数按空格切分统计）"
          :disabled="submitting"
        />

        <div class="word-bar" :class="`is-${rangeState}`">
          <div class="word-meter">
            <div class="word-meter-fill" :style="{ width: `${progressPercent}%` }"></div>
            <div
              v-if="topic.min_words / topic.max_words < 1"
              class="word-meter-min"
              :style="{ left: `${(topic.min_words / topic.max_words) * 100}%` }"
            ></div>
          </div>
          <div class="word-info">
            <span class="word-count">
              当前 <strong>{{ wordCount }}</strong> 词
            </span>
            <span class="word-target">要求 {{ topic.min_words }}–{{ topic.max_words }} 词</span>
            <span class="word-state">
              {{
                rangeState === 'ok'
                  ? '字数符合要求'
                  : rangeState === 'low'
                    ? `还差 ${topic.min_words - wordCount} 词`
                    : `超出 ${wordCount - topic.max_words} 词`
              }}
            </span>
          </div>
        </div>

        <el-alert
          v-if="submitError"
          :title="submitError"
          type="warning"
          :closable="false"
          show-icon
          class="mt-14"
        />

        <div class="editor-actions">
          <span class="muted tip">
            提交后由大语言模型从语法、词汇、结构、内容、连贯五个维度批改，约需 10–60 秒。
          </span>
          <div class="buttons">
            <el-button :disabled="submitting" @click="goTopic">清空重写</el-button>
            <el-button
              type="primary"
              size="large"
              :loading="submitting"
              :disabled="!inRange || wordCount === 0"
              @click="submit"
            >
              {{ submitting ? '批改中…' : '提交批改' }}
            </el-button>
          </div>
        </div>
      </section>
    </div>

    <el-dialog
      :model-value="submitting"
      :show-close="false"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
      width="360px"
      align-center
      title="正在批改"
    >
      <div class="grading-dialog">
        <div class="grading-spinner"></div>
        <p class="grading-title">AI 教师正在阅读你的作文…</p>
        <p class="muted">从五个维度评分并逐句检查，最长约 60 秒，请稍候。</p>
      </div>
    </el-dialog>
  </div>
</template>

<style scoped>
.write-top {
  margin-bottom: 16px;
}

.back-link {
  font-size: 13.5px;
  color: var(--muted);
}

.back-link:hover {
  color: var(--navy);
}

.mb-16 {
  margin-bottom: 16px;
}

.mt-14 {
  margin-top: 14px;
}

.loading-panel {
  padding: 32px;
}

.write-grid {
  display: grid;
  grid-template-columns: minmax(300px, 0.82fr) 1.18fr;
  gap: 24px;
  align-items: start;
}

.topic-panel {
  position: sticky;
  top: 88px;
  padding: 26px 26px 22px;
}

.topic-head {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
  font-size: 12.5px;
}

.level-badge {
  background: var(--navy-soft);
  color: var(--navy);
  border: 1px solid var(--navy-line);
  padding: 2px 10px;
  border-radius: 999px;
  font-weight: 600;
}

.category {
  color: var(--body);
  background: #f2f4f7;
  padding: 2px 10px;
  border-radius: 999px;
}

.topic-title {
  font-size: 24px;
  line-height: 1.35;
  margin-bottom: 16px;
}

.topic-rule {
  height: 1px;
  background: var(--rule);
  margin-bottom: 16px;
}

.prompt-label {
  font-family: var(--font-sans);
  font-size: 12px;
  letter-spacing: 0.1em;
  color: var(--muted);
  margin-bottom: 10px;
}

.prompt-block {
  max-height: 46vh;
  overflow-y: auto;
  padding-right: 6px;
}

.prompt-text {
  font-family: var(--font-serif);
  font-size: 16px;
  line-height: 1.85;
  color: var(--ink);
  white-space: pre-wrap;
  word-break: break-word;
}

.topic-foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid var(--rule);
  font-size: 13.5px;
  color: var(--muted);
}

.topic-foot strong {
  color: var(--navy);
  font-size: 15px;
}

.editor-panel {
  padding: 26px;
}

.editor-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}

.editor-title {
  font-size: 22px;
  margin-top: 4px;
}

.attempt-chip {
  font-size: 12px;
  color: #8a4b06;
  background: #fdf3e3;
  border: 1px solid #f0d9b5;
  padding: 3px 10px;
  border-radius: 999px;
  white-space: nowrap;
}

.prefill-tip {
  font-size: 13px;
  margin-bottom: 10px;
}

.essay-input :deep(.el-textarea__inner) {
  font-family: var(--font-serif);
  font-size: 17px;
  line-height: 1.9;
  color: var(--ink);
  padding: 18px 20px;
  background: #fcfdff;
  border-radius: 10px;
  box-shadow: 0 0 0 1px var(--rule) inset;
}

.essay-input :deep(.el-textarea__inner:focus) {
  box-shadow: 0 0 0 2px var(--navy) inset;
  background: #fff;
}

.word-bar {
  margin-top: 14px;
}

.word-meter {
  position: relative;
  height: 6px;
  border-radius: 999px;
  background: #edf0f5;
  overflow: visible;
  margin-bottom: 10px;
}

.word-meter-fill {
  height: 100%;
  border-radius: 999px;
  background: #9aa8ba;
  transition: width 0.15s ease, background 0.15s ease;
}

.word-meter-min {
  position: absolute;
  top: -3px;
  width: 2px;
  height: 12px;
  background: var(--navy);
  opacity: 0.6;
}

.word-bar.is-ok .word-meter-fill {
  background: var(--ok);
}

.word-bar.is-low .word-meter-fill {
  background: #c0872e;
}

.word-bar.is-high .word-meter-fill {
  background: var(--danger);
}

.word-info {
  display: flex;
  align-items: center;
  gap: 14px;
  font-size: 13px;
  flex-wrap: wrap;
}

.word-count strong {
  font-size: 16px;
  color: var(--ink);
}

.word-target,
.word-state {
  color: var(--muted);
}

.word-bar.is-ok .word-state {
  color: var(--ok);
  font-weight: 600;
}

.word-bar.is-low .word-state {
  color: #a15c07;
  font-weight: 600;
}

.word-bar.is-high .word-state {
  color: var(--danger);
  font-weight: 600;
}

.editor-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-top: 20px;
  flex-wrap: wrap;
}

.tip {
  font-size: 12.5px;
  line-height: 1.6;
  max-width: 380px;
}

.buttons {
  display: flex;
  gap: 10px;
  margin-left: auto;
}

.grading-dialog {
  text-align: center;
  padding: 8px 0 12px;
}

.grading-spinner {
  width: 42px;
  height: 42px;
  margin: 0 auto 16px;
  border-radius: 50%;
  border: 3px solid var(--navy-line);
  border-top-color: var(--navy);
  animation: spin 0.9s linear infinite;
}

.grading-title {
  font-size: 16px;
  color: var(--ink);
  font-weight: 600;
  margin-bottom: 6px;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 960px) {
  .write-grid {
    grid-template-columns: 1fr;
  }

  .topic-panel {
    position: static;
  }
}
</style>
