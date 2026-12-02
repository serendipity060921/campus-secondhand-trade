package com.campus.trade.entity;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.io.Serializable;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/**
 * 钱包流水（只追加，不修改、不删除，v0.20）。
 *
 * <p>每笔入账/出账都写一条，<b>幂等键唯一</b>：
 * 重复请求会被数据库唯一索引挡住，从根上防止重复扣款。</p>
 */
@Data
@TableName("wallet_flow")
public class WalletFlow implements Serializable {

    private static final long serialVersionUID = 1L;

    /** 流水类型：充值 */
    public static final int TYPE_RECHARGE = 1;
    /** 流水类型：支付 */
    public static final int TYPE_PAY = 2;
    /** 流水类型：退款 */
    public static final int TYPE_REFUND = 3;

    /** 4 = 成交结算（货款打给卖家）—— v0.21 补：此前只有"买家扣款/退款回买家"，卖家从未入账 */
    public static final int TYPE_SETTLE = 4;

    @TableId(type = IdType.AUTO)
    private Long id;
    private Long userId;
    private Integer bizType;
    private String bizNo;
    private BigDecimal amount;
    private BigDecimal balanceAfter;
    private String idempotentKey;
    private LocalDateTime createTime;
}
