# WP01 · 审计链断点只读核查用例（D-13）

**性质：仅只读检查与快照；本轮不执行任何修复。**

| 用例 | 输入 | 预期/实测结论 | 状态 |
| --- | --- | --- | --- |
| T-01 快照与元数据 | `E:\Jarvis\data\audit.jsonl` | 94,507 B，142 行，CRLF，UTF-8 无 BOM，mtime 2026-12-31 21:37，SHA 见 `evidence/wp01/audit-chain-analysis.json`；快照 `audit.jsonl.readonly-snapshot` 0444 | PASS |
| T-02 链校验 API | `AuditLog.verify()` | `ok=False, checked=75, legacy=28, first_bad=104`，detail「第 104 行的 prev 与上一条不衔接」 | PASS（复现失败事实） |
| T-03 第 104 行前后字段 | 行 102–105 | 行 103 与 104 全字段完全相同（`ts=2026-12-16T15:34:38`、`request=启动`、`action=features`、`prev=8457cefb…`、`mac=d6093fc8…`）；行 105.prev = `d6093fc8…` | PASS |
| T-04 第二处断点 | 行 116–117 | 同样完全重复（`ts=2026-12-16T15:44:48`），`prev=4c115873…`、`mac=9e7388a2…`；行 118.prev 指向该 mac | PASS |
| T-05 MAC 重算 | 70 条已签名有效记录 + 2 条重复记录 | 0 条 MAC 不匹配，当前 `audit.key` DPAPI 解出 32 B 且可验全部已签名记录 | PASS（排除内容篡改/换密钥） |
| T-06 JSON/编码/时序 | 142 行 | 0 JSON 解析错误、0 时间逆序、9 个重复秒级时间戳（含合法并发/重复启动情形） | PASS（排除截断/换序） |
| T-07 历史备份比对 | `E:\Jarvis\data\forgotten\`、`Jarvis/.uishot/tmp-{mi,side}/audit.jsonl` | 无 `E:\Jarvis\data\audit.jsonl` 历史副本；两份 tmp 文件各 1 行（2026-12-18 隔离测试数据），非生产备份 | PASS |
| T-08 触发运行日志 | 2026-12-16 15:34:38 / 15:44:48 | 项目日志目录无该时点运行日志 | NOT_VERIFIABLE（具体触发进程/批次） |

## 后续修复验收用例（须 AUTH-08 单独批准后方可执行）
- **F-01**：只读保全原始 `audit.jsonl` 与 `audit.key`（SHA 登记 + 只读副本留存），任何迁移动作使用新文件而非覆盖原文件。
- **F-02**：校验器区分「重复追加同 prev/mac 的完全重复行」与「删除/换序/内容篡改」三类诊断信息，不得自动放行断点。
- **F-03**：跨进程写锁（如 Windows 文件锁/独占锁）或写入前二次读取 `_last_mac()` + 严格递增序号，重复并发写入不得生成同 `prev/mac` 两行。
- **F-04**：迁移/重签方案须由 Owner 裁定；不得以新链替换历史文件冒充原始证据。
