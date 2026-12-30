<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { apiGetTopics } from '@/api'
import { getErrorMessage } from '@/api/http'
import { LEVELS, LEVEL_LABELS } from '@/utils/format'
import type { TopicListItem } from '@/types'

const router = useRouter()

const topics = ref<TopicListItem[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = 9
const level = ref<string>('')
const loading = ref(false)
const errorMsg = ref('')

async function load() {
  loading.value = true
  errorMsg.value = ''
  try {
    const res = await apiGetTopics({
      level: level.value || undefined,
      page: page.value,
      page_size: pageSize,
    })
    topics.value = res.items
    total.value = res.total
  } catch (e) {
    errorMsg.value = getErrorMessage(e, '题目加载失败')
  } finally {
    loading.value = false
  }
}

function selectLevel(value: string) {
  if (level.value === value) return
  level.value = value
}

watch(level, () => {
  if (page.value !== 1) {
    page.value = 1 // 触发下面的 page watcher 重新加载
  } else {
    load()
  }
})

watch(page, () => {
  load()
})

onMounted(load)

function openTopic(topic: TopicListItem) {
  router.push({ name: 'write', params: { topicId: topic.id } })
}
</script>

<template>
  <div class="page-shell">
    <div class="page-head">
      <div>
        <span class="section-label">Writing Topics</span>
        <h1 class="page-title">作文题目</h1>
        <p class="page-subtitle">
          挑选一道题目开始写作。批改完成后，这里会显示你的最高分。
        </p>
      </div>
      <RouterLink to="/dashboard">
        <el-button plain>查看学习看板</el-button>
      </RouterLink>
    </div>

    <div class="filter-bar panel">
      <span class="filter-label">难度筛选</span>
      <div class="filter-options">
        <button
          type="button"
          class="filter-chip"
          :class="{ 'is-active': level === '' }"
          @click="selectLevel('')"
        >
          全部
        </button>
        <button
          v-for="lv in LEVELS"
          :key="lv"
          type="button"
          class="filter-chip"
          :class="{ 'is-active': level === lv }"
          @click="selectLevel(lv)"
        >
          {{ LEVEL_LABELS[lv] }}
        </button>
      </div>
      <span class="filter-count">共 {{ total }} 道题</span>
    </div>

    <el-alert
      v-if="errorMsg"
      :title="errorMsg"
      type="error"
      :closable="false"
      show-icon
      class="topic-alert"
    />

    <div v-if="loading" class="topic-grid">
      <div v-for="n in 6" :key="n" class="panel topic-card skeleton-card">
        <el-skeleton :rows="4" animated />
      </div>
    </div>

    <div v-else-if="topics.length === 0" class="panel empty-state">
      <p class="empty-title serif">该难度下暂无题目</p>
      <p class="muted">换个难度筛选看看，或联系管理员添加题目。</p>
    </div>

    <div v-else class="topic-grid">
      <article
        v-for="topic in topics"
        :key="topic.id"
        class="panel topic-card"
        role="button"
        tabindex="0"
        @click="openTopic(topic)"
        @keyup.enter="openTopic(topic)"
      >
        <header class="topic-meta">
          <span class="level-badge">{{ LEVEL_LABELS[topic.level] || topic.level }}</span>
          <span v-if="topic.category" class="category">{{ topic.category }}</span>
          <span class="word-range">{{ topic.min_words }}–{{ topic.max_words }} 词</span>
        </header>

        <h2 class="topic-title serif">{{ topic.title }}</h2>
        <p class="topic-summary">{{ topic.prompt_summary }}</p>

        <footer class="topic-footer">
          <span v-if="topic.is_answered" class="status status-done">
            已作答 · 最高 {{ topic.best_score ?? '—' }} 分
          </span>
          <span v-else class="status status-todo">未作答</span>
          <span class="open-link">开始写作 →</span>
        </footer>
      </article>
    </div>

    <div v-if="total > pageSize" class="pager">
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="total"
        layout="prev, pager, next"
        background
      />
    </div>
  </div>
</template>

<style scoped>
.filter-bar {
  display: flex;
  align-items: center;
  gap: 18px;
  padding: 14px 20px;
  margin-bottom: 24px;
  flex-wrap: wrap;
}

.filter-label {
  font-size: 13px;
  color: var(--muted);
  letter-spacing: 0.04em;
}

.filter-options {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.filter-chip {
  border: 1px solid var(--rule-strong);
  background: var(--surface);
  color: var(--body);
  font-family: inherit;
  font-size: 13.5px;
  padding: 6px 16px;
  border-radius: 999px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.filter-chip:hover {
  border-color: var(--navy);
  color: var(--navy);
}

.filter-chip.is-active {
  background: var(--navy);
  border-color: var(--navy);
  color: #fff;
  font-weight: 500;
}

.filter-count {
  margin-left: auto;
  font-size: 13px;
  color: var(--muted);
}

.topic-alert {
  margin-bottom: 20px;
}

.topic-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 20px;
}

.topic-card {
  display: flex;
  flex-direction: column;
  padding: 24px 24px 20px;
  cursor: pointer;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
  outline: none;
}

.topic-card:hover,
.topic-card:focus-visible {
  transform: translateY(-2px);
  border-color: var(--navy-line);
  box-shadow: var(--shadow-lift);
}

.topic-card:focus-visible {
  box-shadow: 0 0 0 3px rgba(27, 58, 107, 0.25), var(--shadow-lift);
}

.skeleton-card {
  cursor: default;
}

.topic-meta {
  display: flex;
  align-items: center;
  gap: 10px;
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
  letter-spacing: 0.02em;
}

.category {
  color: var(--body);
  background: #f2f4f7;
  padding: 2px 10px;
  border-radius: 999px;
}

.word-range {
  margin-left: auto;
  color: var(--muted);
}

.topic-title {
  font-size: 20px;
  line-height: 1.4;
  margin-bottom: 10px;
}

.topic-summary {
  color: var(--muted);
  font-size: 13.5px;
  line-height: 1.75;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
  flex: 1;
}

.topic-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid var(--rule);
  font-size: 13px;
}

.status {
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 12.5px;
}

.status-done {
  background: var(--ok-soft);
  color: var(--ok);
}

.status-todo {
  background: #f2f4f7;
  color: var(--muted);
}

.open-link {
  color: var(--navy);
  font-weight: 600;
}

.empty-state {
  padding: 64px 24px;
  text-align: center;
}

.empty-title {
  font-size: 20px;
  margin-bottom: 8px;
}

.pager {
  display: flex;
  justify-content: center;
  margin-top: 32px;
}
</style>
