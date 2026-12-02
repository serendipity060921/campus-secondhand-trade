/**
 * 调试开关（v0.21）
 *
 * 用途：排查"Win+D 回到桌面后浏览器又弹回来"这类问题。
 * 本站特有的后台活动有三种：WebSocket 长连接、15 秒轮询、页面内通知。
 * URL 加 `?nosync=1` 可一次性全关，用来二分判断问题是否由它们引起。
 *
 * 用法：http://127.0.0.1:8092/?nosync=1
 * 注意：仅用于排查，正常访问不要带这个参数。
 */
export function noSync() {
  try {
    return new URLSearchParams(window.location.search).has('nosync')
  } catch (e) {
    return false
  }
}
