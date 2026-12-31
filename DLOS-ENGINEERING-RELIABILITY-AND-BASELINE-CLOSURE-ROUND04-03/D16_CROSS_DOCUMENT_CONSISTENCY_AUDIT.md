# D16 · 跨文档一致性审计

## 1. 审计方法

对 D01～D15、README、test-design、diagrams、evidence 做编号、状态、哈希、路径、授权边界五维交叉核对；封版后由 `evidence/scripts/final_consistency_check.py` 自动复验 `SHA256SUMS`、`MANIFEST`、`PACKAGE.zip` CRC 与逐成员 SHA、源仓库与审计文件只读性。机器结果：`evidence/final-consistency-check.json`。

## 2. 编号一致性

| 编号集 | 定义来源 | 一致性 |
| --- | --- | --- |
| D-01～D-13 | ROUND04-02 `DEFECT-AND-EVIDENCE-REGISTER.md` | D01/D03/D04/D05/D06/D07/D08/D10/D11/D12/D13/D15 全量引用，无重号、无改义 |
| FP-01～FP-08 | ROUND04-02 `FIX-PROPOSALS-AND-AUTHORIZATION-REQUESTS.md` | D01、D12、README 停止条件一致 |
| AUTH-01～AUTH-08 | 任务书第十二节 + D12 | 授权对象、当前授权级别、后续批准内容逐行一致；AUTH-04 拆为 A/B/C |
| C-01～C-06 | 任务书 WP04 + D06 + WP04 用例 | 六项一一对应，无遗漏 |
| WP01～WP09 | 任务书第三～十一节 | 各文档标题与任务书编号一致 |

## 3. 关键身份与哈希一致性

- 基线 HEAD `e0171d8d45b189ed1034cab2a69570ecee786b44`、分支 `master`、版本 `0.35.8`、tag `v0.35.8 → 6be35dc0552ed5daf01a59b7eec2023b00fc3d7f`：D01/D02/D09/D11/README 一致。
- ROUND04-02 ZIP `129,694 B` / `e29c939cd53cfae72fe01a1d7109aadbde58bd28096e43565d8c1ef0b1f5192c` / 45 成员：D01/D02/README 与 WP00 JSON 一致。
- `audit.jsonl` `94,507 B` / 142 行 / `8f196894d07862eeffced9ba7fb669e0759a1bc90710210b0000f4d34e49a970`；`audit.key` `f8114254f9aa4249c2520acdde1797a24f81c90d506ceafec5eb9d3a31bd89e3`：D02/D03/D14 与 WP00/WP01 JSON 一致。
- `config.toml` 源 SHA `b1cddce6ee07cc8285b3d6910ad95b65800025b437cc3dc560022f94c9761a2f`；`launch.pyw` `13802eba…`；`jarvis/core/sovereign.py` `b571b40f…`；`jarvis/core/comfy.py` `b64f565e…`；`.uishot/gate_on_verify.py` `6330fcec…`；`.uishot/leak_soak.py` `ee953243…`：D06/D08/D09/D14 与 WP00 JSON 一致。

## 4. 状态口径一致性

- 全包不存在将「设计完成」写成「修复 PASS」的表述；所有实施类结论统一为 `NOT_EXECUTED` 或 `BLOCKED`。
- D-13 统一为「断点 `CONFIRMED`、重复追加已证实、触发源 `NOT_VERIFIABLE`、修复未授权」，与 WP01 证据一致。
- D-04 统一为三个独立 8h 周期 `NOT_EXECUTED`，历史 `+1.94 MB/h` 仅历史线索（D-11 `NOT_VERIFIABLE`）。
- D-07 统一为 `comfyui_enabled=false` 不变，真实调用未授权。
- `ROUND04-03-DELIVERY: PASS` 仅在 README/D01/D13 出现并附明确边界限定，不扩大为阶段整体 PASS。

## 5. 身份链 DAG（无循环）

```text
正文与证据文件（含 final-consistency-check.json 的静态断言段）
   ↓ 计算
SHA256SUMS（不含自身、不含 MANIFEST、不含 PACKAGE.zip 及其外部身份）
   ↓ 纳入 SHA256SUMS 的哈希
MANIFEST（自身 sha256=null, self_reference=true；ZIP 整包 sha256=null，指向外部身份）
   ↓ 打包
PACKAGE.zip（不含自身、不含 PACKAGE.zip.sha256、不含 EXTERNAL-PACKAGE-IDENTITY.json）
   ↓ 打包后外部计算
PACKAGE.zip.sha256 + EXTERNAL-PACKAGE-IDENTITY.json（记录整包大小、SHA、成员数、解压总字节）
```

注：`evidence/final-consistency-check.json` 由封版自检脚本生成，MANIFEST 记录其实际哈希；该 JSON 不包含对 MANIFEST 或 ZIP 整包 SHA 的断言，避免循环依赖。

## 6. 只读性终检（由自检脚本执行并写入机器结果）

- Jarvis 源仓库 HEAD = `e0171d8d45b189ed1034cab2a69570ecee786b44`；`git diff` 0 B、`git diff --cached` 0 B；
- `E:\Jarvis\data\audit.jsonl` SHA = `8f196894d07862eeffced9ba7fb669e0759a1bc90710210b0000f4d34e49a970`（与 WP00/WP01 一致）；
- `config.toml`、`audit.key` 等 13 个正式数据文件逐件 SHA 与 WP00 登记一致；
- 只读快照 `audit.jsonl.readonly-snapshot` SHA 与源一致，属性 0444。

**判定：`PASS`（跨文档与封版一致性由机器复验确认；结果见 `evidence/final-consistency-check.json`）。**
