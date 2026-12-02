package com.campus.trade.service;

/**
 * 订单系统卡片消息（v0.21）
 *
 * <p>把"订单状态变化"以**系统卡片**的形式发到买卖双方的会话里，
 * 让卖家像闲鱼一样在聊天窗口就能看到"我已拍下，待付款 / 我已付款，等待你发货"，
 * 并能直接点按钮去处理 —— 而不是只能自己去订单列表里翻。</p>
 *
 * <p>设计要点：消息复用 `message` 表，用 `type=3` 区分系统卡片，
 * 并额外记录 `order_id`（点卡片可跳订单详情）与 `action`（按钮动作）。
 * 不新建表的好处是：未读数、会话列表、WebSocket 推送等既有能力全部直接复用。</p>
 */
public interface OrderCardService {

    /** 卡片阶段 */
    enum Stage {
        /** 买家已下单，等待付款 → 发给卖家 */
        CREATED,
        /** 买家已付款，等待发货 → 发给卖家（按钮：去发货） */
        PAID,
        /** 卖家已发货，等待收货 → 发给买家（按钮：去收货） */
        DELIVERED,
        /** 交易完成 → 发给双方 */
        FINISHED,
        /** 已退款 → 发给双方 */
        REFUNDED,
        /** 已取消 → 发给双方 */
        CANCELLED
    }

    /**
     * 发送某一阶段的订单卡片。
     *
     * @param order   订单（需要 id / orderNo / buyerId / sellerId / productId）
     * @param stage   阶段
     * @param actorId 触发这次变化的用户（用于"谁发的"以及判断发给谁）
     */
    void notify(com.campus.trade.entity.Order order, Stage stage, Long actorId);
}
