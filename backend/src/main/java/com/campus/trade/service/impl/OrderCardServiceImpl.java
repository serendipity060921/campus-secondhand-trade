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
 * 订单系统卡片消息实现（v0.21）。
 *
 * <p>为什么复用 `message` 表而不是新建"订单通知表"：
 * 未读数、会话列表、WebSocket 推送、已读回执这些能力全都在消息模块里现成可用，
 * 新表意味着这些都要再实现一遍。代价只是多两列（order_id / action），
 * 而 `type=3` 足以让前端把卡片与普通私信区分开。</p>
 *
 * <p>失败处理：卡片发送失败**不能影响订单主流程**（钱已经扣了，不能因为发消息失败而回滚），
 * 所以整段用 try/catch 兜住，只记日志。</p>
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
            String text = textOf(stage);
            String action = actionOf(stage);
            for (Long to : receiversOf(stage, order, actorId)) {
                insertAndPush(order, stage, text, action, actorId, to);
            }
        } catch (Exception e) {
            // 卡片发不出去不影响交易，对方仍可在订单列表看到状态
            log.warn("[订单卡片失败] orderId={} stage={} 原因={}", order.getId(), stage, e.getMessage());
        }
    }

    /** 卡片正文：第一行是标题，其余行是说明（前端按行拆开渲染） */
    private String textOf(Stage stage) {
        return switch (stage) {
            case CREATED -> "买家已拍下，待付款\n等待买家支付后，你会收到「已付款，待发货」提醒";
            case PAID -> "买家已付款，等待你发货\n请与买家约定时间地点，交付后点「确认发货」";
            case DELIVERED -> "卖家已发货，等待你确认收货\n收到商品后请点「确认收货」，交易才算完成";
            case FINISHED -> "买家已确认收货，交易成功\n双方信用分 +1，别忘了互相评价";
            case REFUNDED -> "订单已退款\n款项已全额退回买家余额，商品已重新上架";
            case CANCELLED -> "订单已取消\n商品已重新上架，可被其他人购买";
        };
    }

    /** 只有"需要某一方动手"的阶段才给按钮，纯通知阶段不给 */
    private String actionOf(Stage stage) {
        return switch (stage) {
            case PAID -> "DELIVER";     // 卖家：去发货
            case DELIVERED -> "RECEIVE"; // 买家：去收货
            default -> null;
        };
    }

    /** 收件人：CREATED/PAID 只发给卖家；DELIVERED 只发给买家；其余双方都发 */
    private List<Long> receiversOf(Stage stage, Order order, Long actorId) {
        List<Long> list = new ArrayList<>();
        switch (stage) {
            case CREATED, PAID -> {
                if (order.getSellerId() != null) {
                    list.add(order.getSellerId());
                }
            }
            case DELIVERED -> {
                if (order.getBuyerId() != null) {
                    list.add(order.getBuyerId());
                }
            }
            default -> {
                if (order.getBuyerId() != null) {
                    list.add(order.getBuyerId());
                }
                if (order.getSellerId() != null) {
                    list.add(order.getSellerId());
                }
            }
        }
        // 触发者自己不必再收一条"我做过的操作"（避免自己给自己发通知）
        list.removeIf(id -> id.equals(actorId));
        return list;
    }

    private void insertAndPush(Order order, Stage stage, String text, String action, Long fromId, Long toId) {
        Message msg = new Message();
        msg.setType(TYPE_ORDER_CARD);
        msg.setProductId(order.getProductId());
        msg.setOrderId(order.getId());
        msg.setFromUserId(fromId == null ? toId : fromId);
        msg.setToUserId(toId);
        msg.setContent(text);
        msg.setAction(action);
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
