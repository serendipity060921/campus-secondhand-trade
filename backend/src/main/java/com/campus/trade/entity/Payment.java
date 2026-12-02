package com.campus.trade.entity;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.io.Serializable;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/**
 * 支付单（模拟支付，v0.20）。
 *
 * <p>一个订单最多一张支付单（<code>uk_pay_order</code> 唯一），
 * 这是"同一订单不会重复扣款"的第一道防线；第二道是钱包流水的幂等键。</p>
 */
@Data
@TableName("payment")
public class Payment implements Serializable {

    private static final long serialVersionUID = 1L;

    /** 待支付 */
    public static final int STATUS_PENDING = 0;
    /** 已支付 */
    public static final int STATUS_PAID = 1;
    /** 已退款 */
    public static final int STATUS_REFUNDED = 2;
    /** 已关闭（超时） */
    public static final int STATUS_CLOSED = 3;

    /** 模拟支付 */
    public static final int PAY_TYPE_MOCK = 1;

    @TableId(type = IdType.AUTO)
    private Long id;
    private String payNo;
    private Long orderId;
    private String orderNo;
    private Long userId;
    private BigDecimal amount;
    private Integer status;
    private String idempotentKey;
    private LocalDateTime expireAt;
    private LocalDateTime payTime;
    private LocalDateTime refundTime;
    private LocalDateTime createTime;
}
