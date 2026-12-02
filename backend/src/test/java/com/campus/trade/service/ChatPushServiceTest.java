package com.campus.trade.service;

import com.campus.trade.mapper.MessageModuleMapper;
import com.campus.trade.vo.MessageVO;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.campus.trade.websocket.ChatSessionRegistry;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;

import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatCode;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/**
 * 实时推送服务（v0.21 补测）。
 *
 * <p>此前这个类覆盖率只有 2.9% —— 因为它的职责几乎全是"调 registry + 序列化"，
 * 看起来没什么可测。但它恰恰是**用户体验的关键路径**：
 * 推送目标算错 = 消息发给不相干的人；推送异常没兜住 = 一次网络抖动让接口 500。</p>
 */
class ChatPushServiceTest {

    private static final Long USER_A = 7L;
    private static final Long USER_B = 1L;

    private ChatSessionRegistry registry;
    private MessageModuleMapper messageModuleMapper;
    private ChatPushService service;

    @BeforeEach
    void setUp() {
        registry = mock(ChatSessionRegistry.class);
        messageModuleMapper = mock(MessageModuleMapper.class);
        service = new ChatPushService(registry, messageModuleMapper, new ObjectMapper());
    }

    private MessageVO message() {
        MessageVO vo = new MessageVO();
        vo.setId(100L);
        vo.setFromUserId(USER_A);
        vo.setToUserId(USER_B);
        vo.setContent("你好");
        return vo;
    }

    @Nested
    @DisplayName("一、消息推送目标")
    class PushMessage {

        @Test
        @DisplayName("★ 同时推给接收方与发送方（发送方的其它标签页要能同步看到）")
        void pushesToBothSides() {
            when(registry.sendToUser(anyLong(), anyString())).thenReturn(1);

            int sent = service.pushMessage(message());

            verify(registry).sendToUser(eq(USER_B), anyString());
            verify(registry).sendToUser(eq(USER_A), anyString());
            assertThat(sent).isEqualTo(2);
        }

        @Test
        @DisplayName("★ 序列化/推送异常不外抛（消息已入库，前端可拉历史，不能因此 500）")
        void pushFailureIsSwallowed() {
            when(registry.sendToUser(anyLong(), anyString())).thenThrow(new RuntimeException("连接已关闭"));

            assertThatCode(() -> service.pushMessage(message())).doesNotThrowAnyException();
        }
    }

    @Nested
    @DisplayName("二、已读回执与在线状态")
    class ReadAndOnline {

        @Test
        @DisplayName("已读回执推给对端（告诉对方「我读了」）")
        void pushReadGoesToPeer() {
            when(registry.sendToUser(anyLong(), anyString())).thenReturn(1);

            service.pushRead(USER_A, USER_B);

            verify(registry).sendToUser(eq(USER_B), anyString());
        }

        @Test
        @DisplayName("★ 上下线通知推给「聊过天的人」，而不是全体用户")
        void pushOnlineGoesToPeers() {
            com.campus.trade.vo.ConversationVO conv = new com.campus.trade.vo.ConversationVO();
            conv.setPeerId(USER_B);
            when(messageModuleMapper.selectConversationList(anyLong())).thenReturn(java.util.List.of(conv));
            when(registry.sendToUsers(any(), anyString())).thenReturn(1);

            service.pushOnline(USER_A, true);

            verify(registry).sendToUsers(eq(Set.of(USER_B)), anyString());
        }

        @Test
        @DisplayName("没有任何联系人时不推、不报错")
        void noPeersNoPush() {
            when(messageModuleMapper.selectConversationList(anyLong())).thenReturn(java.util.List.of());

            service.pushOnline(USER_A, false);

            verify(registry, never()).sendToUsers(any(), anyString());
        }
    }
}
