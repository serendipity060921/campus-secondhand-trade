package com.campus.trade.service.impl;

import com.campus.trade.common.exception.WalletException;
import com.campus.trade.entity.Wallet;
import com.campus.trade.entity.WalletFlow;
import com.campus.trade.mapper.WalletFlowMapper;
import com.campus.trade.mapper.WalletMapper;
import com.campus.trade.vo.WalletVO;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;

import java.math.BigDecimal;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/**
 * 钱包服务单测（v0.20 模拟支付）。
 *
 * <p>覆盖四类风险，都是"钱"最容易出事的地方：</p>
 * <ol>
 *   <li>充值金额校验（0 / 负数 / 超上限）</li>
 *   <li><b>幂等</b>：同一 requestId / bizNo 重复提交，只入账一次</li>
 *   <li><b>余额不足</b>：条件更新影响 0 行必须抛 7001，不能扣成负数</li>
 *   <li>流水方向：支付为负、退款/充值为正，且带余额快照</li>
 * </ol>
 */
class WalletServiceImplTest {

    private static final Long SELLER_ID = 1L;

    private static final Long USER = 7L;

    private WalletMapper walletMapper;
    private WalletFlowMapper walletFlowMapper;
    private WalletServiceImpl service;

    @BeforeEach
    void setUp() {
        walletMapper = mock(WalletMapper.class);
        walletFlowMapper = mock(WalletFlowMapper.class);
        service = new WalletServiceImpl(walletMapper, walletFlowMapper);
    }

    private Wallet wallet(String balance) {
        Wallet w = new Wallet();
        w.setId(1L);
        w.setUserId(USER);
        w.setBalance(new BigDecimal(balance));
        w.setVersion(0);
        return w;
    }

    @Nested
    @DisplayName("一、充值")
    class Recharge {

        @Test
        @DisplayName("充值 100 → 余额 100，写一条正向流水")
        void success() {
            when(walletMapper.selectOne(any())).thenReturn(wallet("0"), wallet("100"));
            when(walletFlowMapper.selectCount(any())).thenReturn(0L);
            when(walletMapper.increase(eq(USER), any())).thenReturn(1);

            WalletVO vo = service.recharge(USER, new BigDecimal("100.00"), "req-1");

            assertEquals(new BigDecimal("100"), vo.getBalance());
            verify(walletMapper).increase(USER, new BigDecimal("100.00"));

            ArgumentCaptor<WalletFlow> captor = ArgumentCaptor.forClass(WalletFlow.class);
            verify(walletFlowMapper).insert(captor.capture());
            WalletFlow flow = captor.getValue();
            assertEquals(WalletFlow.TYPE_RECHARGE, flow.getBizType());
            assertEquals(new BigDecimal("100.00"), flow.getAmount(), "充值流水应为正数");
            assertEquals(new BigDecimal("100"), flow.getBalanceAfter(), "必须记余额快照");
            assertNotNull(flow.getIdempotentKey());
            assertTrue(flow.getIdempotentKey().startsWith("1:"), "幂等键应带流水类型");
        }

        @Test
        @DisplayName("★ 金额 0 → 7002，不写流水")
        void zeroAmount() {
            assertThrows(WalletException.class,
                    () -> service.recharge(USER, BigDecimal.ZERO, "req-2"));
            verify(walletMapper, never()).increase(anyLong(), any());
        }

        @Test
        @DisplayName("★ 超过 1000 元上限 → 7002")
        void tooLarge() {
            WalletException ex = assertThrows(WalletException.class,
                    () -> service.recharge(USER, new BigDecimal("1001.00"), "req-3"));
            assertEquals(7002, ex.getCode());
        }

        @Test
        @DisplayName("★ 同一 requestId 重复充值 → 幂等，不重复入账")
        void idempotent() {
            when(walletMapper.selectOne(any())).thenReturn(wallet("100"));
            when(walletFlowMapper.selectCount(any())).thenReturn(1L);

            WalletVO vo = service.recharge(USER, new BigDecimal("100.00"), "req-1");

            assertEquals(new BigDecimal("100"), vo.getBalance());
            verify(walletMapper, never()).increase(anyLong(), any());
            verify(walletFlowMapper, never()).insert(any(WalletFlow.class));
        }
    }

    @Nested
    @DisplayName("二、支付（出账）")
    class Pay {

        @Test
        @DisplayName("★ 余额不足（条件更新影响 0 行）→ 7001，不写流水")
        void insufficient() {
            when(walletMapper.selectOne(any())).thenReturn(wallet("50"));
            when(walletFlowMapper.selectCount(any())).thenReturn(0L);
            when(walletMapper.decreaseIfEnough(eq(USER), any())).thenReturn(0);

            WalletException ex = assertThrows(WalletException.class,
                    () -> service.pay(USER, new BigDecimal("60.00"), "ORD-1"));
            assertEquals(7001, ex.getCode());
            verify(walletFlowMapper, never()).insert(any(WalletFlow.class));
        }

