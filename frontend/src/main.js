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
// v0.22：**不再让页面静默空白**。
// 组件渲染出错时，Vue 只会把该区域留白、控制台报错 —— 用户看到的就是"空白页"。
// 这里接住三类错误，在页面顶部显示一条可关闭的提示条，并把细节存到 localStorage，
// 用户截图就能定位（不用再靠猜）。
// ---------------------------------------------------------------------------
function renderErrorBanner(msg) {
  try {
    const old = document.getElementById('ct-error-banner')
    if (old) old.remove()
    const bar = document.createElement('div')
    bar.id = 'ct-error-banner'
    bar.style.cssText = [
      'position:fixed', 'top:0', 'left:0', 'right:0', 'z-index:99999',
      'display:flex', 'gap:12px', 'align-items:center', 'justify-content:center',
      'padding:8px 14px', 'font:13px/1.5 "Microsoft YaHei",sans-serif',
      'background:#8c3b5a', 'color:#fff', 'box-shadow:0 2px 8px rgba(0,0,0,.2)'
    ].join(';')
    bar.innerHTML = '<span>页面渲染出错：' +
      String(msg).replace(/[<>&]/g, (c) => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;' }[c])).slice(0, 160) +
      '</span><button style="padding:3px 10px;border:0;border-radius:4px;background:#fff;color:#8c3b5a;cursor:pointer">刷新</button>'
    bar.querySelector('button').onclick = () => window.location.reload()
    document.body.appendChild(bar)
    try {
      localStorage.setItem('ct-last-error', JSON.stringify({ msg: String(msg).slice(0, 500), at: new Date().toISOString(), url: location.href }))
    } catch (e) { /* ignore */ }
  } catch (e) { /* ignore */ }
}

window.addEventListener('error', (e) => {
  if (e.target && e.target.tagName) return   // 资源加载错误由图片兜底处理
  renderErrorBanner(e.message || 'unknown error')
})
window.addEventListener('unhandledrejection', (e) => {
  renderErrorBanner((e.reason && (e.reason.message || e.reason)) || 'unhandled rejection')
})



// ---------------------------------------------------------------------------
// v0.22：图片加载失败的全局兜底。
// 之前某个商品的图片文件被清理掉后，详情页整块显示「加载失败」很吓人；
// 这里在捕获阶段统一把失败图片换成默认图，用户看到的是占位图而不是报错。
// ---------------------------------------------------------------------------
const DEFAULT_IMG = '/demo-images/default.png'
window.addEventListener(
  'error',
  (e) => {
    const el = e.target
    if (el && el.tagName === 'IMG' && !el.dataset.fallbackApplied) {
      el.dataset.fallbackApplied = '1'
      el.src = DEFAULT_IMG
    }
  },
  true
)



// ---------------------------------------------------------------------------
// v0.21：部署新版本后，旧页面的懒加载 chunk 已经不存在（hash 变了）→ 白屏。
// 这是"经常加载不出来、要手动刷新"最常见的原因。监听 Vite 的 preloadError，
// 自动刷新一次（用 sessionStorage 防死循环），用户就不必自己按 F5。
// ---------------------------------------------------------------------------
window.addEventListener('vite:preloadError', (event) => {
  const KEY = 'ct-chunk-reloaded'
  // ① 隐私模式/企业策略下 sessionStorage 可能抛 SecurityError —— 必须兜住，
  //    否则异常会让整个处理器中断（既不刷新也不提示，比不修更难查）
  let already = false
  try {
    already = sessionStorage.getItem(KEY) === '1'
    if (!already) sessionStorage.setItem(KEY, '1')
  } catch (e) {
    already = true   // 拿不到存储就当作"已刷过"，宁可不刷也不冒死循环风险
  }
  // ② 留痕：自动刷新会掩盖问题，至少在控制台写一条（方便排查/论文取证）
  console.warn('[chunk] 资源加载失败，自动刷新一次；原因：', event?.payload?.error || event)
  if (already) return
  window.location.reload()
})



/**
 * 应用入口
 * 版本：v0.03 里程碑：前后端分离脚手架
 */
const app = createApp(App)

// 组件渲染错误也走同一条提示条（Vue 会吞掉错误并只留白）
app.config.errorHandler = (err, instance, info) => {
  console.error("[render error]", err, info)
  renderErrorBanner((err && err.message) || info || "render error")
}

app.use(createPinia())
app.use(router)
app.use(ElementPlus, { locale: zhCn })

app.mount('#app')
