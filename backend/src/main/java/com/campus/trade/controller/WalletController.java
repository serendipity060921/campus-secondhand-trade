package com.campus.trade.controller;

import com.campus.trade.common.annotation.LoginRequired;
import com.campus.trade.common.annotation.RateLimit;
import com.campus.trade.common.context.UserContext;
import com.campus.trade.common.result.Result;
import com.campus.trade.dto.WalletRechargeDTO;
import com.campus.trade.service.WalletService;
import com.campus.trade.vo.WalletVO;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 钱包接口（v0.20 模拟支付）。
 *
 * <p><b>重要说明</b>：本模块为<b>模拟支付</b>，不接入真实资金渠道。
 * 充值只是给用户余额加数字，用于验证"支付 → 超时取消 → 退款"的完整流程。</p>
 */
@Slf4j
@Tag(name = "钱包（模拟支付）")
@RestController
@RequestMapping("/api/wallet")
@RequiredArgsConstructor
public class WalletController {

    private final WalletService walletService;

    /** 查我的余额 */
    @LoginRequired
    @Operation(summary = "查询我的余额（模拟支付）")
    @GetMapping
    public Result<WalletVO> myWallet() {
        return Result.success(walletService.getWallet(UserContext.getUserId()));
    }

    /** 模拟充值（同一 requestId 重复提交只入账一次） */
    @LoginRequired
    @Operation(summary = "模拟充值（幂等：按 requestId）")
    @PostMapping("/recharge")
    @RateLimit(key = "wallet-recharge", limit = 10, window = 300, dimension = RateLimit.Dimension.USER,
            message = "充值过于频繁，请稍后再试")
    public Result<WalletVO> recharge(@Valid @RequestBody WalletRechargeDTO dto) {
        Long userId = UserContext.getUserId();
        log.info("[模拟充值] userId={} amount={} requestId={}", userId, dto.getAmount(), dto.getRequestId());
        return Result.success("充值成功（模拟）", walletService.recharge(userId, dto.getAmount(), dto.getRequestId()));
    }
}
