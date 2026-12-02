import request from './request'

/**
 * 模拟支付相关接口（v0.20）
 *
 * 说明：**模拟支付，非真实资金流转**。
 * 后端只做余额增减与订单状态流转，用于验证「支付 → 发货 → 收货 → 退款」闭环。
 */

/** 查询我的余额 GET /api/wallet */
export function getWallet() {
  return request({ url: '/wallet', method: 'get' })
}

/** 模拟充值 POST /api/wallet/recharge（幂等：同一 requestId 只入账一次） */
export function rechargeWallet(data) {
  return request({ url: '/wallet/recharge', method: 'post', data })
}

/** 支付订单 POST /api/payment/pay（幂等：同一 requestId 只扣一次） */
export function payOrder(data) {
  return request({ url: '/payment/pay', method: 'post', data })
}

/** 申请退款 POST /api/payment/refund（方案 A：买卖双方都可发起，全额回余额） */
export function refundOrder(data) {
  return request({ url: '/payment/refund', method: 'post', data })
}

/** 生成幂等键（前端每次点击生成一次，重试时复用同一个） */
export function newRequestId() {
  if (window.crypto && window.crypto.randomUUID) {
    return window.crypto.randomUUID()
  }
  return 'req-' + Date.now() + '-' + Math.random().toString(16).slice(2, 10)
}
