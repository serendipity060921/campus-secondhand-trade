package com.campus.trade.common.exception;

import com.campus.trade.common.result.WalletResultCode;

/** 钱包模块业务异常（v0.20） */
public class WalletException extends BusinessException {

    private static final long serialVersionUID = 1L;

    public WalletException(WalletResultCode code) {
        super(code.getCode(), code.getMessage());
    }

    public WalletException(Integer code, String message) {
        super(code, message);
    }

    public static WalletException insufficientBalance() {
        return new WalletException(WalletResultCode.INSUFFICIENT_BALANCE);
    }

    public static WalletException amountIllegal(String detail) {
        return new WalletException(WalletResultCode.AMOUNT_ILLEGAL.getCode(),
                WalletResultCode.AMOUNT_ILLEGAL.getMessage() + "：" + detail);
    }

    public static WalletException notFound() {
        return new WalletException(WalletResultCode.WALLET_NOT_FOUND);
    }
}
