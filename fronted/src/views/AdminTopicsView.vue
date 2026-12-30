<script setup lang="ts">
import { reactive, ref, computed } from 'vue'
import { onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import {
  apiAdminActivateTopic,
  apiAdminCreateTopic,
  apiAdminDeactivateTopic,
  apiAdminGetSettings,
  apiAdminListTopics,
  apiAdminUpdateSettings,
  apiAdminUpdateTopic,
} from '@/api'
import { getErrorMessage } from '@/api/http'
import { LEVELS, LEVEL_LABELS, formatDateTime } from '@/utils/format'
import type { AdminTopic, Level, TopicPayload } from '@/types'

const MODEL_OPTIONS: Record<string, string> = {
  'deepseek-flash': 'deepseek-flash（DeepSeek-V4.1-Flash，推荐默认）',
  'deepseek-v4-pro': 'deepseek-v4-pro（DeepSeek-V4-Pro）',
}

// ---------- 全局设置 ----------
const allowedModels = ref<string[]>(['deepseek-flash', 'deepseek-v4-pro'])
const currentModel = ref('deepseek-flash')
const savingModel = ref(false)
const settingsError = ref('')

async function loadSettings() {
  try {
    const res = await apiAdminGetSettings()
    allowedModels.value = res.allowed_models
    currentModel.value = res.default_model
  } catch (e) {
    settingsError.value = getErrorMessage(e, '全局设置加载失败')
  }
}

async function saveSettings() {
  savingModel.value = true
  settingsError.value = ''
  try {
    const res = await apiAdminUpdateSettings(currentModel.value)
    currentModel.value = res.default_model
    ElMessage.success('默认批改模型已保存')
  } catch (e) {
    settingsError.value = getErrorMessage(e, '保存失败，请稍后重试')
    ElMessage.error(settingsError.value)
    await loadSettings()
  } finally {
    savingModel.value = false
  }
}

// ---------- 题目列表 ----------
const topics = ref<AdminTopic[]>([])
const loading = ref(false)
const listError = ref('')
const togglingId = ref<number | null>(null)

const activeCount = computed(() => topics.value.filter((t) => t.is_active === 1).length)

async function loadTopics() {
  loading.value = true
  listError.value = ''
  try {
    topics.value = await apiAdminListTopics()
  } catch (e) {
    listError.value = getErrorMessage(e, '题目列表加载失败')
  } finally {
    loading.value = false
  }
}

async function toggleActive(topic: AdminTopic) {
  if (togglingId.value !== null) return
  if (topic.is_active === 1) {
    try {
      await ElMessageBox.confirm(
        `下架后学生端将不再显示「${topic.title}」，已提交的作文与批改记录仍可查看。`,
        '确认下架题目',
        { confirmButtonText: '下架', cancelButtonText: '取消', type: 'warning' },
      )
    } catch {
      return
    }
  }
  togglingId.value = topic.id
  try {
    if (topic.is_active === 1) {
      await apiAdminDeactivateTopic(topic.id)
      ElMessage.success('题目已下架')
    } else {
      await apiAdminActivateTopic(topic.id)
      ElMessage.success('题目已上架')
    }
    await loadTopics()
  } catch (e) {
    ElMessage.error(getErrorMessage(e, '操作失败，请稍后重试'))
  } finally {
    togglingId.value = null
  }
}

// ---------- 新增 / 编辑 ----------
const dialogVisible = ref(false)
const editingId = ref<number | null>(null)
const formRef = ref<FormInstance>()
const saving = ref(false)
const form = reactive<{
  title: string
  prompt: string
  level: Level
  category: string
  min_words: number
  max_words: number
}>({
  title: '',
  prompt: '',
  level: 'CET4',
  category: '',
  min_words: 80,
  max_words: 200,
})

const rules: FormRules = {
  title: [{ required: true, message: '请输入题目标题', trigger: 'blur' }],
  prompt: [{ required: true, message: '请输入完整写作要求', trigger: 'blur' }],
  level: [{ required: true, message: '请选择难度', trigger: 'change' }],
  min_words: [{ required: true, message: '请输入最少字数', trigger: 'blur' }],
  max_words: [
    { required: true, message: '请输入最多字数', trigger: 'blur' },
    {
      validator: (_rule, value: number, callback) => {
        if (value < form.min_words) return callback(new Error('最多字数不能小于最少字数'))
        callback()
      },
      trigger: 'blur',
    },
  ],
}

function resetForm() {
  form.title = ''
  form.prompt = ''
  form.level = 'CET4'
  form.category = ''
  form.min_words = 80
  form.max_words = 200
  formRef.value?.clearValidate()
}

function openCreate() {
  editingId.value = null
  resetForm()
  dialogVisible.value = true
}

function openEdit(topic: AdminTopic) {
  editingId.value = topic.id
  form.title = topic.title
  form.prompt = topic.prompt
  form.level = topic.level as Level
  form.category = topic.category ?? ''
  form.min_words = topic.min_words
  form.max_words = topic.max_words
  formRef.value?.clearValidate()
  dialogVisible.value = true
}

async function submitForm() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  if (form.min_words > form.max_words) {
    ElMessage.warning('最少字数不能大于最多字数')
    return
  }
  const payload: TopicPayload = {
    title: form.title.trim(),
    prompt: form.prompt.trim(),
    level: form.level,
    category: form.category.trim() || null,
    min_words: Number(form.min_words),
    max_words: Number(form.max_words),
  }
  saving.value = true
  try {
    if (editingId.value === null) {
      await apiAdminCreateTopic(payload)
      ElMessage.success('题目已新增，学生端列表立即可见')
    } else {
      await apiAdminUpdateTopic(editingId.value, payload)
      ElMessage.success('题目已更新')
    }
    dialogVisible.value = false
    await loadTopics()
  } catch (e) {
    ElMessage.error(getErrorMessage(e, '保存失败，请检查表单内容'))
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadSettings()
  loadTopics()
})
</script>

