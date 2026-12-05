import axios, { type AxiosRequestConfig } from 'axios'
import { MessagePlugin } from 'tdesign-vue-next'

import { useAuthStore } from '@/stores/auth'
import { router } from '@/router'

/** 统一响应信封（contracts/api.md） */
interface Envelope<T = unknown> {
  code: number
  message: string
  data: T
}

const client = axios.create({
  baseURL: '/api/v1',
  timeout: 15000,
})

client.interceptors.request.use((config) => {
  const store = useAuthStore()
  if (store.token) config.headers.Authorization = `Bearer ${store.token}`
  return config
})

/** 40101 未登录 / 40102 会话过期 → 清空会话并跳登录页（携带回跳地址） */
function redirectToLogin() {
  useAuthStore().reset()
  const current = router.currentRoute.value
  if (current.path !== '/login') {
    void router.push({ path: '/login', query: { redirect: current.fullPath } })
  }
}

client.interceptors.response.use(
  (response) => {
    const body = response.data as Envelope
    // 非信封结构（如二进制流）原样放行
    if (!body || typeof body.code !== 'number') return body as unknown as typeof response
    if (body.code !== 0) {
      void MessagePlugin.error(body.message || '请求失败')
      return Promise.reject(new Error(body.message || '请求失败'))
    }
    return body.data as unknown as typeof response
  },
  (error) => {
    const body = error.response?.data as Envelope | undefined
    const message = body?.message || '网络异常，请稍后重试'
    if (body?.code === 40101 || body?.code === 40102) {
      redirectToLogin()
    } else {
      void MessagePlugin.error(message)
    }
    return Promise.reject(new Error(message))
  },
)

/** 信封已由拦截器解包，泛型直接标注业务数据类型 */
export const request = {
  get: <T>(url: string, config?: AxiosRequestConfig) => client.get<T, T>(url, config),
  post: <T>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
    client.post<T, T>(url, data, config),
  put: <T>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
    client.put<T, T>(url, data, config),
  patch: <T>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
    client.patch<T, T>(url, data, config),
  delete: <T>(url: string, config?: AxiosRequestConfig) => client.delete<T, T>(url, config),
}
