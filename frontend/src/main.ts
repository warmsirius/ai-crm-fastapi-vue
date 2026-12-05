import { createPinia } from 'pinia'
import { createApp } from 'vue'

import TDesign from 'tdesign-vue-next'
// research.md D4：TDesign 样式必须在 Tailwind 入口之前导入
import 'tdesign-vue-next/es/style/index.css'
import './style.css'

import App from './App.vue'
import { router } from './router'

createApp(App).use(createPinia()).use(router).use(TDesign).mount('#app')
