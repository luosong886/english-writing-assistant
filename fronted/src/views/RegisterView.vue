<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import type { FormInstance, FormRules } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { getErrorMessage } from '@/api/http'

const router = useRouter()
const auth = useAuthStore()

const formRef = ref<FormInstance>()
const form = reactive({ username: '', email: '', password: '', confirm: '' })
const loading = ref(false)
const errorMsg = ref('')

const rules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 1, max: 32, message: '用户名长度不超过 32 个字符', trigger: 'blur' },
  ],
  email: [
    {
      validator: (_rule, value: string, callback) => {
        if (!value || value.trim() === '') return callback()
        if (!value.includes('@')) return callback(new Error('邮箱格式不正确'))
        callback()
      },
      trigger: 'blur',
    },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少 6 位', trigger: 'blur' },
    { max: 72, message: '密码过长', trigger: 'blur' },
  ],
  confirm: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    {
      validator: (_rule, value: string, callback) => {
        if (value !== form.password) return callback(new Error('两次输入的密码不一致'))
        callback()
      },
      trigger: 'blur',
    },
  ],
}

async function submit() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  errorMsg.value = ''
  try {
    await auth.register({
      username: form.username.trim(),
      password: form.password,
      email: form.email.trim() || null,
    })
    router.push('/topics')
  } catch (e) {
    errorMsg.value = getErrorMessage(e, '注册失败，请稍后重试')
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
        <h1 class="aside-title serif">从第一篇开始，<br />记录你的写作成长。</h1>
        <p class="aside-desc">
          注册只需用户名与密码，邮箱为选填项。注册成功后自动登录，即可挑选题目开始写作。
        </p>
        <ul class="aside-points">
          <li>无需邮箱验证，马上开始</li>
          <li>预置四级、六级、考研、雅思题目</li>
          <li>每次修改保存为新稿，历史全保留</li>
        </ul>
      </div>
    </section>

    <section class="auth-main">
      <div class="auth-card">
        <span class="section-label">Create account</span>
        <h2 class="auth-title">注册</h2>
        <p class="auth-sub">填写以下信息创建学生账号。</p>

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
            <el-input v-model="form.username" placeholder="用于登录，如 zhangsan" autocomplete="username" />
          </el-form-item>
          <el-form-item label="邮箱（选填）" prop="email">
            <el-input v-model="form.email" placeholder="example@mail.com" autocomplete="email" />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="至少 6 位"
              show-password
              autocomplete="new-password"
            />
          </el-form-item>
          <el-form-item label="确认密码" prop="confirm">
            <el-input
              v-model="form.confirm"
              type="password"
              placeholder="再次输入密码"
              show-password
              autocomplete="new-password"
              @keyup.enter="submit"
            />
          </el-form-item>
          <el-button type="primary" class="submit-btn" :loading="loading" @click="submit">
            注册并登录
          </el-button>
        </el-form>

        <p class="auth-switch">
          已有账号？<RouterLink to="/login">去登录</RouterLink>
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
  margin: 8px 0 24px;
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