<template>
  <div class="page-shell">
    <div class="page-head">
      <div>
        <span class="section-label">Admin</span>
        <h1 class="page-title">题目管理</h1>
        <p class="page-subtitle">维护作文题目（下架而非删除），并设定所有学生共用的默认批改模型。</p>
      </div>
      <el-button type="primary" @click="openCreate">＋ 新增题目</el-button>
    </div>

    <!-- 全局设置 -->
    <section class="panel settings-card">
      <div class="settings-info">
        <span class="section-label">Global Settings</span>
        <h2 class="settings-title">全局设置 · 默认批改模型</h2>
        <p class="muted settings-desc">
          保存后，所有学生新提交的作文都使用该模型批改；学生端不提供模型选择入口。
        </p>
      </div>
      <div class="settings-control">
        <el-select v-model="currentModel" class="model-select" :disabled="savingModel">
          <el-option
            v-for="m in allowedModels"
            :key="m"
            :label="MODEL_OPTIONS[m] || m"
            :value="m"
          />
        </el-select>
        <el-button type="primary" :loading="savingModel" @click="saveSettings">保存设置</el-button>
      </div>
      <el-alert
        v-if="settingsError"
        :title="settingsError"
        type="error"
        :closable="false"
        show-icon
        class="settings-alert"
      />
    </section>

    <!-- 题目表格 -->
    <section class="panel table-card">
      <div class="table-head">
        <div>
          <h2 class="table-title">全部题目</h2>
          <p class="muted table-sub">共 {{ topics.length }} 道，已上架 {{ activeCount }} 道</p>
        </div>
        <el-button text :loading="loading" @click="loadTopics">刷新</el-button>
      </div>

      <el-alert
        v-if="listError"
        :title="listError"
        type="error"
        :closable="false"
        show-icon
        class="mb-12"
      />

      <el-table :data="topics" v-loading="loading" style="width: 100%" row-key="id">
        <el-table-column prop="title" label="标题" min-width="220">
          <template #default="{ row }">
            <div class="cell-title">
              <span class="serif">{{ row.title }}</span>
              <span v-if="row.category" class="cell-category">{{ row.category }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="难度" width="92">
          <template #default="{ row }">
            <span class="level-badge">{{ LEVEL_LABELS[row.level] || row.level }}</span>
          </template>
        </el-table-column>
        <el-table-column label="字数范围" width="110">
          <template #default="{ row }">{{ row.min_words }}–{{ row.max_words }} 词</template>
        </el-table-column>
        <el-table-column label="状态" width="96">
          <template #default="{ row }">
            <el-tag v-if="row.is_active === 1" type="success" effect="light" size="small">已上架</el-tag>
            <el-tag v-else type="info" effect="light" size="small">已下架</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="更新时间" width="150">
          <template #default="{ row }">
            <span class="muted time-cell">{{ formatDateTime(row.updated_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button
              link
              :type="row.is_active === 1 ? 'danger' : 'success'"
              :loading="togglingId === row.id"
              @click="toggleActive(row)"
            >
              {{ row.is_active === 1 ? '下架' : '上架' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>

    <!-- 新增 / 编辑弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="editingId === null ? '新增题目' : '编辑题目'"
      width="660px"
      :close-on-click-modal="false"
      top="6vh"
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <el-form-item label="题目标题" prop="title">
          <el-input v-model="form.title" placeholder="例如：The Importance of Learning from Mistakes" maxlength="200" show-word-limit />
        </el-form-item>
        <el-form-item label="写作要求（完整文字要求，将展示在写作页）" prop="prompt">
          <el-input
            v-model="form.prompt"
            type="textarea"
            :autosize="{ minRows: 5, maxRows: 12 }"
            placeholder="Directions: ..."
          />
        </el-form-item>
        <div class="form-row">
          <el-form-item label="难度" prop="level" class="form-col">
            <el-select v-model="form.level" style="width: 100%">
              <el-option v-for="lv in LEVELS" :key="lv" :label="LEVEL_LABELS[lv]" :value="lv" />
            </el-select>
          </el-form-item>
          <el-form-item label="文体分类（选填）" prop="category" class="form-col">
            <el-input v-model="form.category" placeholder="如：议论文 / 书信 / 图表描述" maxlength="50" />
          </el-form-item>
        </div>
        <div class="form-row">
          <el-form-item label="最少字数（词）" prop="min_words" class="form-col">
            <el-input-number v-model="form.min_words" :min="1" :max="2000" controls-position="right" style="width: 100%" />
          </el-form-item>
          <el-form-item label="最多字数（词）" prop="max_words" class="form-col">
            <el-input-number v-model="form.max_words" :min="1" :max="2000" controls-position="right" style="width: 100%" />
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <el-button :disabled="saving" @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitForm">
          {{ editingId === null ? '新增题目' : '保存修改' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.settings-card {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 20px 32px;
  align-items: center;
  padding: 24px 28px;
  margin-bottom: 20px;
  border-left: 4px solid var(--navy);
}

.settings-title {
  font-size: 21px;
  margin: 2px 0 6px;
}

.settings-desc {
  font-size: 13.5px;
  max-width: 520px;
}

.settings-control {
  display: flex;
  gap: 10px;
  align-items: center;
}

.model-select {
  width: 320px;
}

.settings-alert {
  grid-column: 1 / -1;
}

.table-card {
  padding: 22px 24px 12px;
}

.table-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 14px;
}

.table-title {
  font-size: 20px;
}

.table-sub {
  font-size: 13px;
  margin-top: 2px;
}

.mb-12 {
  margin-bottom: 12px;
}

.cell-title {
  display: flex;
  flex-direction: column;
  gap: 2px;
  color: var(--ink);
}

.cell-category {
  font-size: 12px;
  color: var(--muted);
}

.level-badge {
  background: var(--navy-soft);
  color: var(--navy);
  border: 1px solid var(--navy-line);
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 12.5px;
  font-weight: 600;
  white-space: nowrap;
}

.time-cell {
  font-size: 12.5px;
}

.form-row {
  display: flex;
  gap: 16px;
}

.form-col {
  flex: 1;
}

@media (max-width: 860px) {
  .settings-card {
    grid-template-columns: 1fr;
  }

  .settings-control {
    flex-wrap: wrap;
  }

  .model-select {
    width: 100%;
  }

  .form-row {
    flex-direction: column;
    gap: 0;
  }
}
</style>
