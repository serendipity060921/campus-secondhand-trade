package com.campus.trade.entity;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.io.Serializable;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/**
 * 钱包（模拟支付余额，v0.20）。
 *
 * <p>刻意独立于 user 表：账务数据单独存放，便于对账与审计；
 * user 表不存余额，避免"用户信息"与"资金账务"混在一起。</p>
 */
@Data
@TableName("wallet")
public class Wallet implements Serializable {

    private static final long serialVersionUID = 1L;

    @TableId(type = IdType.AUTO)
    private Long id;
    private Long userId;
    private BigDecimal balance;
    private Integer version;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
