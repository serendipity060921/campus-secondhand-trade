<script setup>
/**
 * 订单列表页（v0.08）
 *
 * 一个组件两种角色，由路由 props 决定：
 *   /orders/bought  role="buy"   我买到的
 *   /orders/sold    role="sell"  我卖出的
 *
 * 功能：按状态筛选、分页、查看详情、快速完成/取消（仅"待交易"可操作）。
 */
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { actionsFor } from '@/utils/orderActions'
import { payOrder, refundOrder, newRequestId } from '@/api/payment'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getBuyOrders, getSellOrders, updateOrderStatus } from '@/api/order'
import { demoImage, resolveImageUrl } from '@/utils/product'
import StateError from '@/components/states/StateError.vue'

const props = defineProps({
  role: { type: String, default: 'buy' } // buy | sell
})

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const loadError = ref(false)
const orders = ref([])

const total = ref(0)
const activeStatus = ref('all')

const query = reactive({ page: 1, size: 10 })

// v0.20：状态 0 的语义是"待付款"，并补上 1 待发货 / 2 待收货 / 5 已退款
// —— 原来只有 4 个标签，卖家家想筛"待发货"只能靠翻页，学生实测时以为"订单没显示"
const statusTabs = [
  { name: 'all', label: '全部' },
  { name: '0', label: '待付款' },
  { name: '1', label: '待发货' },
  { name: '2', label: '待收货' },
  { name: '3', label: '已完成' },
  { name: '4', label: '已取消' },
  { name: '5', label: '已退款' }
]

const pageTitle = computed(() => (props.role === 'buy' ? '我买到的' : '我卖出的'))
const counterpartLabel = computed(() => (props.role === 'buy' ? '卖家' : '买家'))

function imageOf(item) {
  return item.productImage ? resolveImageUrl(item.productImage) : demoImage()
}

function statusTagType(status) {
  if (status === 0) return 'warning'
  if (status === 3) return 'success'
  if (status === 4) return 'info'
  return 'info'
}

async function load() {
  loading.value = true
  loadError.value = false
  try {
    const params = {
      page: query.page,
      size: query.size,
      status: activeStatus.value === 'all' ? undefined : Number(activeStatus.value)
    }
    const res = props.role === 'buy' ? await getBuyOrders(params) : await getSellOrders(params)
    orders.value = res.data.records || []
    total.value = res.data.total || 0
  } catch (e) {
    orders.value = []
    total.value = 0
    loadError.value = true
    } finally {
    loading.value = false
  }
}

/**
 * 列表里每行应该显示哪些动作。
 *
 * v0.19：列表页原先硬编码「完成 / 取消」，而 0→3 的一步完成已被移除 →
 * 卖家在"待交易"点「完成」必然被后端拒绝（6005）。这里改为按状态×角色推导：
 *   0 待交易 → 卖家：标记可交付；双方：取消
 *   1 待交付 → 卖家：确认已交付
 *   2 待收货 → 买家：确认收货
 */
function rowActions(row) {
  // ★ 唯一来源：utils/orderActions.js（与详情页同一份规则）
  return actionsFor({ status: row.status, isSeller: props.role === 'sell' })
}

async function handleStatusChange(item, status) {
  const act = actionsFor({ status: item.status, isSeller: props.role === 'sell' })
    .find((a) => a.to === status)
  const title = act?.confirmTitle || '确认操作'
  const text = act?.confirmText || '确定执行该操作吗？'
  try {
    await ElMessageBox.confirm(text, title, { type: 'warning' })
  } catch (e) {
    return
  }
  try {
    let res
    if (act?.kind === 'pay') {
      res = await payOrder({ orderId: item.id, requestId: newRequestId() })
    } else if (act?.kind === 'refund') {
      res = await refundOrder({ orderId: item.id })
    } else {
      res = await updateOrderStatus({ orderId: item.id, status })
    }
    ElMessage.success(res.message || '操作成功')
    load()
  } catch (e) {
    /* 错误提示由拦截器统一处理 */
  }
}

function handleTabChange() {
  query.page = 1
  load()
}

function handlePageChange(page) {
  query.page = page
  load()
}

// 切换"我买到的 / 我卖出的"时重新加载
watch(
  () => props.role,
  () => {
    activeStatus.value = 'all'
    query.page = 1
    load()
  }
)

// 从别的页面带着 ?status= 进来时按状态筛选
onMounted(() => {
  if (route.query.status !== undefined) {
    activeStatus.value = String(route.query.status)
  }
  load()
})
</script>

