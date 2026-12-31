# D07 · WP05：D-08 正式认证配置切换设计

**优先级 P0，正式交付安全前置；本轮不得修改正式部署配置、不得部署、不得切换当前仓库配置；AUTH-06 须 Owner 单独批准。**

## 1. 配置来源与加载优先级

ROUND04-02 实测：代码 `jarvis/config.py:159` `require_auth=bool(sc.get("require_auth", True))` 默认 `True`，但仓库 `config.toml:82-86` 开发态显式设 `require_auth=false`（`config.toml:85`）；`[reserve]` 三开关 `config.toml:329-331` 为 `false`，`jarvis/core/reserve_flags.py _truthy()` 对无法识别值一律视为「关」（fail-closed）。不存在环境变量覆盖认证或预留开关的路径。

| 环境 | 配置来源 | 认证要求 |
| --- | --- | --- |
| 开发 | 仓库 `config.toml`（`require_auth=false`） | 仅本地开发；**不得视为正式交付配置** |
| 测试 | 独立测试配置（须来自 WP02 隔离根） | 门禁测试用隔离临时配置 `require_auth=true`，不改仓库配置 |
| 预发布 | 预发布专用配置副本 | `require_auth=true` + 与正式同源码身份 |
| 正式交付 | 正式配置（显式 `require_auth=true`） | 强制认证；启动时完整性检查 |

## 2. 显式启用与启动完整性检查（设计）

- 正式配置必须**显式**包含 `[security] require_auth = true`，并带配置版本/哈希与部署身份；不接受缺省值或隐式回退。
- 启动前检查：
  1. 解析配置并确认 `require_auth is True`（严格布尔，非字符串/数字）；
  2. 确认 `[reserve]` 三开关默认全关，除非 Owner 单独批准；
  3. 记录配置路径、SHA-256、代码 HEAD、分支、版本字符串与服务身份；
  4. 缺少认证配置、值为 false/非法、配置文件被覆盖或校验失败时**拒绝启动**（非零退出，明确诊断），不得降级放行。
- 前端风险提示条与后端认证状态须一致：后端 `require_auth=false` 时不得显示「正式认证已启用」；后端 `true` 时前端不得残留「开发模式未认证」提示。

## 3. 独立正式配置下的 14 项门禁复测

沿用 `.uishot/gate_on_verify.py` 的 14 项认证/建档/WS/真实链路/确认/锁定/重解锁断言与配置隔离逻辑（14/14 PASS 已实测于隔离 `require_auth=true` 配置）。正式配置切换后须在**独立正式配置**下重跑 14 项门禁，并同时应用 WP07（D-03）新身份头规范；原 14 项断言内容不得为通过而放宽。

## 4. 配置隔离与归档要求

- 开发配置不得因正式测试或门禁运行被意外修改：测试前记录 `config.toml` SHA `b1cddce6ee07cc8285b3d6910ad95b65800025b437cc3dc560022f94c9761a2f`，测试后逐字节比对 0 差异。
- 部署配置、配置哈希、代码 HEAD、tag 关系与门禁日志一并归档；正式部署配置哈希须可追溯到具体交付版本。

## 5. Owner 裁定请求（AUTH-06）

请裁定是否批准：① 正式交付配置显式启用 `require_auth=true`；② 启动完整性检查与拒绝启动逻辑的实现；③ 正式配置部署与验证。上述三项不得因本轮任务批准而自动生效。

**当前判定：设计 `PASS`；配置切换与部署 `NOT_EXECUTED`；仓库 `config.toml:85` 仍为 `false`（未修改）。**
