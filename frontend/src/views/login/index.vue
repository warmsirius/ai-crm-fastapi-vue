<script setup lang="ts">
import type { FormProps, SubmitContext } from 'tdesign-vue-next'
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

// shortcut: 预填内置超管凭证，仅便于本地开发；生产部署前必须移除
const DEV_ACCOUNT = { email: 'admin@crm.local', password: 'Admin@123456' }

const form = reactive({ ...DEV_ACCOUNT })
const loading = ref(false)

const rules: FormProps['rules'] = {
  email: [{ required: true, message: '请输入邮箱', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function onSubmit({ validateResult }: SubmitContext) {
  if (validateResult !== true) return
  loading.value = true
  try {
    await authStore.login(form.email, form.password)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
    await router.push(redirect)
  } catch {
    // 失败提示已由 axios 拦截器展示后端 message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="flex min-h-screen items-center justify-center bg-gray-100">
    <div class="w-96 rounded-lg bg-white p-8 shadow-md">
      <h1 class="mb-6 text-center text-xl font-semibold text-gray-800">CRM 管理后台</h1>
      <t-form :data="form" :rules="rules" label-width="0" @submit="onSubmit">
        <t-form-item name="email">
          <t-input v-model="form.email" clearable placeholder="邮箱" />
        </t-form-item>
        <t-form-item name="password">
          <t-input
            v-model="form.password"
            type="password"
            clearable
            placeholder="密码"
          />
        </t-form-item>
        <t-form-item>
          <t-button type="submit" block :loading="loading">登 录</t-button>
        </t-form-item>
      </t-form>
    </div>
  </div>
</template>
