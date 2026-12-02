package com.campus.trade.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.campus.trade.entity.Wallet;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Update;

import java.math.BigDecimal;

/** 钱包 Mapper（v0.20） */
@Mapper
public interface WalletMapper extends BaseMapper<Wallet> {

    /**
     * 增加余额。
     *
     * @return 影响行数（钱包不存在时为 0）
     */
    @Update("UPDATE wallet SET balance = balance + #{amount} WHERE user_id = #{userId}")
    int increase(@Param("userId") Long userId, @Param("amount") BigDecimal amount);

    /**
     * 扣减余额 —— <b>条件更新</b>：余额不足时影响 0 行，从根本上避免扣成负数。
     *
     * @return 影响行数：1 成功，0 余额不足
     */
    @Update("UPDATE wallet SET balance = balance - #{amount} "
            + "WHERE user_id = #{userId} AND balance >= #{amount}")
    int decreaseIfEnough(@Param("userId") Long userId, @Param("amount") BigDecimal amount);
}
