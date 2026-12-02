package com.campus.trade.service;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.ValueOperations;
import org.springframework.data.redis.core.ZSetOperations;

import java.time.Duration;
import java.util.LinkedHashSet;
import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyDouble;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/**
 * 在线状态服务（v0.21 补测，此前覆盖率 2.1%）。
 *
 * <p>这个类"简单但容易错"：心跳忘了设过期 → 人走了还显示在线；
 * 批量查询写错 → 只给离线的人推送。所以按**实现真实依赖**（ZSet + Value）来断言。</p>
 */
class OnlineStatusServiceTest {

    private static final Long USER = 7L;
    private static final String ZSET = "campus:online:zset";
    private static final String FLAG = "campus:online:user:" + USER;

    private StringRedisTemplate redis;
    private ZSetOperations<String, String> zset;
    private ValueOperations<String, String> valueOps;
    private OnlineStatusService service;

    @SuppressWarnings("unchecked")
    @BeforeEach
    void setUp() {
        redis = mock(StringRedisTemplate.class);
        zset = mock(ZSetOperations.class);
        valueOps = mock(ValueOperations.class);
        when(redis.opsForZSet()).thenReturn(zset);
        when(redis.opsForValue()).thenReturn(valueOps);
        service = new OnlineStatusService(redis);
    }

    @Nested
    @DisplayName("一、心跳与下线")
    class Heartbeat {

        @Test
        @DisplayName("★ 心跳写 ZSet 分数 + 在线标记，且标记必须带 TTL（否则永远在线）")
        void heartbeatSetsExpiry() {
            service.heartbeat(USER);

            verify(zset).add(eq(ZSET), eq(String.valueOf(USER)), anyDouble());
            verify(valueOps).set(eq(FLAG), anyString(), eq(Duration.ofSeconds(OnlineStatusService.ONLINE_TTL_SECONDS)));
        }

        @Test
        @DisplayName("下线时删 ZSet 成员与标记")
        void offlineRemovesBoth() {
            service.offline(USER);

            verify(zset).remove(ZSET, String.valueOf(USER));
            verify(redis).delete(FLAG);
        }

        @Test
        @DisplayName("userId 为 null 时直接返回（不调 Redis，不抛异常）")
        void nullUserIgnored() {
            service.heartbeat(null);
            service.offline(null);

            verify(zset, never()).add(anyString(), anyString(), anyDouble());
        }

        @Test
        @DisplayName("★ Redis 抛异常时降级为「未知」，不影响聊天主流程")
        void redisFailureIsSwallowed() {
            when(zset.add(anyString(), anyString(), anyDouble())).thenThrow(new RuntimeException("redis down"));

            service.heartbeat(USER);   // 不抛异常即通过

            assertThat(service.isOnline(USER)).isFalse();
        }
    }

    @Nested
    @DisplayName("二、在线判定")
    class Query {

        @Test
        @DisplayName("★ 最近有心跳（窗口内）→ 在线")
        void onlineWhenRecentHeartbeat() {
            long now = System.currentTimeMillis() / 1000;
            when(zset.score(ZSET, String.valueOf(USER))).thenReturn((double) (now - 5));

            assertThat(service.isOnline(USER)).isTrue();
        }

        @Test
        @DisplayName("★ 心跳过期（超过 90 秒）→ 离线")
        void offlineWhenHeartbeatExpired() {
            long now = System.currentTimeMillis() / 1000;
            when(zset.score(ZSET, String.valueOf(USER))).thenReturn((double) (now - 120));

            assertThat(service.isOnline(USER)).isFalse();
        }

        @Test
        @DisplayName("没有心跳记录 → 离线")
        void offlineWhenNoScore() {
            when(zset.score(anyString(), anyString())).thenReturn(null);

            assertThat(service.isOnline(USER)).isFalse();
        }

        @Test
        @DisplayName("★ 批量查询只返回在线的那几个（用 rangeByScore 兼容 Redis 5）")
        void filterKeepsOnlyOnline() {
            when(zset.rangeByScore(eq(ZSET), anyDouble(), anyDouble()))
                    .thenReturn(new LinkedHashSet<>(Set.of("7")));

            Set<Long> result = service.filterOnline(Set.of(7L, 1L));

            assertThat(result).containsExactly(7L);
            // 关键：必须走 rangeByScore，而不是 ZMSCORE（Redis 5 不支持，会静默全离线）
            verify(zset).rangeByScore(eq(ZSET), anyDouble(), anyDouble());
        }

        @Test
        @DisplayName("空集合直接返回空，不查 Redis")
        void emptySetShortCircuits() {
            assertThat(service.filterOnline(Set.of())).isEmpty();
            verify(zset, never()).rangeByScore(anyString(), anyDouble(), anyDouble());
        }

        @Test
        @DisplayName("★ 统计人数前先清过期成员，再取基数")
        void onlineCountCleansThenCounts() {
            when(zset.zCard(ZSET)).thenReturn(3L);

            assertThat(service.onlineCount()).isEqualTo(3);

            verify(zset).removeRangeByScore(eq(ZSET), eq(0d), anyDouble());
        }

        @Test
        @DisplayName("Redis 异常时统计返回 0（不抛给调用方）")
        void onlineCountFailureReturnsZero() {
            when(zset.zCard(anyString())).thenThrow(new RuntimeException("redis down"));

            assertThat(service.onlineCount()).isZero();
        }
    }
}
