package com.campus.trade.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.campus.trade.common.cache.CacheEvictor;
import com.campus.trade.common.constant.OrderStatus;
import com.campus.trade.common.exception.OrderException;
import com.campus.trade.common.exception.PaymentException;
import com.campus.trade.entity.Order;
import com.campus.trade.entity.Payment;
import com.campus.trade.entity.Product;
import com.campus.trade.mapper.PaymentMapper;
import com.campus.trade.service.OrderService;
import com.campus.trade.service.PaymentService;
import com.campus.trade.service.ProductService;
import com.campus.trade.service.WalletService;
import com.campus.trade.vo.PaymentVO;
import com.campus.trade.vo.WalletVO;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.Objects;
import java.util.concurrent.ThreadLocalRandom;

/**
 * 支付服务实现（v0.20 模拟支付）。
 *
 * <p>三个必须守住的边界（也是单测重点）：</p>
 * <ol>
 *   <li><b>状态边界</b>：只有 0 待付款能支付；1 待发货 只能确认发货；1/2 才能退款；</li>
 *   <li><b>时间边界</b>：超过 30 分钟未支付 → 订单取消、商品回到在售，支付请求被拒；</li>
 *   <li><b>钱货一致</b>：钱包扣款与订单状态在同一事务里，任一步失败整体回滚。</li>
 * </ol>
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class PaymentServiceImpl implements PaymentService {

    /** 支付超时时间（分钟） */
    public static final int PAY_TIMEOUT_MINUTES = 30;

    private static final DateTimeFormatter NO_FMT = DateTimeFormatter.ofPattern("yyyyMMddHHmmss");

    private final OrderService orderService;
    private final ProductService productService;
    private final WalletService walletService;

    /** v0.21：支付/退款后往会话里发系统卡片 */
    private final com.campus.trade.service.OrderCardService orderCardService;
    private final PaymentMapper paymentMapper;
    private final CacheEvictor cacheEvictor;

    @Override
    @Transactional(rollbackFor = Exception.class)
    public PaymentVO pay(Long orderId, Long userId, String requestId) {
        Order order = requireOrder(orderId);
        // ① 只有买家能付款
        if (!Objects.equals(order.getBuyerId(), userId)) {
            throw OrderException.noPermission();
        }
        // ② 只有「待付款」能支付
        if (!OrderStatus.PENDING.getCode().equals(order.getStatus())) {
            throw OrderException.statusIllegal();
        }
        // ③ 已超时：直接取消订单并拒绝支付（防止"超时单"被付款）
        if (isExpired(order)) {
            cancelOrder(order, "支付超时自动取消");
            throw PaymentException.timeout();
        }
        // ④ 幂等：已支付过则直接返回结果，不重复扣款
        Payment exist = findByOrder(orderId);
        if (exist != null && Payment.STATUS_PAID == exist.getStatus()) {
            log.info("[支付] 幂等命中 orderNo={} requestId={}", order.getOrderNo(), requestId);
            return toVO(order, exist, null);
        }

        // ⑤ 扣余额（钱包侧还有一层幂等：bizNo = orderNo）
        WalletVO wallet = walletService.pay(order.getBuyerId(), order.getAmount(), order.getOrderNo());

        // ⑥ 订单推进到「待发货」，写入支付方式与时间
        LocalDateTime now = LocalDateTime.now();
        Order update = new Order();
        update.setId(order.getId());
        update.setStatus(OrderStatus.DELIVERING.getCode());
        update.setPayType(Payment.PAY_TYPE_MOCK);
        update.setPayTime(now);
        orderService.updateById(update);

        // ⑦ 记录支付单
        Payment payment = exist == null ? newPayment(order) : exist;
        payment.setStatus(Payment.STATUS_PAID);
        payment.setPayTime(now);
        if (exist == null) {
            paymentMapper.insert(payment);
        } else {
            paymentMapper.updateById(payment);
        }

        cacheEvictor.productChanged(order.getProductId());
        log.info("[支付] 成功 orderNo={} amount={} 余额={}", order.getOrderNo(), order.getAmount(), wallet.getBalance());
        orderCardService.notify(order, com.campus.trade.service.OrderCardService.Stage.PAID, userId);
        return toVO(order, payment, wallet.getBalance());
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public PaymentVO refund(Long orderId, Long userId, String reason) {
        Order order = requireOrder(orderId);
        boolean isParty = Objects.equals(order.getBuyerId(), userId)
                || Objects.equals(order.getSellerId(), userId);
        if (!isParty) {
            throw OrderException.noPermission();
        }
        // 只有 1 待发货 / 2 待收货 可退款（方案 A：谁发起谁退）
        boolean refundable = OrderStatus.DELIVERING.getCode().equals(order.getStatus())
                || OrderStatus.RECEIVING.getCode().equals(order.getStatus());
        if (!refundable) {
            throw PaymentException.refundIllegal();
        }

        // 退款回买家余额（幂等：bizNo = orderNo:refund）
        WalletVO wallet = walletService.refund(order.getBuyerId(), order.getAmount(), order.getOrderNo() + ":refund");

        LocalDateTime now = LocalDateTime.now();
        Order update = new Order();
        update.setId(order.getId());
        update.setStatus(OrderStatus.REFUNDED.getCode());
        update.setCancelTime(now);
        update.setCancelReason("已退款：" + (reason == null || reason.isBlank() ? "双方协商退款" : reason));
        orderService.updateById(update);

        productService.getBaseMapper().update(null, new LambdaUpdateWrapper<Product>()
                .set(Product::getStatus, 1)
                .eq(Product::getId, order.getProductId())
                .eq(Product::getStatus, 4));

        Payment payment = findByOrder(orderId);
        if (payment != null) {
            payment.setStatus(Payment.STATUS_REFUNDED);
            payment.setRefundTime(now);
            paymentMapper.updateById(payment);
        }
        cacheEvictor.productChanged(order.getProductId());
        log.info("[退款] orderNo={} 发起人={} 原因={} 余额={}",
                order.getOrderNo(), userId, reason, wallet.getBalance());
        orderCardService.notify(order, com.campus.trade.service.OrderCardService.Stage.REFUNDED, userId);
        return toVO(order, payment, wallet.getBalance());
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public int closeExpired() {
        LocalDateTime deadline = LocalDateTime.now().minusMinutes(PAY_TIMEOUT_MINUTES);
        List<Order> expired = orderService.list(new LambdaQueryWrapper<Order>()
                .eq(Order::getStatus, OrderStatus.PENDING.getCode())
                .lt(Order::getCreateTime, deadline)
                .last("LIMIT 100"));
        int closed = 0;
        for (Order order : expired) {
            cancelOrder(order, "支付超时自动取消");
            Payment payment = findByOrder(order.getId());
            if (payment != null) {
                payment.setStatus(Payment.STATUS_CLOSED);
                paymentMapper.updateById(payment);
            }
            closed++;
        }
        if (closed > 0) {
            log.info("[支付超时] 本次关闭 {} 笔", closed);
        }
        return closed;
    }

    /* ---------------- 内部方法 ---------------- */

    private Order requireOrder(Long orderId) {
        Order order = orderService.getById(orderId);
        if (order == null) {
            throw OrderException.notFound();
        }
        return order;
    }

    private boolean isExpired(Order order) {
        if (order.getCreateTime() == null) {
            return false;
        }
        return order.getCreateTime().plusMinutes(PAY_TIMEOUT_MINUTES).isBefore(LocalDateTime.now());
    }

    /** 取消订单：状态置 4 + 商品回到在售（幂等：只处理待付款） */
    private void cancelOrder(Order order, String reason) {
        Order update = new Order();
        update.setId(order.getId());
        update.setStatus(OrderStatus.CANCELLED.getCode());
        update.setCancelTime(LocalDateTime.now());
        update.setCancelReason(reason);
        orderService.updateById(update);
        productService.getBaseMapper().update(null, new LambdaUpdateWrapper<Product>()
                .set(Product::getStatus, 1)
                .eq(Product::getId, order.getProductId())
                .eq(Product::getStatus, 4));
        cacheEvictor.productChanged(order.getProductId());
        log.info("[订单取消] orderNo={} 原因={}", order.getOrderNo(), reason);
    }

    private Payment newPayment(Order order) {
        Payment payment = new Payment();
        payment.setPayNo("PAY" + LocalDateTime.now().format(NO_FMT)
                + String.format("%04d", ThreadLocalRandom.current().nextInt(10000)));
        payment.setOrderId(order.getId());
        payment.setOrderNo(order.getOrderNo());
        payment.setUserId(order.getBuyerId());
        payment.setAmount(order.getAmount());
        payment.setStatus(Payment.STATUS_PENDING);
        payment.setIdempotentKey("order:" + order.getId());
        payment.setExpireAt((order.getCreateTime() == null ? LocalDateTime.now() : order.getCreateTime())
                .plusMinutes(PAY_TIMEOUT_MINUTES));
        payment.setCreateTime(LocalDateTime.now());
        return payment;
    }

    private Payment findByOrder(Long orderId) {
        return paymentMapper.selectOne(new LambdaQueryWrapper<Payment>()
                .eq(Payment::getOrderId, orderId)
                .last("LIMIT 1"));
    }

    private PaymentVO toVO(Order order, Payment payment, java.math.BigDecimal balance) {
        PaymentVO vo = new PaymentVO();
        vo.setOrderId(order.getId());
        vo.setOrderNo(order.getOrderNo());
        vo.setAmount(order.getAmount());
        vo.setPayStatus(payment == null ? Payment.STATUS_PENDING : payment.getStatus());
        vo.setPayTime(payment == null ? null : payment.getPayTime());
        vo.setBalance(balance);
        vo.setMock(Boolean.TRUE);
        return vo;
    }
}
