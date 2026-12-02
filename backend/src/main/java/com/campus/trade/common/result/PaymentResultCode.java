package com.campus.trade.common.result;

import lombok.Getter;

/**
 * 支付业务状态码（v0.20 模拟支付）。
 *
 * <p>6006~6099 为支付环节：支付超时、支付单已处理、退款不合法。</p>
 */
@Getter
public enum PaymentResultCode {

    /** 支付超时（订单已因超时被取消） */
    PAY_TIMEOUT(6006, "支付超时，订单已取消，请重新下单"),

    /** 支付单已处理（重复支付） */
    PAY_ALREADY_DONE(6007, "该订单已完成支付"),

    /** 退款不合法（当前状态不允许退款） */
    REFUND_ILLEGAL(6008, "当前状态不允许退款");

    private final Integer code;
    private final String message;

    PaymentResultCode(Integer code, String message) {
        this.code = code;
        this.message = message;
    }
}