<template>
  <div>
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <h1 class="card-title">{{ pageTitle }}</h1>
          <el-button-group>
            <el-button
              size="small"
              :type="props.role === 'buy' ? 'primary' : 'default'"
              @click="router.push('/orders/bought')"
            >
              我买到的
            </el-button>
            <el-button
              size="small"
              :type="props.role === 'sell' ? 'primary' : 'default'"
              @click="router.push('/orders/sold')"
            >
              我卖出的
            </el-button>
          </el-button-group>
        </div>
      </template>

      <el-tabs v-model="activeStatus" @tab-change="handleTabChange">
        <el-tab-pane v-for="tab in statusTabs" :key="tab.name" :label="tab.label" :name="tab.name" />
      </el-tabs>

      <StateError
        v-if="loadError && !loading"
        title="加载失败，请稍后重试"
        detail="网络可能不稳定，或服务正在重启"
        retry-text="重新加载"
        @retry="load"
      />
      <el-table v-else v-loading="loading" :data="orders" border stripe>
        <el-table-column label="商品" min-width="250">
          <template #default="{ row }">
            <div class="product-cell">
              <img class="table-img" :src="imageOf(row)" :alt="row.productTitle || '商品图片'" />
              <div class="product-info">
                <el-link type="primary" :underline="false" @click="router.push(`/product/${row.productId}`)">
                  {{ row.productTitle }}
                </el-link>
                <div class="order-no">订单号：{{ row.orderNo }}</div>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="金额" width="110">
          <template #default="{ row }">
            <span class="price">￥{{ Number(row.amount).toFixed(2) }}</span>
          </template>
        </el-table-column>

        <el-table-column :label="counterpartLabel" width="130" prop="counterpartNickname" />

        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)" size="small">{{ row.statusLabel }}</el-tag>
          </template>
        </el-table-column>

        <el-table-column label="下单时间" width="165" prop="createTime" />

        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="router.push(`/orders/${row.id}`)">详情</el-button>
            <el-button
              v-if="row.status === 3"
              size="small"
              type="primary"
              plain
              @click="router.push(`/orders/${row.id}`)"
            >
              去评价
            </el-button>
            <el-button
              v-for="act in rowActions(row)"
              :key="act.to"
              size="small"
              :type="act.type"
              @click="handleStatusChange(row, act.to)"
            >
              {{ act.label }}
            </el-button>
          </template>
        </el-table-column>

        <template #empty>
          <el-empty :description="props.role === 'buy' ? '还没有买过东西，去首页看看～' : '还没有卖出记录，先发布一件闲置吧～'" />
        </template>
      </el-table>

      <div v-if="total > query.size" class="pagination">
        <el-pagination
          background
          layout="total, prev, pager, next"
          :total="total"
          :current-page="query.page"
          :page-size="query.size"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

  </div>
</template>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

/* 订单表：纸面语言 —— 表头不填灰底、行间用 0.5px 墨线，去掉"后台表格"的厚重感。
   端到端只依赖商品标题与状态文案，因此这里可以自由调整视觉。 */
:deep(.el-table) {
  --el-table-border-color: var(--ct-border);
  --el-table-header-bg-color: var(--ct-bg-surface);
  --el-table-header-text-color: var(--ct-text-muted);
  --el-table-row-hover-bg-color: var(--ct-bg-subtle);
  font-size: var(--ct-text-base);
}

:deep(.el-table th.el-table__cell) {
  font-weight: var(--ct-weight-medium);
  border-bottom: var(--ct-hairline) solid var(--ct-border);
}

:deep(.el-table td.el-table__cell) {
  border-bottom: var(--ct-hairline) solid var(--ct-border);
}

:deep(.el-table__inner-wrapper::before) {
  display: none;                     /* 去掉表格底部的整条横线 */
}

.product-cell {
  display: flex;
  align-items: center;
  gap: var(--ct-space-3);
}

.table-img {
  width: 56px;
  height: 56px;
  border-radius: var(--ct-radius-sm);
  object-fit: cover;
  background: var(--ct-bg-subtle);
  flex-shrink: 0;
}

.product-info {
  min-width: 0;
}

/* 订单号用等宽字体：与目录里的索书号同一套"可检索编号"语言 */
.order-no {
  font-family: var(--ct-font-mono);
  font-size: var(--ct-text-xs);
  color: var(--ct-text-muted);
  margin-top: var(--ct-space-1);
  letter-spacing: 0.02em;
}

/* 金额用等宽数字：列表滚动时宽度不跳动 */
.price {
  color: var(--ct-price);
  font-weight: var(--ct-weight-semibold);
  font-variant-numeric: tabular-nums;
}

.pagination {
  margin-top: var(--ct-space-4);
  display: flex;
  justify-content: flex-end;
}

/* 卡片头里的页级主标题（原为 <b>，现为 h1）：保持与原先一致的视觉重量 */
.card-title {
  margin: 0;
  font-size: var(--ct-text-md);
  font-weight: var(--ct-weight-semibold);
}
</style>