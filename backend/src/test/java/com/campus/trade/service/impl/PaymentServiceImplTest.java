package com.campus.trade.service.impl;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.campus.trade.common.cache.CacheEvictor;
import com.campus.trade.common.exception.OrderException;
import com.campus.trade.common.exception.PaymentException;
import com.campus.trade.entity.Order;
import com.campus.trade.entity.Payment;
import com.campus.trade.entity.Product;
import com.campus.trade.mapper.PaymentMapper;
import com.campus.trade.service.OrderService;
import com.campus.trade.service.ProductService;
import com.campus.trade.service.WalletService;
import com.campus.trade.vo.PaymentVO;
import com.campus.trade.vo.WalletVO;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/**
 * 支付服务单测（v0.20 模拟支付）。
 *
 * <p>覆盖支付环节最容易出事的三个边界：</p>
 * <ol>
 *   <li><b>状态边界</b>：只有「待付款」能支付、只有 1/2 能退款</li>
 *   <li><b>时间边界</b>：超过 30 分钟未支付 → 订单取消 + 拒绝支付（6006）</li>
 *   <li><b>钱货一致</b>：扣款与订单状态在同一事务；幂等命中不重复扣款</li>
 * </ol>
 */
class PaymentServiceImplTest {

    private static final Long BUYER = 7L;
    private static final Long SELLER = 1L;
    private static final Long ORDER_ID = 55L;

    private OrderService orderService;
    private ProductService productService;
    private BaseMapper<Product> productMapper;
    private com.campus.trade.service.OrderCardService orderCardService;
    private WalletService walletService;
    private PaymentMapper paymentMapper;
    private CacheEvictor cacheEvictor;
    private PaymentServiceImpl service;

    @BeforeAll
    static void initTableInfo() {
        // LambdaUpdateWrapper / LambdaQueryWrapper 需要 MyBatis-Plus 的实体元数据缓存，
        // 纯单测环境下不会自动初始化，这里手动注册（与项目其它单测保持一致）
        var configuration = new com.baomidou.mybatisplus.core.MybatisConfiguration();
        var assistant = new org.apache.ibatis.builder.MapperBuilderAssistant(configuration, "");
        com.baomidou.mybatisplus.core.metadata.TableInfoHelper.initTableInfo(assistant, Order.class);
        com.baomidou.mybatisplus.core.metadata.TableInfoHelper.initTableInfo(assistant, Product.class);
        com.baomidou.mybatisplus.core.metadata.TableInfoHelper.initTableInfo(assistant, Payment.class);
    }

    @BeforeEach
    @SuppressWarnings("unchecked")
    void setUp() {
        orderService = mock(OrderService.class);
        productService = mock(ProductService.class);
        productMapper = mock(BaseMapper.class);
        walletService = mock(WalletService.class);
        orderCardService = mock(com.campus.trade.service.OrderCardService.class);
        paymentMapper = mock(PaymentMapper.class);
        cacheEvictor = mock(CacheEvictor.class);
        when(productService.getBaseMapper()).thenReturn(productMapper);
        service = new PaymentServiceImpl(orderService, productService, walletService, orderCardService, paymentMapper, cacheEvictor);
    }

    private Order order(int status, LocalDateTime createTime) {
        Order o = new Order();
        o.setId(ORDER_ID);
        o.setOrderNo("202612020000000001");
        o.setProductId(277L);
        o.setBuyerId(BUYER);
        o.setSellerId(SELLER);
        o.setAmount(new BigDecimal("10.00"));
        o.setStatus(status);
        o.setCreateTime(createTime == null ? LocalDateTime.now() : createTime);
        return o;
    }

    private WalletVO wallet(String balance) {
        WalletVO vo = new WalletVO();
        vo.setUserId(BUYER);
        vo.setBalance(new BigDecimal(balance));
        vo.setMock(true);
        return vo;
    }

    @Nested
    @DisplayName("一、支付成功")
    class PaySuccess {

        @Test
        @DisplayName("待付款 + 买家 + 未超时 → 订单进「待发货」，记录支付时间与模拟支付方式")
        void success() {
            when(orderService.getById(ORDER_ID)).thenReturn(order(0, LocalDateTime.now()));
            when(paymentMapper.selectOne(any())).thenReturn(null);
            when(walletService.pay(eq(BUYER), any(), any())).thenReturn(wallet("490.00"));

            PaymentVO vo = service.pay(ORDER_ID, BUYER, "req-1");

            assertEquals(1, vo.getPayStatus(), "支付单状态应为已支付");
            assertEquals(new BigDecimal("490.00"), vo.getBalance());

            ArgumentCaptor<Order> orderCaptor = ArgumentCaptor.forClass(Order.class);
            verify(orderService).updateById(orderCaptor.capture());
            Order updated = orderCaptor.getValue();
            assertEquals(1, updated.getStatus(), "订单应推进到 1 待发货");
            assertEquals(1, updated.getPayType(), "支付方式应为 1 模拟支付");
            assertNotNull(updated.getPayTime(), "必须记录支付时间");

            ArgumentCaptor<Payment> payCaptor = ArgumentCaptor.forClass(Payment.class);
            verify(paymentMapper).insert(payCaptor.capture());
            assertEquals(Payment.STATUS_PAID, payCaptor.getValue().getStatus());
            verify(cacheEvictor).productChanged(277L);
        }

