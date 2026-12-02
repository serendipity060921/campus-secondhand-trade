package com.campus.trade.controller;

import com.campus.trade.common.context.LoginUser;
import com.campus.trade.common.context.UserContext;
import com.campus.trade.common.exception.GlobalExceptionHandler;
import com.campus.trade.common.exception.PaymentException;
import com.campus.trade.service.PaymentService;
import com.campus.trade.vo.PaymentVO;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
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
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;

/**
 * 支付接口层验证（v0.20）。
 *
 * <p>接口层要守住一件事：<b>付款人身份只能来自 Token</b>，
 * 前端传不了 userId（否则就能替别人花钱）。这里验证控制器确实用
 * {@code UserContext.getUserId()} 作为付款人，而不是请求体里的字段。</p>
 */
class PaymentControllerTest {

    private static final Long UID = 7L;

    private PaymentService paymentService;
    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        paymentService = mock(PaymentService.class);
        mvc = MockMvcBuilders
                .standaloneSetup(new PaymentController(paymentService))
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

    private PaymentVO vo() {
        PaymentVO vo = new PaymentVO();
        vo.setOrderId(55L);
        vo.setOrderNo("202612020000000001");
        vo.setAmount(new BigDecimal("15.00"));
        vo.setPayStatus(1);
        vo.setBalance(new BigDecimal("473.00"));
        vo.setMock(true);
        return vo;
    }

    @Nested
    @DisplayName("一、支付")
    class Pay {

        @Test
        @DisplayName("★ 付款人取自 Token（不是请求体），并返回支付结果")
        void payUsesTokenIdentity() throws Exception {
            login();
            when(paymentService.pay(eq(55L), eq(UID), any())).thenReturn(vo());

            mvc.perform(post("/api/payment/pay").contentType(MediaType.APPLICATION_JSON)
                            .content("{\"orderId\":55,\"requestId\":\"req-1\"}"))
                    .andExpect(jsonPath("$.code").value(200))
                    .andExpect(jsonPath("$.data.payStatus").value(1))
                    .andExpect(jsonPath("$.data.balance").value(473.00));

            // 关键断言：付款人是 Token 里的 7，而非请求体伪造的其他 id
            verify(paymentService).pay(55L, UID, "req-1");
        }

        @Test
        @DisplayName("★ 未登录支付 → 401，且不会调用支付服务")
        void payNeedsLogin() throws Exception {
            mvc.perform(post("/api/payment/pay").contentType(MediaType.APPLICATION_JSON)
                            .content("{\"orderId\":55,\"requestId\":\"req-1\"}"))
                    .andExpect(jsonPath("$.code").value(401));
            verify(paymentService, never()).pay(anyLong(), anyLong(), any());
        }
    }

    @Nested
    @DisplayName("二、退款")
    class Refund {

        @Test
        @DisplayName("★ 退款业务异常（6008）能正确透出到响应体")
        void refundIllegalMapped() throws Exception {
            login();
            when(paymentService.refund(eq(55L), eq(UID), any())).thenThrow(PaymentException.refundIllegal());

            mvc.perform(post("/api/payment/refund").contentType(MediaType.APPLICATION_JSON)
                            .content("{\"orderId\":55,\"reason\":\"商品有瑕疵\"}"))
                    .andExpect(jsonPath("$.code").value(6008));
        }
    }
}
