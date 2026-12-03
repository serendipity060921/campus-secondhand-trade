package com.campus.trade.common.cache;

import com.campus.trade.service.CacheService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/**
 * 缓存失效器（v0.22 新增测试）。
 *
 * <p>这轮修的 BUG 就出在这里：商品变更只清了"商品详情 + 商品列表"，
 * **漏了分类列表** —— 而分类列表里缓存着"各分类在售件数"，
 * 于是首页分类栏的件数与实际在售数长期不一致（学生实测：显示 11 件、实际 9 件）。</p>
 *
 * <p>这三条断言把"商品变更要清哪些缓存"固定下来，防止以后再漏。</p>
 */
class CacheEvictorTest {

    private CacheService cacheService;
    private CacheKeys keys;
    private CacheEvictor evictor;

    @BeforeEach
    void setUp() {
        cacheService = mock(CacheService.class);
        keys = mock(CacheKeys.class);
        when(keys.productDetail(5L)).thenReturn("campus:product:detail:5");
        when(keys.productListPattern()).thenReturn("campus:product:list:*");
        when(keys.categoryListPattern()).thenReturn("campus:category:list*");
        evictor = new CacheEvictor(cacheService, keys);
    }

    @Test
    @DisplayName("★ 商品变更：清商品详情 + 商品列表 + **分类列表**（件数随之更新）")
    void productChangedEvictsAllThree() {
        evictor.productChanged(5L);

        verify(cacheService).evict("campus:product:detail:5");
        verify(cacheService).evictByPattern("campus:product:list:*");
        // 关键：分类列表里存了"各分类在售件数"，不清就会一直显示旧数字
        verify(cacheService).evictByPattern("campus:category:list*");
    }

    @Test
    @DisplayName("productId 为空时跳过详情缓存，但仍清两个列表")
    void productChangedWithoutId() {
        evictor.productChanged(null);

        verify(cacheService).evict(null);
        verify(cacheService).evictByPattern("campus:product:list:*");
        verify(cacheService).evictByPattern("campus:category:list*");
    }
}
