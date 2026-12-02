package com.campus.trade.common.result;

import lombok.Getter;

/**
 * 钱包 / 模拟支付业务状态码（v0.20）。
 *
 * <p>7001~7099 为钱包模块：余额不足、金额非法、钱包不存在。</p>
 */
@Getter
public enum WalletResultCode {

    /** 余额不足 */
    INSUFFICIENT_BALANCE(7001, "余额不足"),

    /** 金额非法（<=0 或超过单次上限） */
    AMOUNT_ILLEGAL(7002, "金额不合法"),

    /** 钱包不存在（正常会自动创建，属异常兜底） */
    WALLET_NOT_FOUND(7003, "钱包不存在");

    private final Integer code;
    private final String message;

    WalletResultCode(Integer code, String message) {
        this.code = code;
        this.message = message;
    }
}
