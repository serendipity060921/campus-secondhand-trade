package com.campus.trade.common.constant;

import lombok.Getter;

/**
 * 订单状态（v0.08）。
 *
 * <p>本模块实现需求约定的三态流转：</p>
 * <pre>
 *   待交易(0) ──买家/卖家确认完成──▶ 已完成(3)   商品 → 已售出
 *        └────买家/卖家取消───────▶ 已取消(4)   商品 → 回到在售
 * </pre>
 *
 * <p>说明：db_schema.sql 中 orders.status 注释描述的是完整状态机
 * （0待付款 1待交付 2待收货 3已完成 4已取消 5已退款）。
 * 本里程碑把「支付 + 交付」简化为一次线下见面交易，因此 0 在本模块表示"待交易"；
 * v0.20 起：0 待付款 →（支付）1 待发货 →（卖家确认发货）2 待收货 →（买家确认收货）3 已完成。</p>
 */
@Getter
public enum OrderStatus {

    /** 待付款（下单后的初始状态，v0.20 起语义为待付款） */
    PENDING(0, "待付款"),

    /** 已完成 */
    FINISHED(3, "已完成"),

    /** 已取消 */
    CANCELLED(4, "已取消"),

    /* ---------- 以下为预留状态（本模块不会产生） ---------- */
    /** 待发货（买家已支付，等卖家发货/交付） */
    DELIVERING(1, "待发货"),
    /** 待收货（卖家已交付，等买家确认收货） */
    RECEIVING(2, "待收货"),
    /** 已退款（交付/收货阶段协商退款） */
    REFUNDED(5, "已退款");

    private final Integer code;
    private final String label;

    OrderStatus(Integer code, String label) {
        this.code = code;
        this.label = label;
    }

    /** 根据状态码取中文名，未知返回"未知状态" */
    public static String labelOf(Integer code) {
        if (code == null) {
            return "未知状态";
        }
        for (OrderStatus status : values()) {
            if (status.code.equals(code)) {
                return status.label;
            }
        }
        return "未知状态(" + code + ")";
    }

    /** 是否属于本模块可流转的状态 */
    public static boolean isActive(Integer code) {
        // v0.18：1 待交付 / 2 待收货 / 5 已退款 已接入状态机（见 OrderStatusFlow），不再算"预留"
        return code != null && code >= 0 && code <= 5;
    }
}