        @Test
        @DisplayName("支付 60 → 余额 40，流水为负数")
        void success() {
            when(walletMapper.selectOne(any())).thenReturn(wallet("100"), wallet("40"));
            when(walletFlowMapper.selectCount(any())).thenReturn(0L);
            when(walletMapper.decreaseIfEnough(eq(USER), any())).thenReturn(1);

            WalletVO vo = service.pay(USER, new BigDecimal("60.00"), "ORD-1");

            assertEquals(new BigDecimal("40"), vo.getBalance());
            ArgumentCaptor<WalletFlow> captor = ArgumentCaptor.forClass(WalletFlow.class);
            verify(walletFlowMapper).insert(captor.capture());
            assertEquals(new BigDecimal("-60.00"), captor.getValue().getAmount(), "支付流水应为负数");
            assertEquals(WalletFlow.TYPE_PAY, captor.getValue().getBizType());
        }

        @Test
        @DisplayName("★ 同一订单重复支付 → 幂等，不再扣款")
        void idempotent() {
            when(walletMapper.selectOne(any())).thenReturn(wallet("40"));
            when(walletFlowMapper.selectCount(any())).thenReturn(1L);

            service.pay(USER, new BigDecimal("60.00"), "ORD-1");

            verify(walletMapper, never()).decreaseIfEnough(anyLong(), any());
        }
    }

    @Nested
    @DisplayName("三、退款（入账）")
    class Refund {

        @Test
        @DisplayName("退款 60 → 余额增加，流水为正数")
        void success() {
            when(walletMapper.selectOne(any())).thenReturn(wallet("40"), wallet("100"));
            when(walletFlowMapper.selectCount(any())).thenReturn(0L);
            when(walletMapper.increase(eq(USER), any())).thenReturn(1);

            WalletVO vo = service.refund(USER, new BigDecimal("60.00"), "ORD-1");

            assertEquals(new BigDecimal("100"), vo.getBalance());
            ArgumentCaptor<WalletFlow> captor = ArgumentCaptor.forClass(WalletFlow.class);
            verify(walletFlowMapper, times(1)).insert(captor.capture());
            assertEquals(WalletFlow.TYPE_REFUND, captor.getValue().getBizType());
            assertTrue(captor.getValue().getAmount().signum() > 0, "退款流水应为正数");
        }

        @Test
        @DisplayName("★ 同一订单重复退款 → 幂等，不再入账")
        void idempotent() {
            when(walletMapper.selectOne(any())).thenReturn(wallet("100"));
            when(walletFlowMapper.selectCount(any())).thenReturn(1L);

            service.refund(USER, new BigDecimal("60.00"), "ORD-1");

            verify(walletMapper, never()).increase(anyLong(), any());
        }
    }

    @Nested
    @DisplayName("四、查余额")
    class Query {

        @Test
        @DisplayName("钱包不存在时自动创建，余额 0")
        void autoCreate() {
            when(walletMapper.selectOne(any())).thenReturn(null);
            when(walletMapper.insert(any(Wallet.class))).thenReturn(1);

            WalletVO vo = service.getWallet(USER);

            assertEquals(BigDecimal.ZERO, vo.getBalance());
            assertEquals(Boolean.TRUE, vo.getMock(), "应标记为模拟支付");
            verify(walletMapper).insert(any(Wallet.class));
        }
    }

    @Nested
    @DisplayName("五、成交结算（BUG-31 补：货款打给卖家）")
    class Settle {

        @Test
        @DisplayName("★ 结算给卖家：余额增加，记一条 +金额的流水")
        void settleIncreasesSellerBalance() {
            when(walletMapper.increase(anyLong(), any())).thenReturn(1);
            when(walletMapper.selectOne(any())).thenReturn(wallet("500.00"));

            service.settle(SELLER_ID, new BigDecimal("25.50"), "202612020000000088");

            verify(walletMapper).increase(eq(SELLER_ID), eq(new BigDecimal("25.50")));
            ArgumentCaptor<WalletFlow> cap = ArgumentCaptor.forClass(WalletFlow.class);
            verify(walletFlowMapper).insert(cap.capture());
            WalletFlow flow = cap.getValue();
            assertEquals(WalletFlow.TYPE_SETTLE, flow.getBizType());
            assertEquals(0, new BigDecimal("25.50").compareTo(flow.getAmount()));
            assertTrue(flow.getIdempotentKey().contains("202612020000000088"));
        }

        @Test
        @DisplayName("★ 同一订单重复结算只入账一次（幂等）")
        void settleIsIdempotent() {
            when(walletFlowMapper.selectCount(any())).thenReturn(1L);
            when(walletMapper.selectOne(any())).thenReturn(wallet("500.00"));

            service.settle(SELLER_ID, new BigDecimal("25.50"), "202612020000000088");

            verify(walletMapper, never()).increase(anyLong(), any());
            verify(walletFlowMapper, never()).insert(any(WalletFlow.class));
        }
    }
}
