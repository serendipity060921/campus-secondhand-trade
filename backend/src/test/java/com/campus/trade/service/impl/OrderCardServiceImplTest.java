package com.campus.trade.service.impl;

import com.campus.trade.entity.Message;
import com.campus.trade.entity.Order;
import com.campus.trade.mapper.MessageMapper;
import com.campus.trade.service.ChatPushService;
import com.campus.trade.service.OrderCardService;
import com.campus.trade.service.ProductService;
import org.junit.jupiter.api.BeforeAll;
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
 * 订单系统卡片消息（v0.22：按收件人视角生成文案）。
 *
 * <p>v0.22 的两条硬要求：</p>
 * <ol>
 *   <li><b>双方各收一张</b>：买家要知道"我该付钱/我等收货"，卖家要知道"该我发货"</li>
 *   <li><b>文案不能第三人称自称</b>：买家收到的卡片写「我已下单」，而不是「买家已拍下」
 *       （学生实测反馈：自己看到"买家"两个字很怪）</li>
 * </ol>
 */
class OrderCardServiceImplTest {

    /**
     * 纯单测里用到 LambdaUpdateWrapper（清空历史按钮）时，MyBatis-Plus 需要实体元数据，
     * 否则会抛 "can not find lambda cache for this entity" —— 这里手动初始化。
     */
    @BeforeAll
    static void initTableInfo() {
        org.apache.ibatis.builder.MapperBuilderAssistant assistant =
                new org.apache.ibatis.builder.MapperBuilderAssistant(
                        new com.baomidou.mybatisplus.core.MybatisConfiguration(), "");
        com.baomidou.mybatisplus.core.metadata.TableInfoHelper.initTableInfo(
                assistant, com.campus.trade.entity.Message.class);
    }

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
        o.setOrderNo("202612030000000088");
        o.setProductId(5L);
        o.setProductTitle("宿舍小台灯");
        o.setBuyerId(BUYER);
        o.setSellerId(SELLER);
        o.setAmount(new BigDecimal("25.50"));
        return o;
    }

    private List<Message> captured() {
        ArgumentCaptor<Message> cap = ArgumentCaptor.forClass(Message.class);
        verify(messageMapper, org.mockito.Mockito.atLeast(0)).insert(cap.capture());
        return cap.getAllValues();
    }

    private Message of(List<Message> msgs, Long toId) {
        return msgs.stream().filter(m -> toId.equals(m.getToUserId())).findFirst().orElseThrow();
    }

    @Nested
    @DisplayName("一、双方各收一张，且文案按视角")
    class PerRecipient {

        @Test
        @DisplayName("★ 下单：买家收「我已下单，待付款」+ 去支付按钮")
        void createdForBuyerUsesFirstPerson() {
            service.notify(order(), OrderCardService.Stage.CREATED, BUYER);
            Message m = of(captured(), BUYER);
            assertThat(m.getContent()).contains("我已下单").doesNotContain("买家已");
            assertThat(m.getAction()).isEqualTo("PAY");
        }

        @Test
        @DisplayName("★ 下单：卖家收「买家已拍下，待付款」，没有按钮")
        void createdForSellerText() {
            service.notify(order(), OrderCardService.Stage.CREATED, BUYER);
            Message m = of(captured(), SELLER);
            assertThat(m.getContent()).contains("买家已拍下");
            assertThat(m.getAction()).isNull();
        }

        @Test
        @DisplayName("★ 付款：卖家收「买家已付款，等待你发货」+ 去发货；买家收「我已付款，等待卖家发货」")
        void paidPerSide() {
            service.notify(order(), OrderCardService.Stage.PAID, BUYER);
            List<Message> msgs = captured();
            assertThat(of(msgs, SELLER).getContent()).contains("等待你发货");
            assertThat(of(msgs, SELLER).getAction()).isEqualTo("DELIVER");
            assertThat(of(msgs, BUYER).getContent()).contains("我已付款");
            assertThat(of(msgs, BUYER).getAction()).isNull();
        }

        @Test
        @DisplayName("★ 发货：买家收「卖家已发货」+ 去收货；卖家收「你已发货」")
        void deliveredPerSide() {
            service.notify(order(), OrderCardService.Stage.DELIVERED, SELLER);
            List<Message> msgs = captured();
            assertThat(of(msgs, BUYER).getContent()).contains("卖家已发货");
            assertThat(of(msgs, BUYER).getAction()).isEqualTo("RECEIVE");
            assertThat(of(msgs, SELLER).getContent()).contains("你已发货");
            assertThat(of(msgs, SELLER).getAction()).isNull();
        }

        @Test
        @DisplayName("完成 / 退款 / 取消：双方都收到，且都没有按钮")
        void terminalStagesBothSidesNoButton() {
            for (OrderCardService.Stage s : List.of(OrderCardService.Stage.FINISHED,
                    OrderCardService.Stage.REFUNDED,
                    OrderCardService.Stage.CANCELLED)) {
                messageMapper = mock(MessageMapper.class);
                service = new OrderCardServiceImpl(messageMapper, productService, chatPushService);
                service.notify(order(), s, BUYER);
                List<Message> msgs = captured();
                assertThat(msgs).hasSize(2);
                assertThat(msgs).allMatch(m -> m.getAction() == null);
            }
        }
    }

    @Nested
    @DisplayName("二、卡片字段与失败兜底")
    class Fields {

        @Test
        @DisplayName("type=3、带 orderId、首行标题、推送两次（买卖双方）")
        void cardFieldsAndPush() {
            service.notify(order(), OrderCardService.Stage.PAID, BUYER);
            Message m = of(captured(), SELLER);
            assertThat(m.getType()).isEqualTo(OrderCardServiceImpl.TYPE_ORDER_CARD);
            assertThat(m.getOrderId()).isEqualTo(ORDER_ID);
            assertThat(m.getProductId()).isEqualTo(5L);
            assertThat(m.getIsRead()).isZero();
            assertThat(m.getContent().split("\n")).hasSizeGreaterThanOrEqualTo(2);
            verify(chatPushService, times(2)).pushMessage(any());
        }

        @Test
        @DisplayName("★ 订单推进时清掉历史卡片上的按钮（避免已完成还显示「去收货」）")
        void clearsOldCardActions() {
            service.notify(order(), OrderCardService.Stage.FINISHED, BUYER);
            // 每次 notify 都会先执行一次"清空本订单历史 action"
            verify(messageMapper, org.mockito.Mockito.atLeastOnce()).update(any(), any());
        }

        @Test
        @DisplayName("★ 入库异常时 notify 不抛（已扣款的支付不能被回滚）")
        void insertFailureIsSwallowed() {
            doThrow(new RuntimeException("数据库抖动")).when(messageMapper).insert(any(Message.class));
            assertThatCode(() -> service.notify(order(), OrderCardService.Stage.PAID, BUYER))
                    .doesNotThrowAnyException();
        }

        @Test
        @DisplayName("order 为 null 或没有 id 时直接返回")
        void nullOrderIgnored() {
            service.notify(null, OrderCardService.Stage.PAID, BUYER);
            service.notify(new Order(), OrderCardService.Stage.PAID, BUYER);
            verify(messageMapper, org.mockito.Mockito.never()).insert(any(Message.class));
        }
    }
}
