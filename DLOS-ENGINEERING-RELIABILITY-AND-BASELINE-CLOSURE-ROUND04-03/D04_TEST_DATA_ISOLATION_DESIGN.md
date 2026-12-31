# D04 · WP02：D-12 测试环境与数据隔离设计

**优先级 P0/P1 前置；本轮只设计，不修改生产配置；用例见 `test-design/WP02-ISOLATION-PREFLIGHT-CASES.md`。**

## 1. 路径配置实际优先级（只读追踪）

| 层级 | 代码位置 | 行为 |
| --- | --- | --- |
| 代码默认根 | `jarvis/config.py:20,129` `DEFAULT_ROOT = r"E:\Jarvis"` | 无配置时的兜底 |
| 配置文件根 | `config.toml:7` `root = "E:/Jarvis"`，`config.toml:10` `deps_dir = "E:/0/pydeps"` | 覆盖默认根；绝对路径，与仓库所在盘/user 无关 |
| 路径派生 | `jarvis/config.py:32` `Paths.resolve(root)` | `root/data`、`root/models`、`root/runtime`、`root/deps` |
| 覆盖参数 | `jarvis/config.py load()` 的 `data_dir/models_dir/runtime_dir/deps_dir` | 可分别覆盖子路径 |
| 依赖环境变量 | `jarvis/config.py:141` `os.environ.setdefault("JARVIS_DEPS", str(paths.deps))` | 已存在时不覆盖 |
| CLI 覆盖 | `jarvis/entry.py:155,164-166` `--data-dir` | 仅覆盖 `cfg.paths.data`，并创建目录 |
| 浏览器 profile | `jarvis/entry.py:231` `cfg.paths.root / "browser-profile"` | **不受 `--data-dir` 影响** |
| 审计落点 | `jarvis/server/app.py:348,376` `data_dir / "audit.jsonl"` | 随 `cfg.paths.data` |

**根因：** 独立测试副本若不覆盖 `[paths] root`，`Paths.resolve()` 仍指向 `E:\Jarvis`，`--data-dir` 只改 `data` 而 `browser-profile` 仍落 `E:\Jarvis\browser-profile`。ROUND04-02 已因此向正式 `E:\Jarvis\data` 追加 3 条启动审计（未改历史记录，登记为 D-12）。

## 2. 落点清单与隔离策略

| 落点 | 当前来源 | 隔离要求 |
| --- | --- | --- |
| 审计日志 `audit.jsonl` / `audit.key` | `cfg.paths.data` | **必须隔离**；含 HMAC 链与密钥 |
| 凭证库 / 身份 / 认证 `identity.*`、`auth.jsonl` | `cfg.paths.data` | **必须隔离** |
| 业务 SQLite 与 WAL/SHM（`memory.db`、`tasks.db`、`idempotency.db`、`lessons.db`） | `cfg.paths.data` | **必须隔离**（含 `-wal/-shm`） |
| `forgotten/`、`screenshots/`、工作流输出 | `cfg.paths.data` 或输出根 | **必须隔离** |
| `browser-profile` | `cfg.paths.root` | **必须隔离**（须改 `root` 而非仅 `--data-dir`） |
| `models/`、`runtime/`、`deps/` | `cfg.paths.root` | 允许**只读共享**（启动前后 SHA 0 差异） |
| 临时目录 / 缓存 | 按实际实现 | 必须指向隔离根，禁止落到 `E:\Jarvis` |

## 3. 独立测试数据根目录设计

- 设计目标：`TEST_ROOT` 与 `PROD_ROOT = E:\Jarvis` 完全不同，且 `cfg.paths.data`、`cfg.paths.root / "browser-profile"` 及全部可写输出均不在 `PROD_ROOT` 目录下。
- 推荐做法：通过**测试专用配置覆盖**（如 `--config <test-root>/config.toml`、`--root <test-root>` 或等效显式参数）一次性设置 `root`，使 `data/models/runtime/deps/browser-profile` 全部从 `TEST_ROOT` 派生；`models/runtime/deps` 再以只读符号链接/白名单共享正式资源（若 Owner 批准）。
- **禁止**为测试方便直接修改生产 `config.toml:7` 的 `root`。
- 迁移评估：绝对路径 `root="E:/Jarvis"` 迁移到相对路径/环境变量会影响启动器、桌面快捷方式、部署路径与历史证据引用；需 AUTH-07 单独批准，且保留迁移前后配置哈希归档。

## 4. 启动前硬检查（设计，伪代码）

```text
PROD_ROOT = Path(r"E:\Jarvis").resolve()
PROD_DATA = PROD_ROOT / "data"

def preflight(cfg, test_root):
    assert test_root.resolve() != PROD_ROOT.resolve()
    assert not is_relative_to(cfg.paths.data.resolve(), PROD_ROOT.resolve())
    assert not is_relative_to(cfg.paths.root.resolve() / "browser-profile", PROD_ROOT.resolve())
    assert not any(p.resolve().is_relative_to(PROD_DATA) for p in writable_outputs(cfg))
    assert cfg.paths.data.is_dir() and os.access(cfg.paths.data, os.W_OK)
    snapshot_before = hash_tree(PROD_DATA)   # 逐文件 size + SHA-256
    return snapshot_before
```

任何断言失败必须**在写文件、建数据库、写审计之前**非零退出并输出明确诊断；不得降级为警告继续运行。

## 5. 运行后对照与清理权限

- 运行后 `hash_tree(PROD_DATA)` 与 `snapshot_before` 逐件比对：文件集合、大小、SHA-256 0 差异；含 `audit.jsonl`、`audit.key`、`.db*`、`-wal/-shm`。
- 测试结束后清理仅限 `TEST_ROOT`；正式数据目录**永不自动清理**。
- 异常退出时保留 `TEST_ROOT` 内日志与 `-wal/-shm` 供归因，清理须经 Owner 或测试负责人按保留策略确认。

## 6. 验收用例与当前状态

I-01～I-09 见 `test-design/WP02-ISOLATION-PREFLIGHT-CASES.md`，覆盖启动前后正式目录哈希对照、独立目录写入、审计隔离、profile 隔离、异常退出清理、路径解析失败拒绝、误指正式目录阻断、只读共享白名单。

**当前状态：`NOT_EXECUTED`（设计完成；等待 AUTH-07 批准测试配置修改与启动前硬检查；生产根路径迁移另行审批）。**
