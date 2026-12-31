# DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-03

## 工程可靠性整改方案与 Owner 授权裁定包

- **前置基线：** `DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-02`（ZIP `129,694 B`，SHA-256 `e29c939cd53cfae72fe01a1d7109aadbde58bd28096e43565d8c1ef0b1f5192c`，45 成员）
- **基线代码身份：** `master @ e0171d8d45b189ed1034cab2a69570ecee786b44`，版本字符串 `0.35.8`，历史 tag `v0.35.8 → 6be35dc0552ed5daf01a59b7eec2023b00fc3d7f`
- **执行方：** 开发；**任务批准方：** Owner；**独立审查方：** GPT
- **任务性质：** 只读调查、整改设计、依赖分析、测试方案与授权申请
- **当前授权级别：** 不授权生产代码修改、不授权功能启用、不授权生产部署

> **核心原则：** 先证明问题，再设计修复；先明确权限，再允许执行；先保全历史证据，再讨论修复；先建立可信基线，再讨论封板。
>
> **本包结论 `ROUND04-03-DELIVERY: PASS` 仅表示本轮「只读调查 + 设计 + 授权申请包」交付完整且内部一致；不代表任何生产修复已实施、不代表 Phase 2 / S1.5.1 / G2 整体 PASS，也不构成任何 AUTH 编号的实施授权。**

## 文档索引

| 文件 | 内容 |
| --- | --- |
| `D01_EXECUTIVE_SUMMARY.md` | 执行摘要、14 项最终验收标准逐项判定、Owner 决策入口 |
| `D02_BASELINE_IDENTITY_AND_EVIDENCE_FREEZE.md` | 输入基线登记、四范围隔离、关键文件与数据指纹 |
| `D03_AUDIT_CHAIN_ROOT_CAUSE_INVESTIGATION.md` | WP01：D-13 第 104 行断点只读调查与证据矩阵 |
| `D04_TEST_DATA_ISOLATION_DESIGN.md` | WP02：D-12 路径优先级、隔离根与启动前硬检查 |
| `D05_L4_PURGE_AUTHORIZATION_DESIGN.md` | WP03：D-06 六维授权、状态机、时序与拆分决策 |
| `D06_COMFYUI_SIX_SECURITY_FIX_DESIGN.md` | WP04：D-07 C-01～C-06 逐项最小修复设计 |
| `D07_PRODUCTION_AUTH_CONFIGURATION_DESIGN.md` | WP05：D-08 正式认证配置切换与 14 项门禁复测 |
| `D08_STARTUP_SINGLE_INSTANCE_FIX_DESIGN.md` | WP06：D-01 服务身份检测与启动场景矩阵 |
| `D09_TEST_ENVIRONMENT_AND_GATE_IDENTITY.md` | WP07：D-03 门禁身份头与 D-02 解释器 ABI 规范 |
| `D10_STABILITY_SAMPLER_AND_SOAK_TEST_DESIGN.md` | WP08：D-04/D-05/D-11 采样器与 3×8h 独立周期 |
| `D11_DEPENDENCY_AND_IMPLEMENTATION_SEQUENCE.md` | WP09：强制依赖、并行组与实施分组 |
| `D12_OWNER_AUTHORIZATION_MATRIX.md` | AUTH-01～AUTH-08 授权矩阵与逐项裁定表 |
| `D13_REGRESSION_AND_ACCEPTANCE_MATRIX.md` | 各方案回归影响、验收判据与本轮验证边界 |
| `D14_ROLLBACK_AND_FAILURE_RECOVERY_PLAN.md` | 逐方案回滚点、失败恢复与证据保全 |
| `D15_RISK_AND_OPEN_ISSUES.md` | 风险、开放问题、NOT_VERIFIABLE / NOT_EXECUTED 清单 |
| `D16_CROSS_DOCUMENT_CONSISTENCY_AUDIT.md` | 跨文档编号、状态、哈希与授权边界一致性核验 |

## 辅助目录

- `evidence/wp00/`、`evidence/wp01/`：本轮只读调查脚本与原始机器证据；`evidence/wp01/audit.jsonl.readonly-snapshot` 为 0444 只读快照。
- `evidence/INDEX.json`：证据索引与逐文件 SHA-256。
- `diagrams/`：D-13 断点图、WP03 授权时序图、WP09 依赖图。
- `test-design/`：WP01～WP04、WP06、WP08 的测试/验收用例。
- `MANIFEST`、`SHA256SUMS`：严格 DAG 身份链（详见 `D16`）。
- `PACKAGE.zip`、`PACKAGE.zip.sha256`、`EXTERNAL-PACKAGE-IDENTITY.json`：外层包与**仅外部记录**的 ZIP 整包 SHA-256，避免自引用环路。

## 状态口径

所有结论使用法定状态：`PASS`、`PARTIAL`、`FAIL`、`BLOCKED`、`NOT_VERIFIABLE`、`NOT_EXECUTED`。`设计完成` 仅表示文档与用例已写出，不等价于 `PASS`；`NOT_EXECUTED` 不因本轮交付而改变。

## 停止条件

交付后立即停止。未经 Owner 对相应 AUTH 编号单独书面批准，不得开始 FP-01～FP-08 代码修改、L4 授权模型落地、ComfyUI 修复、正式认证切换、生产部署、3×8h 长稳执行、ComfyUI 真实调用、L4 真实执行链路、G2/P1/Phase 3 实施。

提交 GPT 独立技术复审，由 GPT 逐项回答：方案技术是否正确、是否充分、有无授权越界、有无遗漏依赖、测试能否证明修复目标、是否允许提交 Owner 裁定；最终由 Owner 逐项决定每个 AUTH 编号。
