package com.campus.trade.common.exception;

import com.campus.trade.common.result.PaymentResultCode;

/** 支付环节业务异常（v0.20） */
public class PaymentException extends BusinessException {

    private static final long serialVersionUID = 1L;

    public PaymentException(PaymentResultCode code) {
        super(code.getCode(), code.getMessage());
    }

    public PaymentException(Integer code, String message) {
        super(code, message);
    }

    public static PaymentException timeout() {
        return new PaymentException(PaymentResultCode.PAY_TIMEOUT);
    }

    public static PaymentException alreadyDone() {
        return new PaymentException(PaymentResultCode.PAY_ALREADY_DONE);
    }

    public static PaymentException refundIllegal() {
        return new PaymentException(PaymentResultCode.REFUND_ILLEGAL);
    }
}
