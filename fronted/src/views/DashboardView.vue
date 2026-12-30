<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import {
  apiDashboardDimensions,
  apiDashboardErrorTypes,
  apiDashboardRecent,
  apiDashboardSummary,
  apiDashboardTrend,
} from '@/api'
import { getErrorMessage } from '@/api/http'
import { ERROR_TYPE_COLORS, ERROR_TYPE_LABELS, bandLabel, formatDateTime } from '@/utils/format'
import type {
  DashboardSummary,
  DimensionAvg,
  ErrorTypeCount,
  RecentItem,
  TrendPoint,
} from '@/types'

const router = useRouter()

const loading = ref(true)
const errorMsg = ref('')
const summary = ref<DashboardSummary | null>(null)
const trend = ref<TrendPoint[]>([])
const dimensions = ref<DimensionAvg[]>([])
const errorTypes = ref<ErrorTypeCount[]>([])
const recent = ref<RecentItem[]>([])

const trendEl = ref<HTMLDivElement>()
const radarEl = ref<HTMLDivElement>()
const errorEl = ref<HTMLDivElement>()
let charts: echarts.ECharts[] = []

function disposeCharts() {
  charts.forEach((c) => c.dispose())
  charts = []
}

function renderCharts() {
  disposeCharts()
  if (!summary.value || summary.value.total_corrections === 0) return

  // 1. 总分趋势折线图
  if (trendEl.value) {
    const chart = echarts.init(trendEl.value)
    chart.setOption({
      grid: { left: 44, right: 24, top: 30, bottom: 36 },
      tooltip: {
        trigger: 'axis',
        formatter: (params: unknown) => {
          const list = params as Array<{ data: { value: number; essayId: number; date: string } }>
          const p = list[0]
          if (!p) return ''
          return `${p.data.date}<br/>第 ${p.data.essayId} 号作文：<strong>${p.data.value}</strong> 分<br/><span style="color:#8a94a6">点击查看批改详情</span>`
        },
      },
      xAxis: {
        type: 'category',
        data: trend.value.map((t) => t.date.slice(5)),
        axisLine: { lineStyle: { color: '#d3dae4' } },
        axisLabel: { color: '#6b7686', fontSize: 12 },
      },
      yAxis: {
        type: 'value',
        min: 0,
        max: 100,
        interval: 20,
        splitLine: { lineStyle: { color: '#edf0f5' } },
        axisLabel: { color: '#6b7686', fontSize: 12 },
      },
      series: [
        {
          name: '总分',
          type: 'line',
          smooth: true,
          symbol: 'circle',
          symbolSize: 9,
          data: trend.value.map((t) => ({
            value: t.total_score,
            essayId: t.essay_id,
            date: t.date,
          })),
          lineStyle: { color: '#1b3a6b', width: 2.5 },
          itemStyle: { color: '#1b3a6b', borderColor: '#fff', borderWidth: 2 },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(27, 58, 107, 0.18)' },
              { offset: 1, color: 'rgba(27, 58, 107, 0.01)' },
            ]),
          },
        },
      ],
    })
    chart.on('click', (params) => {
      const data = params.data as { essayId?: number } | null | undefined
      if (data?.essayId) {
        router.push({ name: 'essay', params: { essayId: data.essayId } })
      }
    })
    charts.push(chart)
  }

  // 2. 五维平均得分率雷达图
  if (radarEl.value) {
    const chart = echarts.init(radarEl.value)
    chart.setOption({
      tooltip: {
        trigger: 'item',
        formatter: () =>
          dimensions.value
            .map((d) => `${d.dimension_name}：${Math.round(d.avg_ratio * 100)}%`)
            .join('<br/>'),
      },
      radar: {
        indicator: dimensions.value.map((d) => ({ name: d.dimension_name, max: 100 })),
        radius: '62%',
        splitNumber: 4,
        axisName: { color: '#33404f', fontSize: 13 },
        splitLine: { lineStyle: { color: '#e3e8ef' } },
        splitArea: { areaStyle: { color: ['#ffffff', '#f8fafd'] } },
        axisLine: { lineStyle: { color: '#e3e8ef' } },
      },
      series: [
        {
          type: 'radar',
          data: [
            {
              value: dimensions.value.map((d) => Math.round(d.avg_ratio * 1000) / 10),
              name: '平均得分率（%）',
              areaStyle: { color: 'rgba(27, 58, 107, 0.18)' },
              lineStyle: { color: '#1b3a6b', width: 2 },
              itemStyle: { color: '#1b3a6b' },
            },
          ],
        },
      ],
    })
    charts.push(chart)
  }

  // 3. 错误类型分布条形图
  if (errorEl.value) {
    const chart = echarts.init(errorEl.value)
    const sorted = [...errorTypes.value].reverse()
    chart.setOption({
      grid: { left: 86, right: 32, top: 16, bottom: 24 },
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        formatter: (params: unknown) => {
          const list = params as Array<{ data: { value: number; typeKey: string } }>
          const p = list[0]
          if (!p) return ''
          return `${ERROR_TYPE_LABELS[p.data.typeKey] || p.data.typeKey}：${p.data.value} 处`
        },
      },
      xAxis: {
        type: 'value',
        minInterval: 1,
        splitLine: { lineStyle: { color: '#edf0f5' } },
        axisLabel: { color: '#6b7686', fontSize: 12 },
      },
      yAxis: {
        type: 'category',
        data: sorted.map((e) => ERROR_TYPE_LABELS[e.error_type] || e.error_type),
        axisLine: { lineStyle: { color: '#d3dae4' } },
        axisTick: { show: false },
        axisLabel: { color: '#33404f', fontSize: 13 },
      },
      series: [
        {
          type: 'bar',
          barMaxWidth: 22,
          data: sorted.map((e) => ({
            value: e.count,
            typeKey: e.error_type,
            itemStyle: {
              color: ERROR_TYPE_COLORS[e.error_type] || '#1b3a6b',
              borderRadius: [0, 5, 5, 0],
            },
          })),
          label: { show: true, position: 'right', color: '#33404f', fontSize: 12 },
        },
      ],
    })
    charts.push(chart)
  }
}

