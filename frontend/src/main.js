import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import 'element-plus/dist/index.css'

// ---- 设计系统（v0.16 全站改版）----
// 顺序不可调换：
//   1) tokens.css            定义设计令牌（唯一允许出现原始色值的地方）
//   2) element-overrides.css 把 Element Plus 的 CSS 变量接到令牌上（混合策略的关键）
//   3) base.css              重置、排版基线、焦点环、纸面与墨线工具类
import './styles/tokens.css'
import './styles/element-overrides.css'
import './styles/base.css'

import App from './App.vue'
import router from './router'

// ---------------------------------------------------------------------------
// v0.21：部署新版本后，旧页面的懒加载 chunk 已经不存在（hash 变了）→ 白屏。
// 这是"经常加载不出来、要手动刷新"最常见的原因。监听 Vite 的 preloadError，
// 自动刷新一次（用 sessionStorage 防死循环），用户就不必自己按 F5。
// ---------------------------------------------------------------------------
window.addEventListener('vite:preloadError', () => {
  const KEY = 'ct-chunk-reloaded'
  if (sessionStorage.getItem(KEY)) return   // 本次会话已刷过一次，避免死循环
  sessionStorage.setItem(KEY, '1')
  window.location.reload()
})



/**
 * 应用入口
 * 版本：v0.03 里程碑：前后端分离脚手架
 */
const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(ElementPlus, { locale: zhCn })

app.mount('#app')
