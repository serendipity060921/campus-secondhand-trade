/**
 * 订单动作的唯一来源（v0.20：加入模拟支付）
 *
 * 规则变化：
 *   · 0 待付款：买家「去支付」（调支付接口）、双方「取消订单」
 *   · 1 待发货：卖家「确认发货」、双方「申请退款」
 *   · 2 待收货：买家「确认收货」、双方「申请退款」
 *   · 3/4/5 终态：无动作
 *
 * 每个动作都带 kind，页面据此决定调哪个接口：
 *   · 'pay'    → POST /api/payment/pay
 *   · 'refund' → POST /api/payment/refund
 *   · 'status' → PUT  /api/order/status
 */
export const ORDER_STATUS = {
  PENDING: 0, // 待付款
  DELIVERING: 1, // 待发货
  RECEIVING: 2, // 待收货
  FINISHED: 3, // 已完成
  CANCELLED: 4, // 已取消
  REFUNDED: 5 // 已退款
}

export function actionsFor({ status, isSeller }) {
  const acts = []
  const push = (kind, to, label, type, desc, confirmTitle, confirmText) =>
    acts.push({
      kind,
      to,
      label,
      type,
      desc,
      confirmTitle: confirmTitle || label,
      confirmText: confirmText || desc
    })

  if (status === ORDER_STATUS.PENDING) {
    if (!isSeller) {
      push('pay', 1, '去支付', 'primary', '使用模拟余额支付，支付后卖家开始发货',
        '确认支付', '将从余额扣除本单金额（模拟支付，非真实资金）。')
    }
    push('status', 4, '取消订单', 'warning', '取消后商品会重新上架',
      '取消订单', '取消后商品会重新上架，确定吗？')
  } else if (status === ORDER_STATUS.DELIVERING) {
    if (isSeller) {
      push('status', 2, '确认发货', 'primary', '确认后订单进入待收货，由买家确认收货',
        '确认发货', '确认已当面交付或已发出？买家随后可确认收货。')
    }
    push('refund', 5, '申请退款', 'danger', '退款金额退回买家余额，商品回到在售',
      '申请退款', '退款为全额退回买家余额，确定吗？')
  } else if (status === ORDER_STATUS.RECEIVING) {
    if (!isSeller) {
      push('status', 3, '确认收货', 'success', '确认后商品标记为已售出，双方信用分 +1',
        '确认收货', '确认已收到商品？确认后商品标记为已售出、双方信用分 +1。')
    }
    push('refund', 5, '申请退款', 'danger', '退款金额退回买家余额，商品回到在售',
      '申请退款', '退款为全额退回买家余额，确定吗？')
  }
  return acts
}

export function statusHint(status) {
  if (status === ORDER_STATUS.PENDING) return '等待买家支付（模拟支付，30 分钟未支付将自动取消）'
  if (status === ORDER_STATUS.DELIVERING) return '买家已支付，等待卖家发货 / 当面交付'
  if (status === ORDER_STATUS.RECEIVING) return '卖家已发货，等待买家确认收货'
  if (status === ORDER_STATUS.FINISHED) return '该订单已完成，商品已标记为已售出，双方信用分 +1'
  if (status === ORDER_STATUS.CANCELLED) return '该订单已取消，商品已重新上架'
  if (status === ORDER_STATUS.REFUNDED) return '该订单已退款，金额已退回买家余额，商品已重新上架'
  return '该订单当前没有可执行的操作'
}
