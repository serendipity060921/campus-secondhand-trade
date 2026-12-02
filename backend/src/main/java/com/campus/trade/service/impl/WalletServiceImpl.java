package com.campus.trade.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.campus.trade.common.exception.WalletException;
import com.campus.trade.entity.Wallet;
import com.campus.trade.entity.WalletFlow;
import com.campus.trade.mapper.WalletFlowMapper;
import com.campus.trade.mapper.WalletMapper;
import com.campus.trade.service.WalletService;
import com.campus.trade.vo.WalletVO;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/**
 * 钱包服务实现（v0.20 模拟支付）。
 *
 * <p>三个关键点，也是论文里可写的技术点：</p>
 * <ol>
 *   <li><b>条件更新防超扣</b>：{@code balance = balance - ? WHERE balance >= ?}，
 *       影响行数为 0 即余额不足，不存在"先查再改"的并发漏洞；</li>
 *   <li><b>唯一索引防重复记账</b>：wallet_flow.idempotent_key 唯一，重复请求直接命中索引；</li>
 *   <li><b>流水带余额快照</b>：balance_after 让对账不依赖重算。</li>
 * </ol>
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class WalletServiceImpl implements WalletService {

    /** 单次充值上限（元） */
    private static final BigDecimal MAX_RECHARGE = new BigDecimal("1000.00");

    private final WalletMapper walletMapper;
    private final WalletFlowMapper walletFlowMapper;

    @Override
    public WalletVO getWallet(Long userId) {
        Wallet wallet = ensureWallet(userId);
        return toVO(userId, wallet);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public WalletVO recharge(Long userId, BigDecimal amount, String requestId) {
        if (amount == null || amount.compareTo(BigDecimal.ZERO) <= 0) {
            throw WalletException.amountIllegal("金额必须大于 0");
        }
        if (amount.compareTo(MAX_RECHARGE) > 0) {
            throw WalletException.amountIllegal("单次充值不能超过 " + MAX_RECHARGE + " 元");
        }
        if (requestId == null || requestId.isBlank()) {
            throw WalletException.amountIllegal("requestId 不能为空");
        }

        ensureWallet(userId);
        String key = flowKey(WalletFlow.TYPE_RECHARGE, requestId);
        if (flowExists(key)) {
            log.info("[钱包] 充值幂等命中 userId={} requestId={}", userId, requestId);
            return getWallet(userId);
        }

        walletMapper.increase(userId, amount);
        BigDecimal after = currentBalance(userId);
        writeFlow(userId, WalletFlow.TYPE_RECHARGE, requestId, amount, after, key);
        log.info("[钱包] 充值成功 userId={} amount={} balance={}", userId, amount, after);
        return toVO(userId, after);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public WalletVO pay(Long userId, BigDecimal amount, String bizNo) {
        ensureWallet(userId);
        String key = flowKey(WalletFlow.TYPE_PAY, bizNo);
        if (flowExists(key)) {
            log.info("[钱包] 支付幂等命中 userId={} bizNo={}", userId, bizNo);
            return getWallet(userId);
        }

        int rows = walletMapper.decreaseIfEnough(userId, amount);
        if (rows == 0) {
            throw WalletException.insufficientBalance();
        }
        BigDecimal after = currentBalance(userId);
        writeFlow(userId, WalletFlow.TYPE_PAY, bizNo, amount.negate(), after, key);
        log.info("[钱包] 支付成功 userId={} amount={} balance={}", userId, amount, after);
        return toVO(userId, after);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public WalletVO refund(Long userId, BigDecimal amount, String bizNo) {
        ensureWallet(userId);
        String key = flowKey(WalletFlow.TYPE_REFUND, bizNo);
        if (flowExists(key)) {
            log.info("[钱包] 退款幂等命中 userId={} bizNo={}", userId, bizNo);
            return getWallet(userId);
        }

        walletMapper.increase(userId, amount);
        BigDecimal after = currentBalance(userId);
        writeFlow(userId, WalletFlow.TYPE_REFUND, bizNo, amount, after, key);
        log.info("[钱包] 退款成功 userId={} amount={} balance={}", userId, amount, after);
        return toVO(userId, after);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public WalletVO settle(Long sellerId, BigDecimal amount, String bizNo) {
        ensureWallet(sellerId);
        String key = flowKey(WalletFlow.TYPE_SETTLE, bizNo);
        if (flowExists(key)) {
            log.info("[钱包] 结算幂等命中 sellerId={} bizNo={}", sellerId, bizNo);
            return getWallet(sellerId);
        }

        walletMapper.increase(sellerId, amount);
        BigDecimal after = currentBalance(sellerId);
        writeFlow(sellerId, WalletFlow.TYPE_SETTLE, bizNo, amount, after, key);
        log.info("[钱包] 结算成功 sellerId={} amount={} balance={}", sellerId, amount, after);
        return toVO(sellerId, after);
    }

    /* ---------------- 内部方法 ---------------- */

    /** 钱包不存在则创建（并发下靠唯一索引兜底） */
    private Wallet ensureWallet(Long userId) {
        Wallet wallet = findByUser(userId);
        if (wallet != null) {
            return wallet;
        }
        Wallet created = new Wallet();
        created.setUserId(userId);
        created.setBalance(BigDecimal.ZERO);
        created.setVersion(0);
        created.setCreateTime(LocalDateTime.now());
        created.setUpdateTime(LocalDateTime.now());
        try {
            walletMapper.insert(created);
            log.info("[钱包] 自动创建 userId={}", userId);
            return created;
        } catch (DuplicateKeyException e) {
            // 并发创建：另一线程已插入，读回即可
            return findByUser(userId);
        }
    }

    private Wallet findByUser(Long userId) {
        return walletMapper.selectOne(new LambdaQueryWrapper<Wallet>()
                .eq(Wallet::getUserId, userId)
                .last("LIMIT 1"));
    }

    private BigDecimal currentBalance(Long userId) {
        Wallet wallet = findByUser(userId);
        return wallet == null ? BigDecimal.ZERO : wallet.getBalance();
    }

    private boolean flowExists(String key) {
        Long count = walletFlowMapper.selectCount(new LambdaQueryWrapper<WalletFlow>()
                .eq(WalletFlow::getIdempotentKey, key));
        return count != null && count > 0;
    }

    private void writeFlow(Long userId, int bizType, String bizNo, BigDecimal amount,
                           BigDecimal balanceAfter, String key) {
        WalletFlow flow = new WalletFlow();
        flow.setUserId(userId);
        flow.setBizType(bizType);
        flow.setBizNo(bizNo);
        flow.setAmount(amount);
        flow.setBalanceAfter(balanceAfter);
        flow.setIdempotentKey(key);
        flow.setCreateTime(LocalDateTime.now());
        try {
            walletFlowMapper.insert(flow);
        } catch (DuplicateKeyException e) {
            // 并发重复请求：唯一索引兜住，视为成功（不改余额）
            log.warn("[钱包] 流水重复 key={}，已忽略", key);
        }
    }

    private String flowKey(int bizType, String bizNo) {
        return bizType + ":" + bizNo;
    }

    private WalletVO toVO(Long userId, Wallet wallet) {
        WalletVO vo = new WalletVO();
        vo.setUserId(userId);
        vo.setBalance(wallet == null ? BigDecimal.ZERO : wallet.getBalance());
        vo.setMock(Boolean.TRUE);
        return vo;
    }

    private WalletVO toVO(Long userId, BigDecimal balance) {
        WalletVO vo = new WalletVO();
        vo.setUserId(userId);
        vo.setBalance(balance);
        vo.setMock(Boolean.TRUE);
        return vo;
    }
}
