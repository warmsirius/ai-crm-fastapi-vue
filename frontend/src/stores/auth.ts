import { defineStore } from 'pinia'
import { ref } from 'vue'

import { request } from '@/api/client'

export interface UserInfo {
  id: string
  username?: string
  name?: string
  email?: string
  status?: number
}

/** 可见菜单树节点（GET /auth/me 返回） */
export interface MenuItem {
  id: number
  name: string
  path: string
  children?: MenuItem[]
}

interface LoginResult {
  accessToken: string
  user: UserInfo
}

interface MeResult {
  user: UserInfo
  permissions: string[]
  menus: MenuItem[]
}

const TOKEN_KEY = 'crm_token'
const USER_KEY = 'crm_user'

function loadStoredUser(): UserInfo | null {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) ?? 'null') as UserInfo | null
  } catch {
    return null
  }
}

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string>(localStorage.getItem(TOKEN_KEY) ?? '')
  const user = ref<UserInfo | null>(loadStoredUser())
  const permissions = ref<string[]>([])
  const menus = ref<MenuItem[]>([])

  async function login(email: string, password: string): Promise<void> {
    const result = await request.post<LoginResult>('/auth/login/password', { email, password })
    token.value = result.accessToken
    user.value = result.user
    localStorage.setItem(TOKEN_KEY, result.accessToken)
    localStorage.setItem(USER_KEY, JSON.stringify(result.user))
    await fetchMe()
  }

  async function fetchMe(): Promise<void> {
    const me = await request.get<MeResult>('/auth/me')
    user.value = me.user
    permissions.value = me.permissions
    menus.value = me.menus
    localStorage.setItem(USER_KEY, JSON.stringify(me.user))
  }

  async function logout(): Promise<void> {
    try {
      await request.post('/auth/logout')
    } catch {
      // 注销接口失败不阻断本地登出
    }
    reset()
  }

  function reset(): void {
    token.value = ''
    user.value = null
    permissions.value = []
    menus.value = []
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  }

  return { token, user, permissions, menus, login, fetchMe, logout, reset }
})
