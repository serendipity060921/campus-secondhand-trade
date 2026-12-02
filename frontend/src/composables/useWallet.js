import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/store/user'
import { getWallet, rechargeWallet, newRequestId } from '@/api/payment'

/**
 * 模拟支付余额（顶栏显示 + 点击充值）
 *
 * 背景：加支付环节后，用户需要随时知道"我还有多少钱"，否则点了支付才发现不足。
 * 这里做成 composable，顶栏与订单页共用同一套接口与文案。
 *
 * 注意：**模拟支付，非真实资金**。
 */
// ★ 模块级状态：顶栏与订单详情页共享同一份余额，
//   否则支付后顶栏不会刷新（每处 useWallet() 都会各建一份 ref）。
const balance = ref(null)
const loading = ref(false)

export function useWallet() {
  const userStore = useUserStore()

  const balanceText = computed(() => {
    if (balance.value === null || balance.value === undefined) return '--'
    return Number(balance.value).toFixed(2)
  })

  async function load() {
    if (!userStore.isLogin) return
    loading.value = true
    try {
      const res = await getWallet()
      balance.value = res?.data?.balance ?? null
    } catch (e) {
      balance.value = null
    } finally {
      loading.value = false
    }
  }

  /** 模拟充值：输入 1~1000 元，幂等键每次生成一次 */
  async function recharge() {
    try {
      const { value } = await ElMessageBox.prompt(
        '请输入充值金额（1~1000 元，模拟充值，非真实资金）',
        '模拟充值',
        {
          confirmButtonText: '确认充值',
          cancelButtonText: '取消',
          inputPattern: /^\d+(\.\d{1,2})?$/,
          inputErrorMessage: '请输入正确的金额'
        }
      )
      const res = await rechargeWallet({ amount: Number(value), requestId: newRequestId() })
      balance.value = res?.data?.balance ?? balance.value
      ElMessage.success(res?.message || '充值成功（模拟）')
    } catch (e) {
      /* 用户取消或校验失败 */
    }
  }

  onMounted(load)

  return { balance, balanceText, loading, load, recharge }
}
