package com.campus.trade.service.impl;

import com.campus.trade.entity.Message;
import com.campus.trade.entity.Order;
import com.campus.trade.entity.Product;
import com.campus.trade.mapper.MessageMapper;
import com.campus.trade.service.ChatPushService;
import com.campus.trade.service.OrderCardService;
import com.campus.trade.service.ProductService;
import com.campus.trade.vo.MessageVO;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.BeanUtils;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

/**
 * 订单系统卡片消息实现（v0.21 / v0.22）。
 *
 * <p><b>v0.22 变化：文案按"收件人视角"生成</b>。此前一张卡片只发一方、且用第三人称写
 * （"买家已拍下"），买家看到自己被称为"买家"很怪。现在<b>买卖双方各收一张</b>，
 * 文案分别用第一人称/第二人称：</p>
 *
 * <pre>
 *   阶段       发给买家                        发给卖家
 *   下单       我已下单，待付款 [去支付]        买家已拍下，待付款
 *   付款       我已付款，等待卖家发货           买家已付款，等待你发货 [去发货]
 *   发货       卖家已发货，等待你确认收货 [去收货]  你已发货，等待买家确认收货
 *   完成       交易成功，别忘了评价对方          买家已确认收货，交易成功
 *   退款       订单已退款，款项已退回你的余额      订单已退款，款项已退回买家余额
 *   取消       订单已取消，商品已重新上架         订单已取消，商品已重新上架
 * </pre>
 *
 * <p>复用 `message` 表：`type=3` 区分系统卡片，`order_id` 用于点卡片跳订单，`action` 决定按钮。</p>
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class OrderCardServiceImpl implements OrderCardService {

    /** message.type：3 = 订单系统卡片 */
    public static final int TYPE_ORDER_CARD = 3;

    private final MessageMapper messageMapper;
    private final ProductService productService;
    private final ChatPushService chatPushService;

    @Override
    public void notify(Order order, Stage stage, Long actorId) {
        if (order == null || order.getId() == null) {
            return;
        }
        try {
            // ★ v0.22：先把**本订单历史卡片上的按钮清掉**。
            // 否则「去收货」会一直留在会话里 —— 学生实测：明明已经收过货，卡片上还挂着按钮。
            clearOldActions(order.getId());
            // 双方各发一张：文案按视角生成，避免"自己称自己为买家/卖家"
            // from 必须记为**对方**：历史消息是按 (from,to) 这一对查的，
            // 若 from=to=自己，这条卡片在会话里永远查不出来（v0.22 实测踩到）
            if (order.getBuyerId() != null) {
                Long from = order.getSellerId() != null ? order.getSellerId() : order.getBuyerId();
                insertAndPush(order, forBuyer(stage), order.getBuyerId(), from);
            }
            if (order.getSellerId() != null) {
                Long from = order.getBuyerId() != null ? order.getBuyerId() : order.getSellerId();
                insertAndPush(order, forSeller(stage), order.getSellerId(), from);
            }
        } catch (Exception e) {
            // 卡片发不出去不影响交易，对方仍可在订单列表看到状态
            log.error("[订单卡片失败] orderId={} stage={} 原因={}", order.getId(), stage, e.getMessage());
        }
    }

    /** 清掉该订单所有历史卡片的 action（按钮），避免"已完成还显示去收货" */
    private void clearOldActions(Long orderId) {
        messageMapper.update(null, new com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<Message>()
                .eq(Message::getOrderId, orderId)
                .isNotNull(Message::getAction)
                .set(Message::getAction, null));
    }

    /** 卡片内容（标题 + 说明 + 按钮） */
    private record Card(String title, String desc, String action) {
    }

    /** 买家视角文案（第一人称「我」） */
    private Card forBuyer(Stage stage) {
        return switch (stage) {
            case CREATED -> new Card("我已下单，待付款", "请在 30 分钟内完成支付，超时订单将自动取消", "PAY");
            case PAID -> new Card("我已付款，等待卖家发货", "卖家确认发货后，你会收到「已发货」提醒", null);
            case DELIVERED -> new Card("卖家已发货，等待你确认收货", "收到商品后请点「确认收货」，交易才算完成", "RECEIVE");
            case FINISHED -> new Card("交易成功", "别忘了评价对方，双方信用分已 +1", null);
            case REFUNDED -> new Card("订单已退款", "款项已全额退回你的余额，商品已重新上架", null);
            case CANCELLED -> new Card("订单已取消", "商品已重新上架，可被其他人购买", null);
        };
    }

    /** 卖家视角文案（第二人称「你」） */
    private Card forSeller(Stage stage) {
        return switch (stage) {
            case CREATED -> new Card("买家已拍下，待付款", "等待买家支付后，你会收到「已付款，待发货」提醒", null);
            case PAID -> new Card("买家已付款，等待你发货", "请与买家约定时间地点，交付后点「确认发货」", "DELIVER");
            case DELIVERED -> new Card("你已发货，等待买家确认收货", "买家确认收货后，货款会自动结算到你的余额", null);
            case FINISHED -> new Card("买家已确认收货，交易成功", "货款已结算到你的余额，别忘了评价对方", null);
            case REFUNDED -> new Card("订单已退款", "款项已全额退回买家余额，商品已重新上架", null);
            case CANCELLED -> new Card("订单已取消", "商品已重新上架，可被其他人购买", null);
        };
    }

    private void insertAndPush(Order order, Card card, Long toId, Long fromId) {
        Message msg = new Message();
        msg.setType(TYPE_ORDER_CARD);
        msg.setProductId(order.getProductId());
        msg.setOrderId(order.getId());
        msg.setFromUserId(fromId);        // 记为对方，保证会话历史能查到
        msg.setToUserId(toId);
        msg.setContent(card.title() + "\n" + card.desc());
        msg.setAction(card.action());
        msg.setIsRead(0);
        msg.setParentId(0L);
        msg.setDeleted(0);
        msg.setCreateTime(LocalDateTime.now());
        msg.setUpdateTime(LocalDateTime.now());
        messageMapper.insert(msg);

        MessageVO vo = new MessageVO();
        BeanUtils.copyProperties(msg, vo);
        vo.setProductTitle(order.getProductTitle());
        if (order.getProductTitle() == null && order.getProductId() != null) {
            Product p = productService.getById(order.getProductId());
            vo.setProductTitle(p == null ? null : p.getTitle());
        }
        chatPushService.pushMessage(vo);
    }
}
