package com.campus.trade.dto;

import jakarta.validation.constraints.NotNull;
import lombok.Data;

import java.io.Serializable;

/** 退款入参（v0.20） */
@Data
public class PaymentRefundDTO implements Serializable {

    private static final long serialVersionUID = 1L;

    @NotNull(message = "orderId 不能为空")
    private Long orderId;

    private String reason;
}
