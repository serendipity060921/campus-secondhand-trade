/**
 * 订单动作规则单测（v0.20：加入模拟支付）
 *
 * 纯 node 运行，不需要浏览器 —— 这是"规则级"测试：
 * 支付环节最容易错的是"谁能点、点了调哪个接口"，这里全部覆盖。
 *
 * 运行：node tests/unit/order-actions.test.mjs
 */
import assert from 'node:assert/strict'
import { actionsFor, statusHint, ORDER_STATUS } from '../../frontend/src/utils/orderActions.js'

let n = 0
function t(name, fn) {
  fn()
  n += 1
  console.log('  ✓ ' + name)
}

const kinds = (acts) => acts.map((a) => a.kind + ':' + a.label)
const find = (acts, label) => acts.find((a) => a.label === label)

console.log('[orderActions] 订单动作规则（v0.20）')

t('待付款·买家：去支付(kind=pay) + 取消', () => {
  const acts = actionsFor({ status: ORDER_STATUS.PENDING, isSeller: false })
  assert.deepEqual(kinds(acts), ['pay:去支付', 'status:取消订单'])
  assert.equal(find(acts, '去支付').to, 1)
})

t('待付款·卖家：只有取消（不能替买家付款）', () => {
  const acts = actionsFor({ status: ORDER_STATUS.PENDING, isSeller: true })
  assert.deepEqual(kinds(acts), ['status:取消订单'])
  assert.ok(!find(acts, '去支付'), '卖家不应有「去支付」')
})

t('待发货·卖家：确认发货(status) + 申请退款(refund)', () => {
  const acts = actionsFor({ status: ORDER_STATUS.DELIVERING, isSeller: true })
  assert.deepEqual(kinds(acts), ['status:确认发货', 'refund:申请退款'])
  assert.equal(find(acts, '确认发货').to, 2)
})

t('待发货·买家：没有「确认发货」（卖家专属），但可申请退款', () => {
  const acts = actionsFor({ status: ORDER_STATUS.DELIVERING, isSeller: false })
  assert.deepEqual(kinds(acts), ['refund:申请退款'])
})

t('待收货·买家：确认收货(status) + 申请退款(refund)', () => {
  const acts = actionsFor({ status: ORDER_STATUS.RECEIVING, isSeller: false })
  assert.deepEqual(kinds(acts), ['status:确认收货', 'refund:申请退款'])
  assert.equal(find(acts, '确认收货').to, 3)
})

t('待收货·卖家：不能替买家确认收货', () => {
  const acts = actionsFor({ status: ORDER_STATUS.RECEIVING, isSeller: true })
  assert.ok(!find(acts, '确认收货'), '卖家不应有「确认收货」')
  assert.ok(find(acts, '申请退款'), '双方都可申请退款（方案 A）')
})

t('终态（已完成/已取消/已退款）：没有任何动作', () => {
  for (const s of [ORDER_STATUS.FINISHED, ORDER_STATUS.CANCELLED, ORDER_STATUS.REFUNDED]) {
    assert.deepEqual(actionsFor({ status: s, isSeller: true }), [])
    assert.deepEqual(actionsFor({ status: s, isSeller: false }), [])
  }
})

t('每个动作都带 kind（页面据此决定调哪个接口）', () => {
  for (const s of [0, 1, 2]) {
    for (const seller of [true, false]) {
      for (const a of actionsFor({ status: s, isSeller: seller })) {
        assert.ok(['pay', 'refund', 'status'].includes(a.kind), `status=${s} 动作 ${a.label} 缺少合法 kind`)
        assert.ok(a.confirmTitle && a.confirmText, `status=${s} 动作 ${a.label} 缺确认文案`)
      }
    }
  }
})

t('状态提示文案：6 个状态都有话说（待付款提示含"模拟支付"）', () => {
  for (const s of [0, 1, 2, 3, 4, 5]) {
    assert.ok(statusHint(s).length > 4, `status=${s} 提示过短`)
  }
  assert.ok(statusHint(0).includes('模拟支付'), '待付款提示应说明是模拟支付')
})

console.log(`\n[orderActions] 通过 ${n} / ${n}`)
