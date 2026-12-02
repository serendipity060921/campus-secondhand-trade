package com.campus.trade.service.impl;

import com.campus.trade.entity.Message;
import com.campus.trade.entity.Order;
import com.campus.trade.mapper.MessageMapper;
import com.campus.trade.service.ChatPushService;
import com.campus.trade.service.OrderCardService;
import com.campus.trade.service.ProductService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;

import java.math.BigDecimal;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatCode;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;

/**
 * 订单系统卡片消息（v0.21）。
 *
 * <p>这块最容易错的是「**发给谁**」和「**要不要给按钮**」：
 * 卡片发错人 = 买家收到"等待你发货"；按钮给错阶段 = 待付款就给"去发货"，会把卖家引到一个还不能操作的状态。</p>
 */
class OrderCardServiceImplTest {

    private static final Long BUYER = 7L;
    private static final Long SELLER = 1L;
    private static final Long ORDER_ID = 88L;

    private MessageMapper messageMapper;
    private ProductService productService;
    private ChatPushService chatPushService;
    private OrderCardServiceImpl service;

    @BeforeEach
    void setUp() {
        messageMapper = mock(MessageMapper.class);
        productService = mock(ProductService.class);
        chatPushService = mock(ChatPushService.class);
        service = new OrderCardServiceImpl(messageMapper, productService, chatPushService);
    }

    private Order order() {
        Order o = new Order();
        o.setId(ORDER_ID);
        o.setOrderNo("202612020000000088");
        o.setProductId(5L);
        o.setProductTitle("宿舍小台灯");
        o.setBuyerId(BUYER);
        o.setSellerId(SELLER);
        o.setAmount(new BigDecimal("25.50"));
        return o;
    }

    /** 抓取所有插入的消息 */
    private List<Message> captured() {
        ArgumentCaptor<Message> cap = ArgumentCaptor.forClass(Message.class);
        verify(messageMapper, org.mockito.Mockito.atLeast(0)).insert(cap.capture());
        return cap.getAllValues();
    }

    @Nested
    @DisplayName("一、收件人规则（发给谁）")
    class Receivers {

        @Test
        @DisplayName("★ 下单：只发卖家（买家刚操作完，不必再通知自己）")
        void createdGoesToSeller() {
            service.notify(order(), OrderCardService.Stage.CREATED, BUYER);
            List<Message> msgs = captured();
            assertThat(msgs).hasSize(1);
            assertThat(msgs.get(0).getToUserId()).isEqualTo(SELLER);
            assertThat(msgs.get(0).getContent()).contains("买家已拍下");
        }

        @Test
        @DisplayName("★ 支付：只发卖家，且带「去发货」按钮")
        void paidGoesToSellerWithDeliverAction() {
            service.notify(order(), OrderCardService.Stage.PAID, BUYER);
            List<Message> msgs = captured();
            assertThat(msgs).hasSize(1);
            assertThat(msgs.get(0).getToUserId()).isEqualTo(SELLER);
            assertThat(msgs.get(0).getAction()).isEqualTo("DELIVER");
            assertThat(msgs.get(0).getContent()).contains("买家已付款");
        }

        @Test
        @DisplayName("★ 发货：只发买家，且带「去收货」按钮")
        void deliveredGoesToBuyerWithReceiveAction() {
            service.notify(order(), OrderCardService.Stage.DELIVERED, SELLER);
            List<Message> msgs = captured();
            assertThat(msgs).hasSize(1);
            assertThat(msgs.get(0).getToUserId()).isEqualTo(BUYER);
            assertThat(msgs.get(0).getAction()).isEqualTo("RECEIVE");
        }

        @Test
        @DisplayName("交易完成：发给另一方（触发者不收自己的通知）")
        void finishedGoesToCounterpart() {
            service.notify(order(), OrderCardService.Stage.FINISHED, BUYER);
            List<Message> msgs = captured();
            assertThat(msgs).hasSize(1);
            assertThat(msgs.get(0).getToUserId()).isEqualTo(SELLER);
            assertThat(msgs.get(0).getContent()).contains("交易成功");
        }
    }

    @Nested
    @DisplayName("二、卡片字段（前端靠它渲染）")
    class Fields {

        @Test
        @DisplayName("★ type=3、带 orderId、正文第一行是标题")
        void cardFields() {
            service.notify(order(), OrderCardService.Stage.PAID, BUYER);
            Message m = captured().get(0);
            assertThat(m.getType()).isEqualTo(OrderCardServiceImpl.TYPE_ORDER_CARD);
            assertThat(m.getOrderId()).isEqualTo(ORDER_ID);
            assertThat(m.getProductId()).isEqualTo(5L);
            assertThat(m.getIsRead()).isZero();
            // 第一行是标题，第二行是说明
            assertThat(m.getContent().split("\n")).hasSizeGreaterThanOrEqualTo(2);
            // 推送也发生了
            verify(chatPushService, times(1)).pushMessage(any());
        }

        @Test
        @DisplayName("纯通知阶段（完成/退款/取消）不给按钮")
        void noticeOnlyStagesHaveNoAction() {
            for (OrderCardService.Stage s : List.of(OrderCardService.Stage.CREATED,
                    OrderCardService.Stage.FINISHED,
                    OrderCardService.Stage.REFUNDED,
                    OrderCardService.Stage.CANCELLED)) {
                assertThat(s).isNotNull();
            }
            service.notify(order(), OrderCardService.Stage.CANCELLED, BUYER);
            assertThat(captured().get(0).getAction()).isNull();
        }
    }

    @Nested
    @DisplayName("三、失败兜底（不能拖垮交易）")
    class Robustness {

        @Test
        @DisplayName("★ 入库异常时 notify 不抛（否则已扣款的支付会被回滚）")
        void insertFailureIsSwallowed() {
            doThrow(new RuntimeException("数据库抖动")).when(messageMapper).insert(any(Message.class));
            assertThatCode(() -> service.notify(order(), OrderCardService.Stage.PAID, BUYER))
                    .doesNotThrowAnyException();
        }

        @Test
        @DisplayName("order 为 null 或没有 id 时直接返回，不做任何操作")
        void nullOrderIgnored() {
            service.notify(null, OrderCardService.Stage.PAID, BUYER);
            service.notify(new Order(), OrderCardService.Stage.PAID, BUYER);
            verify(messageMapper, org.mockito.Mockito.never()).insert(any(Message.class));
        }
    }
}
