# D08 · WP06：D-01 启动器单实例修复设计

**优先级 P1，入口可靠性；默认保留 8765 固定端口与现有启动行为，除非 Owner 另行批准；不得只修改 HTML 标题掩盖根因。用例见 `test-design/WP06-SINGLE-INSTANCE-CASES.md`。**

## 1. 根因实证

`launch.pyw:24` `PORT = 8765`；`launch.pyw:48-52` `_running(port)` 通过 `urlopen(http://127.0.0.1:{port}/)` 读取前 4096 字节并判断 `"<title>Jarvis</title>" in ...`。实际唯一主舞台 `jarvis/ui/index.html:6` 为 `<title>回声 · Digital Life OS</title>`。ROUND04-02 实测运行中服务 `_running(8765)` 返回 `False`，重复启动复现 `WinError 10048`。

`jarvis/server/app.py page_for()` 将 `/`、`/index.html`、`/life`、`/life.html`、`/presence`、`/presence.html` 全部映射到 `index.html`，由 `stage.js` 切换视图；因此不存在另一个标题为 `Jarvis` 的页面。

## 2. 方案比较

| 方案 | 做法 | 评价 |
| --- | --- | --- |
| A（否决）改 `index.html` 标题为 `<title>Jarvis</title>` | 迁就错误探针 | **禁止**：以视觉/页面元数据掩盖服务身份检测根因，且改变真实页面标题 |
| B（推荐）服务身份标识检测 | 由服务端只读端点返回结构化 `service_id` / 版本身份，启动器比对身份与端口 | 不依赖页面标题；可区分 Jarvis 与占用 8765 的其他程序；不改 HTTP/WS 契约（若复用现有只读状态端点） |
| C 端口占用即视为已有实例 | 只要 8765 被占用即认为 Jarvis 已运行 | **否决**：会把其他程序误判为 Jarvis，导致用户无法启动真实服务 |

## 3. 稳定服务身份设计

- 身份字段：`service_id`（固定标识，如 `dlos-jarvis`）+ `version`（`0.35.8`）+ 可选实例标识；由服务端只读响应返回。
- 判定规则：只有「端口响应为合法 HTTP + 结构化身份匹配」才判定为「已有 Jarvis 实例」；其他情形（连接被拒、超时、非 HTTP、身份缺失/不匹配）分别归类为「无实例」或「端口冲突（非 Jarvis）」，不互相混淆。
- 窗口唤起与服务检测解耦：检测到已有 Jarvis 实例后，再走 Windows 窗口查找/唤起路径；headless 模式无窗口时仅报告服务已存在，不误报无实例。

## 4. 场景覆盖与最小修改面

最小修改文件：`launch.pyw`（检测逻辑），服务端若需新增只读身份端点则另列并须 Owner 明确批准；不得修改 WebSocket/语音/权限/审计契约，不得改 8765 端口与既有启动行为。

正向 S-01/S-02、负向 S-03～S-05、异常 S-06～S-08、契约不变 S-09～S-10 见 `test-design/WP06-SINGLE-INSTANCE-CASES.md`。

## 5. 回滚

保留 `launch.pyw` 基线：源 `13802eba9f6fd3e47b212af3e12c9e2ffa01218146c83dc9f23ded524f693307`，HEAD blob `ccd5c44ca9ad2965738fedc61ca6322f3f34e0876ad229cdd546d8bbfbabeed2`；回滚只撤销检测逻辑，不动页面标题与服务端契约。

## 6. Owner 裁定请求（AUTH-01）

请裁定是否批准启动器代码修改，以及是否允许新增/复用只读身份端点（若需）。

**当前判定：设计 `PASS`；代码修改 `NOT_EXECUTED`（等待 AUTH-01）。**
