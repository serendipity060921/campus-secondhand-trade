/**
 * 订单系统卡片的展示规则（v0.21）
 *
 * 纯 node 直跑：node tests/unit/order-card.test.mjs
 * 重点回归 BUG-30：卡片必须只显示给"收件人"，否则卖家会看到发给买家的「去收货」。
 */
import assert from 'node:assert/strict'
import {
  isOrderCard,
  cardTitle,
  cardDesc,
  cardActionLabel,
  orderCardActionPath
} from '../../frontend/src/utils/orderCard.js'

let n = 0
function t(name, fn) {
  fn()
  n += 1
  console.log('  ✓ ' + name)
}

const ME = 7

function card(over = {}) {
  return {
    type: 3,
    toUserId: ME,
    orderId: 50,
    action: null,
    content: '买家已付款，等待你发货\n请与买家约定时间地点',
    ...over
  }
}

console.log('[orderCard] 订单卡片展示规则（v0.21）')

t('★ 卡片只对自己可见（BUG-30 回归：发给别人 = 不显示）', () => {
  assert.equal(isOrderCard(card(), ME), true)
  assert.equal(isOrderCard(card({ toUserId: 1 }), ME), false)
  assert.equal(isOrderCard(card({ type: 2 }), ME), false) // 普通私信
  assert.equal(isOrderCard(null, ME), false)
})

t('标题取第一行，说明取其余行', () => {
  const c = card()
  assert.equal(cardTitle(c), '买家已付款，等待你发货')
  assert.equal(cardDesc(c), '请与买家约定时间地点')
})

t('只有一行的卡片：说明为空（不报错）', () => {
  assert.equal(cardTitle(card({ content: '仅标题' })), '仅标题')
  assert.equal(cardDesc(card({ content: '仅标题' })), '')
})

t('content 为空/null 时不崩', () => {
  assert.equal(cardTitle({}), '')
  assert.equal(cardDesc(null), '')
})

t('★ 按钮只在"该我动手"的阶段出现', () => {
  assert.equal(cardActionLabel(card({ action: 'PAY' })), '去支付')
  assert.equal(cardActionLabel(card({ action: 'DELIVER' })), '去发货')
  assert.equal(cardActionLabel(card({ action: 'RECEIVE' })), '去收货')
  assert.equal(cardActionLabel(card({ action: null })), '')
  assert.equal(cardActionLabel(card({ action: 'UNKNOWN' })), '')
})

t('按钮跳转路径带订单号；没有订单号则不给路径', () => {
  assert.equal(orderCardActionPath(card()), '/orders/50')
  assert.equal(orderCardActionPath(card({ orderId: null })), '')
})

t('★ 四种"只通知、不需要动手"的卡片都没有按钮', () => {
  const noticeOnly = [
    '买家已拍下，待付款',
    '买家已确认收货，交易成功',
    '订单已退款',
    '订单已取消'
  ]
  for (const title of noticeOnly) {
    const c = card({ content: title, action: null })
    assert.equal(cardActionLabel(c), '', `${title} 不应有按钮`)
  }
})

console.log(`\n[orderCard] 通过 ${n} / ${n}`)
