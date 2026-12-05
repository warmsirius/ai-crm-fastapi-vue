<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const active = computed(() => route.path)

onMounted(() => {
  if (authStore.menus.length === 0) {
    void authStore.fetchMe().catch(() => {
      // 失败提示已由 axios 拦截器展示
    })
  }
})

function onSelect(value: string) {
  if (value) void router.push(value)
}

async function onLogout() {
  await authStore.logout()
  await router.push('/login')
}
</script>

<template>
  <t-layout class="h-screen">
    <t-aside width="232px">
      <t-menu :value="active" @change="onSelect">
        <template #logo>
          <span class="px-2 text-base font-semibold">CRM 管理后台</span>
        </template>
        <template v-for="menu in authStore.menus" :key="menu.id">
          <t-sub-menu v-if="menu.children?.length" :value="String(menu.id)">
            <template #title>{{ menu.name }}</template>
            <t-menu-item
              v-for="child in menu.children"
              :key="child.id"
              :value="child.path"
            >
              {{ child.name }}
            </t-menu-item>
          </t-sub-menu>
          <t-menu-item v-else :value="menu.path">{{ menu.name }}</t-menu-item>
        </template>
      </t-menu>
    </t-aside>
    <t-layout>
      <t-header
        class="flex items-center justify-between border-b border-gray-200 bg-white px-6"
      >
        <span class="text-sm text-gray-500">企业级 CRM 后台管理系统</span>
        <div class="flex items-center gap-3">
          <span class="text-sm text-gray-700">
            {{ authStore.user?.name || authStore.user?.username || authStore.user?.email }}
          </span>
          <t-button variant="text" size="small" @click="onLogout">退出登录</t-button>
        </div>
      </t-header>
      <t-content class="overflow-auto bg-gray-100">
        <router-view />
      </t-content>
    </t-layout>
  </t-layout>
</template>
