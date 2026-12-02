package com.campus.trade.controller;

import com.campus.trade.common.annotation.LoginRequired;
import com.campus.trade.common.annotation.RateLimit;
import com.campus.trade.common.context.UserContext;
import com.campus.trade.common.result.Result;
import com.campus.trade.dto.PaymentPayDTO;
import com.campus.trade.dto.PaymentRefundDTO;
import com.campus.trade.service.PaymentService;
import com.campus.trade.vo.PaymentVO;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 支付接口（v0.20 模拟支付）。
 *
 * <p><b>模拟支付</b>：不接入真实资金渠道，只做余额扣减与状态流转，
 * 用于验证「支付 → 发货 → 收货 → 退款」的完整闭环。</p>
 */
@Slf4j
@Tag(name = "支付（模拟支付）")
@RestController
@RequestMapping("/api/payment")
@RequiredArgsConstructor
public class PaymentController {

    private final PaymentService paymentService;

    /** 支付订单（幂等：按 orderId + requestId） */
    @LoginRequired
    @Operation(summary = "支付订单（模拟支付）")
    @PostMapping("/pay")
    @RateLimit(key = "payment-pay", limit = 10, window = 300, dimension = RateLimit.Dimension.USER,
            message = "支付操作过于频繁，请稍后再试")
    public Result<PaymentVO> pay(@Valid @RequestBody PaymentPayDTO dto) {
        Long userId = UserContext.getUserId();
        log.info("[模拟支付] userId={} orderId={} requestId={}", userId, dto.getOrderId(), dto.getRequestId());
        return Result.success("支付成功（模拟）",
                paymentService.pay(dto.getOrderId(), userId, dto.getRequestId()));
    }

    /** 退款（方案 A：买卖双方都可发起，全额退回买家余额） */
    @LoginRequired
    @Operation(summary = "申请退款（模拟支付，全额回余额）")
    @PostMapping("/refund")
    @RateLimit(key = "payment-refund", limit = 10, window = 300, dimension = RateLimit.Dimension.USER,
            message = "退款操作过于频繁，请稍后再试")
    public Result<PaymentVO> refund(@Valid @RequestBody PaymentRefundDTO dto) {
        Long userId = UserContext.getUserId();
        log.info("[退款] userId={} orderId={}", userId, dto.getOrderId());
        return Result.success("退款成功（模拟）",
                paymentService.refund(dto.getOrderId(), userId, dto.getReason()));
    }
}
