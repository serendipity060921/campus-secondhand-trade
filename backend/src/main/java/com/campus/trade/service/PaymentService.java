package com.campus.trade.service;

import com.campus.trade.vo.PaymentVO;

/**
 * 支付服务（v0.20 模拟支付）。
 *
 * <p>状态机约定：支付成功把订单从 <b>0 待付款</b> 推到 <b>1 待发货</b>；
 * 支付超时或退款把订单推向 <b>4 已取消 / 5 已退款</b>，商品回到在售。</p>
 */
public interface PaymentService {

    /**
     * 支付订单。
     *
     * @param orderId   订单ID
     * @param userId    当前用户（必须是买家）
     * @param requestId 客户端幂等键
     */
    PaymentVO pay(Long orderId, Long userId, String requestId);

    /**
     * 退款（全额，方案 A：买卖双方都可发起）。
     *
     * @param orderId 订单ID
     * @param userId  当前用户（买家或卖家）
     * @param reason  退款原因
     */
    PaymentVO refund(Long orderId, Long userId, String reason);

    /**
     * 关闭超时未支付订单（供定时任务调用）。
     *
     * @return 本次关闭的订单数
     */
    int closeExpired();
}