        @Test
        @DisplayName("★ 非买家不能支付 → 6004")
        void notBuyer() {
            when(orderService.getById(ORDER_ID)).thenReturn(order(0, LocalDateTime.now()));
            assertThrows(OrderException.class, () -> service.pay(ORDER_ID, SELLER, "req-2"));
            verify(walletService, never()).pay(anyLong(), any(), any());
        }

        @Test
        @DisplayName("★ 订单已不是「待付款」→ 6005，不扣款")
        void statusIllegal() {
            when(orderService.getById(ORDER_ID)).thenReturn(order(1, LocalDateTime.now()));
            assertThrows(OrderException.class, () -> service.pay(ORDER_ID, BUYER, "req-3"));
            verify(walletService, never()).pay(anyLong(), any(), any());
        }

        @Test
        @DisplayName("★ 幂等：已支付过的订单再付 → 不重复扣款")
        void idempotent() {
            when(orderService.getById(ORDER_ID)).thenReturn(order(0, LocalDateTime.now()));
            Payment paid = new Payment();
            paid.setOrderId(ORDER_ID);
            paid.setStatus(Payment.STATUS_PAID);
            paid.setPayTime(LocalDateTime.now());
            when(paymentMapper.selectOne(any())).thenReturn(paid);

            PaymentVO vo = service.pay(ORDER_ID, BUYER, "req-1");

            assertEquals(Payment.STATUS_PAID, vo.getPayStatus());
            verify(walletService, never()).pay(anyLong(), any(), any());
            verify(orderService, never()).updateById(any(Order.class));
        }
    }

    @Nested
    @DisplayName("二、支付超时（时间边界）")
    class Timeout {

        @Test
        @DisplayName("★ 下单超过 30 分钟再支付 → 订单取消 + 6006，且不扣款")
        void expired() {
            when(orderService.getById(ORDER_ID))
                    .thenReturn(order(0, LocalDateTime.now().minusMinutes(31)));

            assertThrows(PaymentException.class, () -> service.pay(ORDER_ID, BUYER, "req-4"));

            ArgumentCaptor<Order> captor = ArgumentCaptor.forClass(Order.class);
            verify(orderService).updateById(captor.capture());
            assertEquals(4, captor.getValue().getStatus(), "超时订单应被置为已取消");
            assertTrue(captor.getValue().getCancelReason().contains("超时"));
            verify(walletService, never()).pay(anyLong(), any(), any());
        }

        @Test
        @DisplayName("定时任务：关闭所有超时的待付款订单，并返回关闭数量")
        void closeExpired() {
            when(orderService.list(
                    org.mockito.ArgumentMatchers.<com.baomidou.mybatisplus.core.conditions.Wrapper<Order>>any()))
                    .thenReturn(java.util.List.of(
                            order(0, LocalDateTime.now().minusHours(2)),
                            order(0, LocalDateTime.now().minusHours(1))));
            when(paymentMapper.selectOne(any())).thenReturn(null);

            int closed = service.closeExpired();

            assertEquals(2, closed);
            verify(orderService, times(2)).updateById(any(Order.class));
        }
    }

    @Nested
    @DisplayName("三、退款（方案 A：双方都可发起，全额回余额）")
    class Refund {

        @Test
        @DisplayName("待收货阶段卖家发起退款 → 订单已退款，商品回在售，钱回买家余额")
        void success() {
            when(orderService.getById(ORDER_ID)).thenReturn(order(2, LocalDateTime.now()));
            when(paymentMapper.selectOne(any())).thenReturn(null);
            when(walletService.refund(eq(BUYER), any(), any())).thenReturn(wallet("500.00"));

            PaymentVO vo = service.refund(ORDER_ID, SELLER, "商品有瑕疵");

            assertEquals(ORDER_ID, vo.getOrderId());
            assertEquals(new BigDecimal("500.00"), vo.getBalance(), "应返回退款后的余额");
            ArgumentCaptor<Order> captor = ArgumentCaptor.forClass(Order.class);
            verify(orderService).updateById(captor.capture());
            assertEquals(5, captor.getValue().getStatus(), "订单应变为 5 已退款");
            verify(walletService).refund(eq(BUYER), any(), any());
            verify(productMapper).update(any(), any());
        }

        @Test
        @DisplayName("★ 待付款阶段不能退款 → 6008（应先取消）")
        void refundIllegal() {
            when(orderService.getById(ORDER_ID)).thenReturn(order(0, LocalDateTime.now()));
            assertThrows(PaymentException.class, () -> service.refund(ORDER_ID, BUYER, "不想买了"));
            verify(walletService, never()).refund(anyLong(), any(), any());
        }

        @Test
        @DisplayName("★ 非交易双方不能退款 → 6004")
        void notParty() {
            when(orderService.getById(ORDER_ID)).thenReturn(order(2, LocalDateTime.now()));
            assertThrows(OrderException.class, () -> service.refund(ORDER_ID, 999L, "路人"));
        }
    }
}
