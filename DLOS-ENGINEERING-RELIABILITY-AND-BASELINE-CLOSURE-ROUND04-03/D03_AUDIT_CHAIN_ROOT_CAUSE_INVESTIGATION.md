# D03 · WP01：D-13 审计链断点根因只读调查

**优先级 P0；原始历史审计记录不得重写。机器证据：`evidence/wp01/audit-chain-analysis.json`、`evidence/wp01/audit.jsonl.readonly-snapshot`（0444）。图示：`diagrams/D13-AUDIT-CHAIN-BREAK.svg`；用例：`test-design/WP01-AUDIT-CHAIN-CHECK-CASES.md`。**

## 1. 只读快照与元数据

| 项 | 实测值 |
| --- | --- |
| 源文件 | `E:\Jarvis\data\audit.jsonl` |
| 大小 / 行数 / JSON 记录数 | `94,507 B` / 142 行 / 142 条 |
| 换行 / BOM / 编码 | CRLF / 无 BOM / UTF-8 可解码，0 解析错误 |
| mtime | `2026-12-31T21:37:37.056813` |
| SHA-256 | `8f196894d07862eeffced9ba7fb669e0759a1bc90710210b0000f4d34e49a970`（与只读快照一致） |
| `audit.key` | `300 B`，SHA `f8114254f9aa4249c2520acdde1797a24f81c90d506ceafec5eb9d3a31bd89e3`；DPAPI 解出 32 B |
| `AuditLog.verify()` | `{'ok': False, 'checked': 75, 'legacy': 28, 'first_bad': 104, 'detail': '第 104 行的 prev 与上一条不衔接（中间有记录被删或换序）'}` |

说明：`legacy=28` 为早期无 `mac` 记录，校验器按设计重置 `prev=""`；`checked=75` 是 `verify()` 在首个断点处停止的计数，非全文件已签名记录数。本轮独立扫描 142 行得 `checked_valid_count=112`、`legacy_count=28`、2 处 `prev_break`。

## 2. 第 104 行前后链路与核验

- **line 103 与 line 104 全字段完全相同**：`ts=2026-12-16T15:34:38`、`request=启动`、`action=features`、`status=verified`、`detail=功能开关：全部关闭：路由 → 直接调用（A 阶段行为）`、`prev=8457cefb09df5734902f231768759a0fe8b249a2235f384bfe29eb5011f589ba`、`mac=d6093fc8a114ac2a19a8ca7487dc8394b9ae60184ece3481eb5bdf04c84112a2`。
- line 105 的 `prev` = `d6093fc8…`，指向 line 103/104 的 `mac`。因此 line 104 的 `prev` 应等于 line 103 的 `mac`（`d6093fc8…`），实际却是 `8457cefb…`。
- **第二处断点 line 117**：line 116/117 全字段相同（`ts=2026-12-16T15:44:48`，`prev=4c11587327da8b0bb44a748b`，`mac=9e7388a21193d7b825efea1f`）；line 118.prev 指向该 `mac`。
- 全文件 `mac_mismatch_lines=[]`：0 条 MAC 不匹配；当前 `audit.key` 可重算验证全部已签名记录。
- 0 条时间逆序；9 个重复秒级时间戳（含 `2026-12-16T15:34:38`、`15:44:48`）。

## 3. 代码机制核查（只读）

`jarvis/core/audit.py`：

- `_canon(obj)` 排除 `mac` 后按固定键序 JSON 序列化；HMAC-SHA256 用 `audit.key`（DPAPI 解出 32 B）。
- `_last_mac()` 读取文件最后一行 `mac` 作为下一条 `prev`。
- `write()` 使用**进程内** `self._lock` 与 `self._head`，追加写并 `fsync`；**无跨进程文件锁**。
- `server/app.py` 启动时 `audit.write(AuditRecord(..., request="启动", action="features", ...))`；该路径与两条重复记录内容吻合。

