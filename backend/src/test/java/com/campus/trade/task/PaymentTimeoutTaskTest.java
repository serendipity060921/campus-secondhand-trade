package com.campus.trade.task;

import com.campus.trade.service.PaymentService;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.mockito.Mockito.doThrow;

/**
 * 支付超时任务（v0.20）。
 *
 * <p>定时任务最怕的不是"跑得慢"，而是<b>一次异常把后续调度搞停</b>。
 * 所以这里两条用例：正常调用一次；服务抛异常时任务必须自己吞掉、不外抛。</p>
 */
class PaymentTimeoutTaskTest {

    @Test
    @DisplayName("正常执行：调用一次 closeExpired")
    void runOnce() {
        PaymentService service = mock(PaymentService.class);
        when(service.closeExpired()).thenReturn(2);

        new PaymentTimeoutTask(service).closeExpired();

        verify(service).closeExpired();
    }

    @Test
    @DisplayName("★ 服务抛异常时任务不外抛（否则调度会被停掉）")
    void exceptionSwallowed() {
        PaymentService service = mock(PaymentService.class);
        doThrow(new RuntimeException("数据库连接失败")).when(service).closeExpired();

        // 只要不抛异常即通过
        new PaymentTimeoutTask(service).closeExpired();

        verify(service).closeExpired();
    }
}
