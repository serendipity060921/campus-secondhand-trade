package com.campus.trade.vo;

import lombok.Data;

import java.io.Serializable;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** 支付结果（v0.20） */
@Data
public class PaymentVO implements Serializable {

    private static final long serialVersionUID = 1L;

    private Long orderId;
    private String orderNo;
    private BigDecimal amount;
    private Integer payStatus;
    private LocalDateTime payTime;
    /** 余额是否充足后的余额（方便前端直接刷新显示） */
    private BigDecimal balance;
    /** 模拟支付标记 */
    private Boolean mock;
}
