<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { FormInstance, FormRules } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { getErrorMessage, IS_DEMO } from '@/api/http'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const formRef = ref<FormInstance>()
const form = reactive({ username: '', password: '' })
const loading = ref(false)
const errorMsg = ref('')

const rules: FormRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function submit() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  errorMsg.value = ''
  try {
    await auth.login(form.username.trim(), form.password)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/topics'
    router.push(redirect)
  } catch (e) {
    errorMsg.value = getErrorMessage(e, '登录失败，请检查用户名和密码')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <section class="auth-aside">
      <div class="aside-inner">
        <div class="aside-mark serif">写</div>
        <h1 class="aside-title serif">写下来，<br />让每一次修改都有回响。</h1>
        <p class="aside-desc">
          选择题目、在线写作，由大语言模型从语法、词汇、结构、内容与连贯五个维度批改，
          逐句讲解并给出改写范文，所有进步沉淀为你的个人学习看板。
        </p>
        <ul class="aside-points">
          <li>5 维评分 · 总分百制与等级</li>
          <li>句级错误定位与中文讲解</li>
          <li>同题多稿对比进步轨迹</li>
        </ul>
      </div>
    </section>

    <section class="auth-main">
      <div class="auth-card">
        <span class="section-label">Welcome back</span>
        <h2 class="auth-title">登录</h2>
        <p class="auth-sub">使用你的账号继续写作与批改。</p>

        <el-alert
          v-if="IS_DEMO"
          title="当前为静态演示版：任意用户名和密码均可登录（用户名填 admin 可体验管理员端），数据仅保存在本机浏览器中。"
          type="info"
          :closable="false"
          show-icon
          class="auth-alert"
        />

        <el-alert
          v-if="errorMsg"
          :title="errorMsg"
          type="error"
          :closable="false"
          show-icon
          class="auth-alert"
        />

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
          size="large"
          @submit.prevent="submit"
        >
          <el-form-item label="用户名" prop="username">
            <el-input v-model="form.username" placeholder="请输入用户名" autocomplete="username" />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="请输入密码"
              show-password
              autocomplete="current-password"
              @keyup.enter="submit"
            />
          </el-form-item>
          <el-button type="primary" class="submit-btn" :loading="loading" @click="submit">
            登录
          </el-button>
        </el-form>

        <p class="auth-switch">
          还没有账号？<RouterLink to="/register">立即注册</RouterLink>
        </p>
      </div>
    </section>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: grid;
  grid-template-columns: minmax(360px, 0.95fr) 1.05fr;
  background: var(--surface);
}

.auth-aside {
  position: relative;
  overflow: hidden;
  background: linear-gradient(160deg, #16325c 0%, #1b3a6b 55%, #244a82 100%);
  color: #fff;
  display: flex;
  align-items: center;
  padding: 64px;
}

.auth-aside::before {
  content: '';
  position: absolute;
  inset: 0;
  background-image:
    radial-gradient(circle at 85% 15%, rgba(255, 255, 255, 0.12), transparent 42%),
    repeating-linear-gradient(
      115deg,
      rgba(255, 255, 255, 0.045) 0,
      rgba(255, 255, 255, 0.045) 1px,
      transparent 1px,
      transparent 26px
    );
  pointer-events: none;
}

.aside-inner {
  position: relative;
  max-width: 440px;
}

.aside-mark {
  width: 48px;
  height: 48px;
  display: grid;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, 0.55);
  border-radius: 10px;
  font-size: 24px;
  margin-bottom: 40px;
}

.aside-title {
  color: #fff;
  font-size: 40px;
  line-height: 1.35;
  margin-bottom: 24px;
}

.aside-desc {
  color: rgba(255, 255, 255, 0.82);
  font-size: 15px;
  line-height: 1.9;
  margin-bottom: 32px;
}

.aside-points {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 12px;
  color: rgba(255, 255, 255, 0.9);
  font-size: 14px;
}

.aside-points li {
  padding-left: 20px;
  position: relative;
}

.aside-points li::before {
  content: '';
  position: absolute;
  left: 0;
  top: 9px;
  width: 8px;
  height: 1px;
  background: rgba(255, 255, 255, 0.7);
}

.auth-main {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48px 24px;
  background: var(--surface);
}

.auth-card {
  width: min(420px, 100%);
}

.auth-title {
  font-size: 32px;
  margin-top: 8px;
}

.auth-sub {
  color: var(--muted);
  margin: 8px 0 28px;
  font-size: 14px;
}

.auth-alert {
  margin-bottom: 18px;
}

.submit-btn {
  width: 100%;
  margin-top: 6px;
  height: 44px;
  font-size: 15px;
}

.auth-switch {
  margin-top: 22px;
  text-align: center;
  font-size: 14px;
  color: var(--muted);
}

.auth-switch a {
  font-weight: 600;
}

@media (max-width: 900px) {
  .auth-page {
    grid-template-columns: 1fr;
  }

  .auth-aside {
    padding: 40px 28px;
  }

  .aside-title {
    font-size: 28px;
    margin-bottom: 14px;
  }

  .aside-points {
    display: none;
  }

  .aside-mark {
    margin-bottom: 20px;
  }
}
</style>
