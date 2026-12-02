package com.campus.trade.vo;

import lombok.Data;

import java.io.Serializable;
import java.math.BigDecimal;

/** 钱包信息（v0.20） */
@Data
public class WalletVO implements Serializable {

    private static final long serialVersionUID = 1L;

    private Long userId;
    private BigDecimal balance;
    /** 是否为模拟支付（前端用于显示"模拟支付 · 非真实资金"提示） */
    private Boolean mock;
}
