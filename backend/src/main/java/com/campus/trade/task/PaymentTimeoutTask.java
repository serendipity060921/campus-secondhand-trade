package com.campus.trade.task;

import com.campus.trade.service.PaymentService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/**
 * 支付超时关闭任务（v0.20）。
 *
 * <p>每分钟扫一次「超过 30 分钟仍未支付」的订单，批量关闭并让商品回到在售。</p>
 *
 * <p>两个设计取舍：</p>
 * <ul>
 *   <li><b>定时扫描而不是延迟队列</b>：个人项目单机部署，扫描足够且可观测（日志能看到关了几笔）；</li>
 *   <li><b>只处理 status=0</b>：保证幂等，重复执行不会误伤已支付订单。</li>
 * </ul>
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class PaymentTimeoutTask {

    private final PaymentService paymentService;

    @Scheduled(fixedDelay = 60_000, initialDelay = 30_000)
    public void closeExpired() {
        try {
            int closed = paymentService.closeExpired();
            if (closed > 0) {
                log.info("[支付超时任务] 关闭 {} 笔未支付订单", closed);
            }
        } catch (Exception e) {
            // 定时任务不能把异常抛出去，否则后续调度可能被停掉
            log.error("[支付超时任务] 执行失败：{}", e.getMessage(), e);
        }
    }
}
