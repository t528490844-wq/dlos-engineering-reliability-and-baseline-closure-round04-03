# D02 · 输入基线身份、证据冻结与四范围隔离

## 1. ROUND04-02 输入基线登记

| 项 | 实测值 |
| --- | --- |
| 入口来源 | 本地交付包（Owner 在工作区提供；本轮不重新部署、不修改原包） |
| 目录 | `C:\Users\SHAONVDEMENG\Desktop\DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-02` |
| 归档 | `04-archive\DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-02.zip` |
| ZIP 大小 / SHA-256 | `129,694 B` / `e29c939cd53cfae72fe01a1d7109aadbde58bd28096e43565d8c1ef0b1f5192c` |
| ZIP 成员 / 目录项 | 45 / 0 |
| 交付报告 / 校验文件 | 12 份正文 + `MANIFEST.json` + `SHA256SUMS.txt`（14 项）；`evidence/` 32 项 |
| `test-copy/` | 本地独立克隆，不进 ZIP |

机器登记：`evidence/wp00/round04-02-input-registry.json`（`schema: dlos.round04-03.input-baseline-registry.v1`，采集 `2026-12-31T14:18:33.048709+00:00`）。

## 2. 代码身份与 tag 关系

- 当前分支 `master`，HEAD `e0171d8d45b189ed1034cab2a69570ecee786b44`，版本字符串 `0.35.8`。
- 历史 tag `v0.35.8 → 6be35dc0552ed5daf01a59b7eec2023b00fc3d7f`，**不得替代 HEAD**。
- 登记时 `tracked_count=709`，`untracked_count=5172`，`tracked_diff_bytes=0`，`staged_diff_bytes=0`。
- 23 个关键生产/测试/配置文件的源字节 SHA-256 与 HEAD blob SHA-256 已逐件登记于 WP00 JSON；其中工作树与 HEAD blob 差异来自 Windows `core.autocrlf=true`（CRLF vs LF），已按规范化口径区分，不混称逐字节相同。
- 3 个 `.uishot` 脚本（`gate_on_verify.py`、`l4_probe.py`、`leak_soak.py`）与北极星文档为 untracked，源 SHA 单独登记，`head_blob_sha256: null`。

## 3. 运行环境与依赖 ABI

- 有效解释器：`C:\Users\SHAONVDEMENG\.workbuddy-ai\binaries\python\versions\3.13.12\python.exe`，`sys.version=3.13.14`，`cache_tag=cpython-313`。
- 依赖目录 `E:\0\pydeps`：只读冒烟实测 `numpy 2.5.5`、`cv2 5.1.0` 导入成功；`psutil` 与 `websocket` 不在该目录（WP00 未把该目录注入 `sys.path` 时四者均报 `ModuleNotFoundError`，如实保留该原始记录）。
- Python 3.12 运行 `jarvis/security/deps.py ensure_deps()` 因 cp313 扩展 ABI 不匹配致 27/29 导入失败；ROUND04-02 保留 `full-regression-run1.log` / `run2.log` 失败证据，run3 用 3.13.14 得 29/29 PASS。此为测试环境解释器选择问题，非生产代码缺陷（D-02）。

## 4. 原始审计与数据状态（只读登记）

`E:\Jarvis\data` 共 13 个文件已记录字节、mtime、SHA-256，详见 WP00 JSON `original_audit_and_data_state`：

- `audit.jsonl`：`94,507 B`，mtime `2026-12-31T21:37:37.056813`，SHA `8f196894d07862eeffced9ba7fb669e0759a1bc90710210b0000f4d34e49a970`。
- `audit.key`：`300 B`，SHA `f8114254f9aa4249c2520acdde1797a24f81c90d506ceafec5eb9d3a31bd89e3`。
- 其余 `auth.jsonl`、`idempotency.db*`、`identity.json`、`identity.key`、`lessons.db`、`memory.db`、`tasks.db*` 逐件登记。

**本轮未重写、未删除、未重签其中任何文件；未修改 `audit.key`、凭证库或既有测试日志。**

## 5. 历史失败、异常与未执行证据保护

ROUND04-02 的原始异常证据 `full-regression-run1.log`（`1a5ab6b6…`）、`run2.log`（`b8dea203…`）、`formal-gate-run1.log`（`e400271b…`）、`run2-startup-test.json`（`51ff0783…`）、`r402-short-leak.jsonl`（`f6e68b2c…`）、`l4-probe.log`（`aec3270e…`）均只读引用并保留 SHA。现有 `NOT_VERIFIABLE`（D-05/D-09/D-11/D-13 触发源）与 `NOT_EXECUTED`（D-04、E3/E4、3×8h）状态原样继承，不改写。

## 6. 四范围隔离

| 范围 | 路径/身份 | 本轮权限 |
| --- | --- | --- |
| A Owner 基线 | `master @ e0171d8`（`0.35.8`，tag `v0.35.8 → 6be35dc`） | 只读事实源 |
| B 开发活跃工作区 | `C:\Users\SHAONVDEMENG\Desktop\Jarvis` | 只读；不得被 GLM/研究执行方扫描或修改 |
| C 独立工作目录 | `C:\Users\SHAONVDEMENG\Desktop\DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-03` | 唯一写入区 |
| D 历史交付归档 | ROUND04-02 及 `Jarvis/deliver/**` | 只读，不改版、不删除 |

**判定：`PASS`**（基线登记与四范围保护完成；终检结果见 `D16`）。
