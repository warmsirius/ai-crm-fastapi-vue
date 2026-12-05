import pg from 'pg'

import { betterAuth } from 'better-auth'
import { jwt } from 'better-auth/plugins'

// better-auth 自有表（user/session/account/verification/jwks）与业务库 users 共存，表名不冲突
const pool = new pg.Pool({
  connectionString: process.env.DATABASE_URL ?? 'postgresql://crm:crm@localhost:5432/crm',
})

export const auth = betterAuth({
  database: pool,
  baseURL: process.env.BETTER_AUTH_URL ?? 'http://localhost:3000',
  secret: process.env.BETTER_AUTH_SECRET ?? 'crm-dev-secret-do-not-use-in-prod',
  emailAndPassword: {
    enabled: true,
  },
  socialProviders: {
    // 平台参数经部署环境变量静态配置，均设置才注册该 provider
    ...(process.env.GOOGLE_CLIENT_ID && process.env.GOOGLE_CLIENT_SECRET
      ? {
          google: {
            clientId: process.env.GOOGLE_CLIENT_ID,
            clientSecret: process.env.GOOGLE_CLIENT_SECRET,
          },
        }
      : {}),
    ...(process.env.WECHAT_CLIENT_ID && process.env.WECHAT_CLIENT_SECRET
      ? {
          wechat: {
            clientId: process.env.WECHAT_CLIENT_ID,
            clientSecret: process.env.WECHAT_CLIENT_SECRET,
          },
        }
      : {}),
  },
  plugins: [
    jwt({
      jwt: {
        // backend 从 JWT claims 自动建号（sub=user.id、username=email、name=name），无需二次调认证端点；
        // iss/aud 默认取 baseURL，exp 默认 15m
        definePayload: ({ user }) => ({
          email: user.email,
          name: user.name,
        }),
      },
    }),
  ],
})

export default auth
