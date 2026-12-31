# D06 · WP04：D-07 ComfyUI 六项安全问题整改设计

**优先级 P0，启用前置安全阻断；`comfyui_enabled=false` 本轮不得改变；真实 HTTP/节点执行/生成工作流保持未授权。逐项用例见 `test-design/WP04-COMFYUI-SIX-FIX-CASES.md`。代码文件：`jarvis/core/comfy.py`（源 SHA `b64f565e4928ffcf95f53991130bd07d56697294cb3b606e94c8d3e93dac5796`）。**

## 逐项收敛表

| 项 | 根因与代码位置 | 最小修改面 | 方案要点 | 启用前置 |
| --- | --- | --- | --- | --- |
| **C-01** Endpoint 回环校验 | `jarvis/core/comfy.py:94-96` `startswith("http://127.0.0.1")` 等前缀判断 | `comfy.py` endpoint 解析函数 + 配置校验 | `urllib.parse` 规范解析；仅批准字面 `127.0.0.1`、`localhost`、`[::1]`；拒绝伪回环、用户信息、非法 scheme、非批准重定向目标；端口白名单/范围校验 | C-01 正负向/边界全 PASS |
| **C-02** 显存资源准入 | `comfy.py:250,260,338,347-352` `free_vram_mb is not None` 才调用 `admit_resources()` | `submit()` 准入分支 | 缺失/None/采样失败/过期数据一律 **fail-closed 拒绝**；负值、非数字、NaN 拒绝；审计记录采样时间与来源 | C-02 全 PASS |
| **C-03** L4 授权上下文 | `comfy.py:23,180,188,199,337,343` 裸布尔 `l4_scope_ok` | `authorize()` / `submit()` 参数类型与验证调用 | 禁止裸布尔；改为经 WP03 裁定的授权凭证对象，绑定 `workflow_id`、`action`、`target`、`exp`、`subject`、消费状态；与 `AUTH-04A` 一致 | WP03 AUTH-04A 裁定 + C-03 全 PASS |
| **C-04** Risk 白名单 | `comfy.py:50,114,131,144,151,189,195,197-198,210-211,216` `risk` 无枚举校验 | 工作流注册/加载与 `authorize()` | 显式允许枚举；非法值拒绝注册；未知风险不得降级为低风险；审计保留判定依据 | C-04 全 PASS |
| **C-05** 输出路径安全 | `comfy.py:73,118,134,169-170,275,331` `output_dir` 未做 resolve 后边界与重解析点检查 | 输出根解析、写入点安全校验 | 受控输出根；`Path.resolve()` 后边界检查；覆盖绝对路径、`..`、符号链接、Windows 重解析点、目录替换；**写入点二次校验**以缓解 TOCTOU | C-05 全 PASS（含 TOCTOU 用例） |
| **C-06** `allow_custom_nodes` 授权贯通 | `comfy.py:74,181,187,202,332` 参数未从配置/提交/授权/审计贯通 | 配置解析、提交接口、授权检查、审计记录四处 | 未授权自定义节点拒绝；客户端不得覆盖配置；获得授权 ≠ 自动执行；审计可追溯 workflow 与节点授权上下文；`comfyui_enabled=false` 时一律不执行 | C-06 全 PASS + AUTH-04C 未授予前不接真实执行 |

## 逐项交付要求（禁止合并验收）

每项均须独立输出：根因与代码位置、最小修改文件清单、方案说明、正向测试、负向测试、边界条件测试、回归影响、回滚方案、独立验证方法、启用前置条件。禁止以「ComfyUI 总测试通过」替代 C-01～C-06 逐项验收。

## 回归影响与回滚

- 回归影响范围：工作流注册/加载、授权检查、`submit()`、资源准入、输出写入、审计记录；全量回归 29/29 须保持 PASS；`[reserve] comfyui_enabled=false` 与 `_truthy` fail-closed 行为不得改变。
- 回滚：以 `comfy.py` 基线 SHA 为恢复点逐项回退；C-03 若已依赖 AUTH-04A 模型，回滚须同步撤销对应授权调用，避免裸布尔回潮。

## Owner 裁定请求（AUTH-05）

请分别裁定是否批准 C-01～C-06 的**代码修复**（六项可分别批准/暂缓/禁止）；真实 ComfyUI HTTP 调用、节点执行与生成工作流始终**另行审批**，不包含在 AUTH-05 内。C-03 依赖 AUTH-04A。

**当前判定：六项设计 `PASS`；代码修复与真实执行 `BLOCKED` / `NOT_EXECUTED`；`comfyui_enabled=false` 保持。**
