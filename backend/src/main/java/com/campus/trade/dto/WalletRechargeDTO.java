package com.campus.trade.dto;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.Data;

import java.io.Serializable;
import java.math.BigDecimal;

/** 模拟充值入参（v0.20） */
@Data
public class WalletRechargeDTO implements Serializable {

    private static final long serialVersionUID = 1L;

    @NotNull(message = "充值金额不能为空")
    @DecimalMin(value = "0.01", message = "充值金额必须大于 0")
    @DecimalMax(value = "1000.00", message = "单次充值不能超过 1000 元")
    private BigDecimal amount;

    /** 幂等键：前端生成（如 UUID），重复提交只入账一次 */
    @NotBlank(message = "requestId 不能为空")
    private String requestId;
}
