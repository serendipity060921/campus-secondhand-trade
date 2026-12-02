package com.campus.trade.service;

import com.campus.trade.vo.WalletVO;

import java.math.BigDecimal;

/**
 * 钱包服务（v0.20 模拟支付）。
 *
 * <p>约定：<b>所有写操作都必须带幂等键</b>（充值用 requestId，支付/退款用业务单号），
 * 重复调用返回同一结果，不会重复记账。</p>
 */
public interface WalletService {

    /** 查余额（钱包不存在则自动创建，余额 0） */
    WalletVO getWallet(Long userId);

    /** 模拟充值（幂等：同一 requestId 只入账一次） */
    WalletVO recharge(Long userId, BigDecimal amount, String requestId);

    /** 出账：支付（幂等：同一 bizNo 只扣一次；余额不足抛 7001） */
    WalletVO pay(Long userId, BigDecimal amount, String bizNo);

    /** 入账：退款（幂等：同一 bizNo 只退一次） */
    WalletVO refund(Long userId, BigDecimal amount, String bizNo);

    /**
     * 成交结算：把订单金额加到**卖家**钱包（幂等键 settle:订单号）。
     *
     * <p>补的是 BUG-31：此前支付只从买家扣款、退款只退回买家，
     * 一旦订单完成，这笔钱就没有任何一方收到 —— 对账时表现为"平台凭空多出一笔账"。</p>
     */
    WalletVO settle(Long sellerId, BigDecimal amount, String bizNo);
}
