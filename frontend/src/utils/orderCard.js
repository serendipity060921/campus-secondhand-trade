/**
 * 订单系统卡片（v0.21）的展示规则 —— 抽成纯函数，便于单测。
 *
 * 为什么从 Chat.vue 里抽出来：
 *   这些规则是"谁该看到什么、给不给按钮"的业务判断，最容易被改错（BUG-30 就是漏了收件人判断）。
 *   放在组件里只能靠端到端测；抽成纯函数后可以毫秒级回归。
 */

/** 是否是发给「我」的订单卡片 */
export function isOrderCard(msg, myId) {
  return !!msg && msg.type === 3 && msg.toUserId === myId
}

/** 卡片标题：正文第一行 */
export function cardTitle(msg) {
  return String((msg && msg.content) || '').split('\n')[0]
}

/** 卡片说明：其余行合并 */
export function cardDesc(msg) {
  return String((msg && msg.content) || '')
    .split('\n')
    .slice(1)
    .join(' ')
}

/** 按钮文案：只有"该你动手"的阶段才给，其它返回空串 */
export function cardActionLabel(msg) {
  if (!msg) return ''
  if (msg.action === 'PAY') return '去支付'
  if (msg.action === 'DELIVER') return '去发货'
  if (msg.action === 'RECEIVE') return '去收货'
  return ''
}

/** 按钮点击后跳转的路径（不跳=空串） */
export function orderCardActionPath(msg) {
  return msg && msg.orderId ? `/orders/${msg.orderId}` : ''
}
