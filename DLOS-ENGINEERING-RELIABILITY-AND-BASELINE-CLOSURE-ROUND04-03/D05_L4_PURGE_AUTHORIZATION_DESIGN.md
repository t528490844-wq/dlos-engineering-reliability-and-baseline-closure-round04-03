# D05 · WP03：D-06 L4 `purge()` 调用者身份授权设计

**优先级 P0，安全边界阻断；本轮仅设计，不实施；时序图 `diagrams/WP03-L4-PURGE-AUTHORIZATION-SEQUENCE.svg`，用例 `test-design/WP03-L4-PURGE-AUTHORIZATION-TEST-MATRIX.md`。**

## 1. 现状与边界

ROUND04-02 L4 探针 16/16 PASS 证明：`SovereignGuard.purge_credentials()`（`jarvis/core/sovereign.py:898`）验证令牌（directive/action/target/params/nonce/防重放）、`SovereignStore.record_destruction()`（L558）校验墓碑与凭证一致、`SovereignStore.purge()`（L606）要求墓碑存在后执行 `DELETE FROM sovereign_credentials`（L622）。墓碑先于清空。

**未闭环：** 令牌有效 ≠ 运行时调用者为主用户。现有路径未把真实认证会话身份绑定到令牌 `subject`；且 `purge()` 为**全表清空**，不可恢复。

**红线：**
1. 独立凭证不得阻止主用户行使已批准的清理/自毁权限；
2. 持有有效令牌不等于拥有实际调用者权限；
3. 不得以客户端传入字符串或布尔值代替服务端身份验证；
4. 不得降低现有令牌、墓碑、防重放与销毁约束；
5. 不得接入真实 L4 执行链路（本轮）。

## 2. 六维授权模型

| 维度 | 定义 | 数据来源（必须服务端） |
| --- | --- | --- |
| 1 调用者身份认证 | 实际发起请求的会话主体已通过主认证 | 真实认证会话（非请求体） |
| 2 权限验证 | 该主体具备 L4 权限与 `sovereign_l4_enabled` 生效上下文 | 服务端权限表 + 配置/授权状态 |
| 3 资源所有权 | 调用者会话主体与目标凭证所属主体一致 | `caller.subject == token.subject == credential.owner` |
| 4 清理范围 | 明确是单条凭证还是全表，以及影响条数 | 服务端解析并由主用户确认 |
| 5 动作授权 | 令牌签名、directive/action/target/params、有效期、防重放与二次确认 | `SovereignGuard` 现有机制 + 确认状态 |
| 6 操作审计 | 墓碑、主审计、拒绝原因与会话主体可追溯 | 主审计写入（须先解决 D-13 链断点） |

## 3. 会话与令牌绑定规则

- 主用户身份由真实认证会话获得；门禁会话与主用户显式确认**必须同时成立**。
- 绑定校验：`caller.subject == token.subject`，且 `caller.session_id` 与二次确认的 `confirmation_id` 均来自服务端状态。
- 令牌签名正确但调用者非主用户时：**拒绝**，不写墓碑、不清凭证、审计记录拒绝原因。
- 会话过期、确认过期、确认已被消费：拒绝。

## 4. 事务顺序与一致性

目标顺序（须在 AUTH-04A 裁定后由 AUTH-04B 实施）：

1. 服务端解析会话与权限 → 校验绑定与令牌（含防重放）→ 校验主用户确认；
2. 在**同一事务/受控顺序**内写入销毁墓碑 `record_destruction` 与主审计记录；
3. 执行 `CredentialStore.purge()`；
4. 返回结构化结果；失败时不留下「凭证已清但审计缺失」或「墓碑已写但凭证未清且不可重试」的不一致状态。

**D-13 联动约束：** 主审计不得直接追加到已断链的 `E:\Jarvis\data\audit.jsonl` 并声称链完整；须先按 AUTH-08 裁定处理。

## 5. 状态机（设计）

```text
UNVERIFIED ──认证会话有效──> AUTHENTICATED
AUTHENTICATED ──subject==token.subject && L4权限 && 确认有效──> AUTHORIZED
AUTHENTICATED / AUTHORIZED ──任一校验失败──> DENIED (审计拒绝原因, 0 写入)
AUTHORIZED ──墓碑+主审计成功──> COMMITTING
COMMITTING ──凭证清空成功──> COMPLETED
COMMITTING ──失败/中断──> RECOVERY (按墓碑与审计判定, 禁止静默重试)
DENIED / COMPLETED ──同 nonce 重放──> DENIED (防重放)
```

并发/重放/过期处理：同 nonce 串行化，仅一次成功；不同 nonce 并发须事务串行化以保持审计链顺序；确认过期即失效；异常中断后由恢复流程依据墓碑与审计一致性判定，不自动清空。

## 6. 全表清空影响与不可恢复性

`CredentialStore.purge()` 删除 `sovereign_credentials` 全表，影响所有业务凭证，不可恢复。主用户确认界面/协议须明确展示影响范围与条数；不得在客户端布尔参数下静默执行。

## 7. 回滚设计

代码修改前保留 `jarvis/core/sovereign.py` 基线 SHA `b571b40f0065443ec58277c8c9d85ae19b414e7f391a5e029d11cf175b67db70`（HEAD blob `57247628…`）；回滚仅撤销调用者绑定层，不削弱既有令牌/墓碑/防重放机制；已执行的清空不可通过代码回滚恢复，须有独立备份策略（须 Owner 裁定）。

## 8. AUTH-04 三项独立 Owner 决策

| 决策 | 内容 | 本轮状态 |
| --- | --- | --- |
| **AUTH-04A** | 授权模型裁定（六维模型、主体绑定、全表清空确认策略、与 D-13 的先后关系） | 待裁定；本轮仅提供设计 |
| **AUTH-04B** | 代码修改授权（在独立副本实施绑定层与测试，不改生产） | **未授权** |
| **AUTH-04C** | L4 真实执行链路接入授权 | **未授权** |

三者不得合并为默认授权。

**当前判定：设计 `PASS`；实施 `BLOCKED`（等待 AUTH-04A → B → C）。**
