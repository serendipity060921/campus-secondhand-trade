-- ============================================================================
-- 07-order-card.sql —— 订单系统卡片的必要列（v0.22）
--
-- 背景：v0.21/v0.22 引入"订单系统卡片消息"后，message 表需要
--   · order_id  关联订单（点击卡片跳转到订单详情）
--   · action    卡片上的按钮动作（PAY / DELIVER / RECEIVE）
--   · idx_order_id 按订单反查卡片（订单推进时要清空历史卡片的动作）
--
-- 为什么单独放一个补丁文件而不是改 01-schema.sql：
--   01 是"初始建表快照"，保持不动便于对照历史；
--   增量变更统一用编号补丁，任何新环境按顺序执行即可。
--
-- 影响：CI 一直有一条用例（订单卡片/结算/实时推送）红——因为 CI 用 01 建表，
--       缺这两列，插入卡片时 SQL 报错并被 try/catch 吞掉（只打 warn），
--       表现为"订单能创建、余额能结算，但会话里没有卡片"。
--
-- 幂等说明：MySQL 8 不支持 ADD COLUMN IF NOT EXISTS，
--          本补丁用于**新库初始化**（01 之后立即执行），不做重复执行保护。
-- ============================================================================

ALTER TABLE `message`
    ADD COLUMN `order_id` BIGINT UNSIGNED DEFAULT NULL
        COMMENT '关联订单ID（系统卡片用）' AFTER `product_id`,
    ADD COLUMN `action` VARCHAR(16) DEFAULT NULL
        COMMENT '卡片按钮动作：PAY 去支付 / DELIVER 去发货 / RECEIVE 去收货' AFTER `content`,
    ADD KEY `idx_order_id` (`order_id`);
