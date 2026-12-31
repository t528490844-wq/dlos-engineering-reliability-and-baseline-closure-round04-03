# D13 · 回归影响与验收矩阵

## 1. 回归影响分级

| 方案 | 影响面 | 回归测试（须在对应 AUTH 批准后执行） | 不得回退的既有结论 |
| --- | --- | --- | --- |
| WP01 / AUTH-08 | 审计链与校验器诊断 | WP01 T-01～T-08 + F-01～F-04；正式目录哈希 0 差异 | 断点事实与原始文件只读保全 |
| WP02 / AUTH-07 | 路径根、测试隔离、启动前检查 | WP02 I-01～I-09 + 全量回归 29/29 | 生产 `config.toml` 未被修改 |
| WP03 / AUTH-04B | `sovereign.py` 授权绑定 | WP03 P-01～P-04、N-01～N-08、B-01～B-05 + L4 探针 16/16 | 令牌/墓碑/防重放/销毁约束不降低 |
| WP04 / AUTH-05 | `comfy.py` 六项安全 | WP04 C-01～C-06 逐项正负向/边界 + 全量回归 29/29 | `comfyui_enabled=false`；无真实调用 |
| WP05 / AUTH-06 | 正式配置与启动检查 | 独立正式配置下 14 项门禁 + 全量回归 29/29 | 开发配置 `config.toml:85=false` 未改 |
| WP06 / AUTH-01 | `launch.pyw` | WP06 S-01～S-10 + 全量回归 29/29 | 8765 端口、HTTP/WS 契约不变 |
| WP07 / AUTH-02 | `.uishot/gate_on_verify.py` 身份头 | 14 项门禁（新头） | 14 项断言内容与配置隔离逻辑不变 |
| WP08 / AUTH-03 | `.uishot/leak_soak.py` 采样器 | 短时对照 → 3×8h 独立周期 | 不拼接周期；不共享正式数据目录 |

## 2. 本轮实测与未执行边界

**本轮真实执行的只读验证：**
- WP00：`evidence/wp00/round04-02-input-registry.json` 生成并核对 ROUND04-02 ZIP SHA、HEAD/tag、23 关键文件、13 个 `E:\Jarvis\data` 文件 → `PASS`；
- WP01：只读快照 + 142 行链路解析 + `AuditLog.verify()` 复现 + MAC 重算 + 备份搜索 → 断点与重复追加 `PASS`（事实复现），触发源 `NOT_VERIFIABLE`；
- WP07 冒烟：Python 3.13.14 / `cpython-313`，注入 `E:\0\pydeps` 后 `numpy 2.5.5`、`cv2 5.1.0` 导入 `PASS`；
- 封版一致性检查：见 `D16` 与 `evidence/final-consistency-check.json`。

**本轮明确未执行（`NOT_EXECUTED`）：** 任何生产代码/配置修改、任何 FP-01～FP-08 实施、14 项门禁重跑、全量回归重跑、L4 真实执行、ComfyUI 真实调用、短时对照、3×8h 长稳、部署。

## 3. 验收判据（供 GPT 独立复审）

| 维度 | 判据 | 当前 |
| --- | --- | --- |
| 证据充分性 | ROUND04-02 原始输入可逐件 SHA 复算；只读快照不可变 | `PASS` |
| 方案技术正确性 | 每项含代码位置、最小修改面、正负向/边界、回滚、前置 | `PASS` |
| 授权边界 | 本轮未修改生产代码/配置/凭证库/历史审计；AUTH 拆分清晰 | `PASS` |
| 依赖完整 | 九条强制依赖无环、并行/等待组明确 | `PASS` |
| 测试可证明性 | 每项测试用例可检验对应修复目标，不以总测试掩盖逐项验收 | `PASS` |
| 实施与整体状态 | 生产修复、正式长稳、G2/P1/Phase 3 | `NOT_EXECUTED` / `BLOCKED` |

**判定：本轮方案包 `ROUND04-03-DELIVERY: PASS`；不得扩大解释为任何生产修复或阶段整体 PASS。**