function onResize() {
  charts.forEach((c) => c.resize())
}

async function load() {
  loading.value = true
  errorMsg.value = ''
  try {
    const [s, t, d, e, r] = await Promise.all([
      apiDashboardSummary(),
      apiDashboardTrend(),
      apiDashboardDimensions(),
      apiDashboardErrorTypes(),
      apiDashboardRecent(5),
    ])
    summary.value = s
    trend.value = t
    dimensions.value = d
    errorTypes.value = e
    recent.value = r
    // 先结束 loading，让 v-else-if 的图表容器渲染出来，nextTick 后模板 ref 才可用
    loading.value = false
    await nextTick()
    renderCharts()
  } catch (err) {
    errorMsg.value = getErrorMessage(err, '看板数据加载失败')
  } finally {
    loading.value = false
  }
}


onMounted(() => {
  load()
  window.addEventListener('resize', onResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', onResize)
  disposeCharts()
})
</script>

<template>
  <div class="page-shell">
    <div class="page-head">
      <div>
        <span class="section-label">Learning Dashboard</span>
        <h1 class="page-title">学习看板</h1>
        <p class="page-subtitle">汇总你的每一次批改，看见写作能力的变化轨迹。</p>
      </div>
      <RouterLink to="/topics">
        <el-button type="primary" plain>去写一篇</el-button>
      </RouterLink>
    </div>

    <el-alert
      v-if="errorMsg"
      :title="errorMsg"
      type="error"
      :closable="false"
      show-icon
      class="mb-20"
    />

    <div v-if="loading" class="panel loading-panel">
      <el-skeleton :rows="10" animated />
    </div>

    <!-- 空状态 -->
    <section v-else-if="summary && summary.total_corrections === 0" class="panel empty-state">
      <div class="empty-icon serif">Σ</div>
      <h2 class="empty-title serif">还没有批改数据</h2>
      <p class="muted empty-desc">
        完成第一篇作文的批改后，这里会展示你的累计篇数、平均分、最高分、练习天数，
        以及总分趋势、维度平均分和错误类型分布。
      </p>
      <el-button type="primary" size="large" @click="router.push('/topics')">去选题写作</el-button>
    </section>

    <template v-else-if="summary">
      <!-- 统计卡片 -->
      <section class="stat-grid">
        <div class="panel stat-card">
          <span class="stat-label">累计批改篇数</span>
          <div class="stat-value serif">{{ summary.total_corrections }}<span class="stat-unit">篇</span></div>
          <span class="stat-foot">含同一题目的多稿</span>
        </div>
        <div class="panel stat-card">
          <span class="stat-label">平均分</span>
          <div class="stat-value serif">{{ summary.avg_score }}<span class="stat-unit">/ 100</span></div>
          <span class="stat-foot">所有已批改稿件的总分均值</span>
        </div>
        <div class="panel stat-card">
          <span class="stat-label">最高分</span>
          <div class="stat-value serif">{{ summary.max_score }}<span class="stat-unit">/ 100</span></div>
          <span class="stat-foot">历史最佳表现</span>
        </div>
        <div class="panel stat-card">
          <span class="stat-label">练习天数</span>
          <div class="stat-value serif">{{ summary.practice_days }}<span class="stat-unit">天</span></div>
          <span class="stat-foot">有成功批改记录的自然日数</span>
        </div>
      </section>

      <!-- 总分趋势 -->
      <section class="panel chart-card">
        <div class="chart-head">
          <div>
            <span class="section-label">Score Trend</span>
            <h2 class="chart-title">总分趋势</h2>
          </div>
          <span class="chart-hint">点击数据点可查看对应批改结果</span>
        </div>
        <div ref="trendEl" class="chart chart-trend"></div>
      </section>

      <div class="chart-grid">
        <!-- 维度雷达 -->
        <section class="panel chart-card">
          <div class="chart-head">
            <div>
              <span class="section-label">Dimensions</span>
              <h2 class="chart-title">五维平均得分率</h2>
            </div>
          </div>
          <div ref="radarEl" class="chart chart-half"></div>
          <div class="dim-legend">
            <span v-for="d in dimensions" :key="d.dimension_key" class="dim-legend-item">
              {{ d.dimension_name }} <strong>{{ Math.round(d.avg_ratio * 100) }}%</strong>
            </span>
          </div>
        </section>

        <!-- 错误类型分布 -->
        <section class="panel chart-card">
          <div class="chart-head">
            <div>
              <span class="section-label">Error Types</span>
              <h2 class="chart-title">错误类型分布</h2>
            </div>
          </div>
          <div v-if="errorTypes.length" ref="errorEl" class="chart chart-half"></div>
          <div v-else class="chart-empty">你的批改记录中没有出现句级错误，很棒。</div>
        </section>
      </div>

      <!-- 最近批改 -->
      <section v-if="recent.length" class="panel recent-card">
        <div class="chart-head">
          <div>
            <span class="section-label">Recent</span>
            <h2 class="chart-title">最近批改</h2>
          </div>
        </div>
        <ul class="recent-list">
          <li
            v-for="item in recent"
            :key="item.correction_id"
            class="recent-item"
            role="button"
            tabindex="0"
            @click="router.push({ name: 'essay', params: { essayId: item.essay_id } })"
            @keyup.enter="router.push({ name: 'essay', params: { essayId: item.essay_id } })"
          >
            <div class="recent-main">
              <span class="recent-title serif">{{ item.topic_title }}</span>
              <span class="recent-meta">
                第 {{ item.attempt_no }} 稿 · {{ formatDateTime(item.created_at) }}
              </span>
            </div>
            <div class="recent-score">
              <strong>{{ item.total_score }}</strong>
              <span class="recent-band">{{ item.band || '' }} {{ bandLabel(item.band) }}</span>
              <span class="recent-arrow">→</span>
            </div>
          </li>
        </ul>
      </section>
    </template>
  </div>
</template>

<style scoped>
.mb-20 {
  margin-bottom: 20px;
}

.loading-panel {
  padding: 32px;
}

.empty-state {
  padding: 72px 32px;
  text-align: center;
}

.empty-icon {
  width: 64px;
  height: 64px;
  margin: 0 auto 20px;
  border-radius: 50%;
  background: var(--navy-soft);
  color: var(--navy);
  display: grid;
  place-items: center;
  font-size: 30px;
}

.empty-title {
  font-size: 24px;
  margin-bottom: 10px;
}

.empty-desc {
  max-width: 520px;
  margin: 0 auto 24px;
  line-height: 1.8;
}

.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 18px;
  margin-bottom: 20px;
}