机制解释：若两个进程/两次初始化同时以相同 `_last_mac()` 读到 `8457cefb…` 并各自追加一条相同内容的 `启动/features`，则会出现两行完全相同的 `prev/mac`，第二行相对第一行形成 `prev` 断点。该机制**与观测事实一致**，但并非对具体触发运行批次的直接证明。

## 4. 候选根因证据矩阵

| 候选根因 | 判定 | 证据 |
| --- | --- | --- |
| 重复追加两条完全相同的已签名 `启动/features` 记录 | **已证实** | line 103/104 与 116/117 全字段逐项相同；0 MAC 不匹配；line 105/118.prev 正确指向重复 `mac` |
| 记录被删除 | **已排除**（就这两处断点而言） | 若为删除，后续 `prev` 会指向更早 `mac` 而非重复 `mac`；当前 `prev` 严格等于重复行 `mac` |
| 内容篡改 | **已排除** | 当前 `audit.key` 重算 0 条 MAC 不匹配 |
| 换序 | **已排除** | 0 时间逆序；`prev/mac` 结构为重复追加而非重排 |
| 截断 / 编码变化 / BOM 变化 | **已排除** | 142 行全可解析、UTF-8 无 BOM、CRLF 一致 |
| 更换密钥 | **已排除** | 当前 32 B 密钥可验全部已签名记录 |
| 校验器链计算规则错误 | **已排除** | `_canon` 与 HMAC 规则对 112 条有效记录成立 |
| 具体触发进程 / 并发批次 / 运行者操作 | **`NOT_VERIFIABLE`** | 2026-12-16 15:34:38 与 15:44:48 无对应应用/启动日志；无 `E:\Jarvis\data\audit.jsonl` 历史备份 |
| 跨进程无锁是否唯一促成条件 | **`NOT_VERIFIABLE`** | 机制成立但缺少直接并发证据 |

## 5. 历史备份比对

- 未找到 `E:\Jarvis\data\audit.jsonl` 的历史备份或副本。
- `Jarvis/.uishot/tmp-mi/audit.jsonl` 与 `tmp-side/audit.jsonl` 各 1 行，为 2026-12-18 隔离测试数据，非生产历史备份。
- 因此无法回溯两条重复记录由哪一进程/批次写入。

## 6. 影响范围评估

- **受影响**：`AuditLog.verify()` 自 line 104 起返回 `ok=False`；基于该文件的「审计链完整」判断不能成立；任何以该链为唯一完整性依据的安全结论须标 `PARTIAL` / `NOT_VERIFIABLE`。
- **未受影响（已验证）**：已签名记录内容 MAC 有效，未检出删除或篡改；L4 机制层探针 16/16 PASS 与本次链断点属不同证据面，不能互相替代。
- **连带风险**：WHO03 规划的新 L4 审计与主审计写入不得直接落入已断链文件并声称链完整，须先按 AUTH-08 裁定。

## 7. 修复候选方案与数据保全（仅设计，须 AUTH-08 单独批准）

1. **保全优先**：原始 `audit.jsonl` 与 `audit.key` 保留 SHA-256 与只读副本，任何迁移使用新文件，不覆盖原件。
2. **诊断增强**：校验器区分「完全重复行（同 prev/mac/内容）」「删除」「换序」「内容篡改」，输出分类诊断；**不得自动放行断点**。
3. **写入加固**：跨进程独占文件锁，或写入前二次读取 `_last_mac()` + 严格递增序号；重复并发写入不得生成同 `prev/mac` 两行。
4. **迁移/重签**：**不在本轮决定**。须 Owner 在 A（保留原文件并附断点说明）、B（新建续接链并保留原件作历史证据）、C（其他方案）之间明确裁定；不得以新链冒充原始历史证据。

## 8. Owner 裁定请求（AUTH-08）

请裁定：① 是否批准对原始断点文件实施任何修复或迁移（本轮默认不批准）；② 若未来批准，采用上述哪一保全/迁移方案；③ 是否批准后续跨进程锁与诊断增强的代码修改。

**判定：`PARTIAL`**（断点事实与重复追加机制已证实；具体触发源 `NOT_VERIFIABLE`；未实施任何修复）。
