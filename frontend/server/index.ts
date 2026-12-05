import { fileURLToPath } from 'node:url'
import path from 'node:path'

import { APIError } from 'better-auth'
import { toNodeHandler } from 'better-auth/node'
import express from 'express'

import { auth } from './auth'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const PORT = Number(process.env.PORT ?? 3000)
const BACKEND_URL = process.env.BACKEND_URL ?? 'http://localhost:8000'

const app = express()

// better-auth handler 必须挂在 body 解析中间件之前（自行解析请求体）
app.all('/api/auth/*', toNodeHandler(auth))

app.use(express.json())

// /api/v1/* 反代到 FastAPI 业务后端（统一入口，浏览器无跨域）
app.use('/api/v1', async (req, res) => {
  try {
    const response = await fetch(BACKEND_URL + req.originalUrl, {
      method: req.method,
      headers: {
        authorization: req.headers.authorization ?? '',
        'content-type': req.headers['content-type'] ?? 'application/json',
        accept: req.headers.accept ?? 'application/json',
      },
      body: ['GET', 'HEAD'].includes(req.method) ? undefined : JSON.stringify(req.body),
      signal: AbortSignal.timeout(15000),
    })
    res.status(response.status)
    response.headers.forEach((value, key) => {
      // 逐跳头与压缩头由 Node 自行处理，不透传
      if (!['content-encoding', 'content-length', 'transfer-encoding', 'connection'].includes(key)) {
        res.setHeader(key, value)
      }
    })
    res.send(Buffer.from(await response.arrayBuffer()))
  } catch (error) {
    console.error('[proxy] 业务后端不可用:', BACKEND_URL, error)
    res.status(502).json({ code: 50001, message: '业务后端不可用', data: null })
  }
})

// 托管构建产物 + SPA fallback
const distDir = path.resolve(__dirname, '../dist')
app.use(express.static(distDir))
app.get('*', (_req, res) => {
  res.sendFile(path.join(distDir, 'index.html'))
})

/** 启动时幂等引导内置管理员（已存在则跳过） */
async function ensureAdmin(): Promise<void> {
  try {
    await auth.api.signUpEmail({
      body: {
        email: 'admin@crm.local',
        password: 'Admin@123456',
        name: '超级管理员',
      },
    })
    console.log('[bootstrap] 内置管理员已创建: admin@crm.local')
  } catch (error) {
    if (error instanceof APIError && (error.status === 422 || /exist/i.test(error.message))) {
      console.log('[bootstrap] 内置管理员已存在，跳过')
      return
    }
    throw error
  }
}

async function main(): Promise<void> {
  await ensureAdmin()
  app.listen(PORT, () => {
    console.log(
      `[server] frontend 统一入口已启动: http://localhost:${PORT}（业务后端: ${BACKEND_URL}）`,
    )
  })
}

void main()
