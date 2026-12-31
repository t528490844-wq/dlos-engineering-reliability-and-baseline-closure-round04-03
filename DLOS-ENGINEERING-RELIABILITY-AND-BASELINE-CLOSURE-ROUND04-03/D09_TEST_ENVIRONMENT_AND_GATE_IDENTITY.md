# D09 · WP07：D-03 门禁身份与 D-02 解释器环境规范

**优先级 P2，证据身份可靠性；本轮优先形成规范，不擅自升级或替换生产依赖；不得修改既有 14 项门禁断言与配置隔离逻辑。**

## 1. D-03 门禁身份头规范

现状：`.uishot/gate_on_verify.py` `print_run_header()` 中 `FINAL_TAG = "v0.35.8"`，打印 `rev-parse v0.35.8^{commit}` 并标注为「代码 commit」→ 输出 `6be35dc0552ed5daf01a59b7eec2023b00fc3d7f`。而真实被测 HEAD 为 `e0171d8d45b189ed1034cab2a69570ecee786b44`。14/14 门禁断言实际在 `e0171d8` 上执行并通过，仅日志头身份标注误导。

新日志头必须明确分列：

| 字段 | 含义 | 当前基线实测 |
| --- | --- | --- |
| `actual_head` | 被测代码实际 HEAD | `e0171d8d45b189ed1034cab2a69570ecee786b44` |
| `branch` | 当前分支 | `master` |
| `version_string` | 版本字符串 | `0.35.8` |
| `tag_name` | 历史 tag 名称 | `v0.35.8` |
| `tag_commit` | tag 指向 commit | `6be35dc0552ed5daf01a59b7eec2023b00fc3d7f` |
| `head_vs_tag` | HEAD 与 tag 差异摘要 | HEAD 在 tag 后 5 个提交（含 `5420c76` 的 11 个 UI 文件修改） |
| `tested_dir` | 被测目录绝对路径 | 实际运行目录 |
| `config_identity` | 配置文件路径与 SHA-256 | 隔离临时 `require_auth=true` 配置哈希 |

**硬规则：** 禁止把旧 tag commit 标为「代码 commit」；禁止无 `actual_head` 的门禁日志作为后续正式门禁证据。14 项断言与配置隔离逻辑保持不变。

## 2. D-02 解释器与依赖 ABI 规范

必须锁定并记录：

- `sys.executable`：`C:\Users\SHAONVDEMENG\.workbuddy-ai\binaries\python\versions\3.13.12\python.exe`（目录名 3.13.12，实际版本 3.13.14）；
- `sys.version`：`3.13.14 (main, Jun 11 2026, 04:04:46) [MSC v.1944 64 bit (AMD64)]`；
- `sys.implementation.cache_tag`：`cpython-313`；
- 依赖目录：`E:\0\pydeps`（`jarvis/security/deps.py ensure_deps()` 与 `JARVIS_DEPS`）；
- 关键模块导入结果：只读冒烟实测注入 `E:\0\pydeps` 后 `numpy 2.5.5`、`cv2 5.1.0` 成功；`psutil`、`websocket` 不在该目录（WP00 原始登记中四者在未注入 `sys.path` 时均报 `ModuleNotFoundError`，如实并列保留）；
- 测试前环境冒烟检查：核对 `cache_tag == "cpython-313"` 与关键模块导入；任一项不匹配时**立即停止并报告环境错误**，不得继续运行测试并把导入错误归因于生产代码。

失败证据保留：ROUND04-02 `full-regression-run1.log`（`1a5ab6b6…`）、`run2.log`（`b8dea203…`）为 Python 3.12 + cp313 扩展导致 27/29 导入失败的原始记录；run3 用 3.13.14 得 29/29 PASS 与 457 条 `PASS` 断言。

## 3. 未授权事项

本轮不升级 numpy/cv2、不替换生产依赖、不修改 `jarvis/security/deps.py`；代码修改须 AUTH-02（测试脚本）单独批准。

**当前判定：规范 `PASS`；脚本修订 `NOT_EXECUTED`（等待 AUTH-02）。**