.stat-card {
  padding: 22px 24px 18px;
  border-top: 3px solid var(--navy);
  display: flex;
  flex-direction: column;
}

.stat-label {
  font-size: 13px;
  color: var(--muted);
  letter-spacing: 0.04em;
}

.stat-value {
  font-size: 38px;
  line-height: 1.2;
  color: var(--ink);
  font-weight: 700;
  margin: 8px 0 6px;
}

.stat-unit {
  font-family: var(--font-sans);
  font-size: 13px;
  font-weight: 400;
  color: var(--muted);
  margin-left: 4px;
}

.stat-foot {
  font-size: 12px;
  color: var(--muted);
}

.chart-card {
  padding: 24px 26px;
  margin-bottom: 20px;
}

.chart-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.chart-title {
  font-size: 20px;
  margin-top: 2px;
}

.chart-hint {
  font-size: 12px;
  color: var(--muted);
}

.chart {
  width: 100%;
}

.chart-trend {
  height: 300px;
}

.chart-half {
  height: 290px;
}

.chart-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.chart-empty {
  height: 290px;
  display: grid;
  place-items: center;
  color: var(--muted);
  font-size: 14px;
  background: #fafbfd;
  border-radius: 10px;
  border: 1px dashed var(--rule);
}

.dim-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 16px;
  justify-content: center;
  margin-top: 4px;
  font-size: 13px;
  color: var(--muted);
}

.dim-legend-item strong {
  color: var(--navy);
}

.recent-card {
  padding: 24px 26px;
}

.recent-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.recent-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 8px;
  border-top: 1px solid var(--rule);
  cursor: pointer;
  border-radius: 6px;
  transition: background 0.15s ease;
}

.recent-item:hover,
.recent-item:focus-visible {
  background: var(--navy-soft);
  outline: none;
}

.recent-main {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.recent-title {
  color: var(--ink);
  font-size: 16px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.recent-meta {
  font-size: 12.5px;
  color: var(--muted);
}

.recent-score {
  display: flex;
  align-items: center;
  gap: 8px;
  white-space: nowrap;
  font-size: 13px;
  color: var(--muted);
}

.recent-score strong {
  font-size: 20px;
  color: var(--navy);
}

.recent-arrow {
  color: var(--navy);
  font-weight: 600;
}

@media (max-width: 960px) {
  .stat-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .chart-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .stat-grid {
    grid-template-columns: 1fr;
  }
}
</style>
