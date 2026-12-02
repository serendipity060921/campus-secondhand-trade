package com.campus.trade.controller;

import com.campus.trade.common.context.LoginUser;
import com.campus.trade.common.context.UserContext;
import com.campus.trade.common.exception.GlobalExceptionHandler;
import com.campus.trade.service.WalletService;
import com.campus.trade.vo.WalletVO;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.math.BigDecimal;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;

/**
 * 钱包接口层验证（v0.20 模拟支付）。
 *
 * <p>钱包是"钱"的入口，接口层必须保证：<b>只能查/充自己的钱包</b>，
 * 用户 id 一律来自 Token，不接受前端传入。</p>
 */
class WalletControllerTest {

    private static final Long UID = 7L;

    private WalletService walletService;
    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        walletService = mock(WalletService.class);
        mvc = MockMvcBuilders
                .standaloneSetup(new WalletController(walletService))
                .setControllerAdvice(new GlobalExceptionHandler())
                .build();
    }

    @AfterEach
    void tearDown() {
        UserContext.clear();
    }

    private void login() {
        UserContext.set(new LoginUser(UID, "stu_demo", 0));
    }

    private WalletVO wallet(String balance) {
        WalletVO vo = new WalletVO();
        vo.setUserId(UID);
        vo.setBalance(new BigDecimal(balance));
        vo.setMock(true);
        return vo;
    }

    @Test
    @DisplayName("★ 查余额：只查当前登录用户（Token 身份）")
    void myWallet() throws Exception {
        login();
        when(walletService.getWallet(UID)).thenReturn(wallet("500.00"));

        mvc.perform(get("/api/wallet"))
                .andExpect(jsonPath("$.code").value(200))
                .andExpect(jsonPath("$.data.balance").value(500.00))
                .andExpect(jsonPath("$.data.mock").value(true));

        verify(walletService).getWallet(UID);
    }

    @Test
    @DisplayName("★ 充值：金额与幂等键透传给服务，返回充值后余额")
    void recharge() throws Exception {
        login();
        when(walletService.recharge(eq(UID), any(), any())).thenReturn(wallet("600.00"));

        mvc.perform(post("/api/wallet/recharge").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"amount\":100,\"requestId\":\"req-9\"}"))
                .andExpect(jsonPath("$.code").value(200))
                .andExpect(jsonPath("$.data.balance").value(600.00));

        verify(walletService).recharge(UID, new BigDecimal("100"), "req-9");
    }

    @Test
    @DisplayName("★ 未登录查余额 → 401，不调用服务")
    void needsLogin() throws Exception {
        mvc.perform(get("/api/wallet")).andExpect(jsonPath("$.code").value(401));
        verify(walletService, never()).getWallet(anyLong());
    }
}
