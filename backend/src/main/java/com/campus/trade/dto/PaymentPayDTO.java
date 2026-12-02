package com.campus.trade.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.Data;

import java.io.Serializable;

/** 支付入参（v0.20） */
@Data
public class PaymentPayDTO implements Serializable {

    private static final long serialVersionUID = 1L;

    @NotNull(message = "orderId 不能为空")
    private Long orderId;

    /** 幂等键：前端生成（UUID），重复提交不会重复扣款 */
    @NotBlank(message = "requestId 不能为空")
    private String requestId;
}
