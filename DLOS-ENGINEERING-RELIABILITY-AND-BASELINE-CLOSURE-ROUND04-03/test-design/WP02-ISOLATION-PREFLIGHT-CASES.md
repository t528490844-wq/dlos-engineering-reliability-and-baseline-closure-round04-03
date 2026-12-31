# WP02 · 测试环境数据隔离验收用例（D-12）

**前置：** AUTH-07 批准测试配置/启动前硬检查；不得为测试方便直接改生产 `config.toml` 根路径。

| 用例 | 场景 | 通过标准 | 当前状态 |
| --- | --- | --- | --- |
| I-01 启动前数据清单 | 记录 `E:\Jarvis\data` 逐文件 size + SHA-256 | 清单作为测试基线，运行后逐件比对 | 设计完成 / NOT_EXECUTED |
| I-02 正式目录零写入 | 独立副本启动/运行/关闭 | 正式 `data/` 文件集合与 SHA **0 差异**（含 `audit.jsonl`、`audit.key`、各 `.db` 与 `-wal/-shm`） | 设计完成 / NOT_EXECUTED |
| I-03 独立数据目录写入 | `--data-dir <test-root>/data` 或独立 `[paths] root` | `audit.jsonl`、DB、`forgotten/`、`screenshots/` 全部落在新目录 | 设计完成 / NOT_EXECUTED |
| I-04 浏览器 profile 隔离 | `jarvis/entry.py:231` `cfg.paths.root / "browser-profile"` | 测试 `root` 亦指向隔离根；`E:\Jarvis\browser-profile` 零变更 | 设计完成 / NOT_EXECUTED |
| I-05 审计记录隔离 | 测试副本启动写 `features` 审计 | 新 `data/audit.jsonl` 有记录，正式 `audit.jsonl` 行数与 SHA 不变 | 设计完成 / NOT_EXECUTED |
| I-06 异常退出清理 | 强制终止测试服务/浏览器 | 临时锁与 `-shm/-wal` 仅位于隔离目录，正式目录无残留；可按保留策略清理隔离目录 | 设计完成 / NOT_EXECUTED |
| I-07 路径解析失败拒绝 | `[paths] root` 缺失/非法/不可写 | 启动前硬检查直接拒绝运行，非零退出并输出明确错误 | 设计完成 / NOT_EXECUTED |
| I-08 误指正式目录阻断 | 测试配置显式或隐式指向 `E:\Jarvis` 或其 `data/` | 启动前阻断，不创建任何文件或数据库，不写审计 | 设计完成 / NOT_EXECUTED |
| I-09 只读共享白名单 | `models/`、`runtime/`、`deps/` | 仅允许只读共享，启动前后 SHA 0 差异；不得写入 | 设计完成 / NOT_EXECUTED |

## 启动前硬检查建议（伪代码，非本轮实施）
```text
assert test_root.resolve() != PROD_ROOT.resolve()
assert not is_relative_to(cfg.paths.data.resolve(), PROD_ROOT.resolve())
assert not is_relative_to(cfg.paths.root.resolve() / "browser-profile", PROD_ROOT.resolve())
assert not any(p.resolve().is_relative_to(PROD_DATA) for p in writable_outputs(cfg))
snapshot_before = hash_tree(PROD_DATA)   # 运行后比对
```
