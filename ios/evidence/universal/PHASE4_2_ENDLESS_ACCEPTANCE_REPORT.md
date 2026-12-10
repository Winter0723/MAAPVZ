# MAAPVZ iOS Phase 4.2 无尽全量条件分支与收尾验收报告

> 分支：`ios-universal` | 日期：2026-12-10 | 基准：`ios-support-legacy`

## 一、作业集完整性核对

- 当前作业集：`assets/resource/jobs/pvz_20261210_090646_squad.json`
- 测试前后 SHA256 完全一致（零修改）：`7ec1c107fa20f95d33aa86eaaa8fe7e71814728cb15be0a4a22fbacf3decddde`
- 临时重开测试副本 `_ios_p42_restart_test.json` 已于测试完成后删除（归档备份于 `ios/evidence/universal/phase4_2/_ios_p42_restart_test.json`）。

## 二、节点覆盖率核实（485 -> 171）

详见 [ENDLESS_DIFF_485_VS_CUR.md](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase4_2/ENDLESS_DIFF_485_VS_CUR.md) 与 [NODE_COVERAGE_REPORT.md](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/NODE_COVERAGE_REPORT.md)：
- 排除了 331 个跨任务 Anchor 泄漏节点（`Fragment_Challenge` 224、`Secret_realm` 84、`get_gold_coins` 12、`pos` 6、`General_action` 5），同时补回了 `Endless_ref/` 全部 121 个节点及 `寻找植物_滑动` / `滑回最顶上`（新校准并写入 `ios/resources/pipeline/endless.json`）。
- 当前无尽可达节点：**171**（`reused: 47`、`adapted: 87`、`verified-offline: 11`、`verified-live: 6`、`unsupported: 8`、`pending-calibration: 12`）。

## 三、运行时安全门禁（Section 6）

- `ios/runner.py` (`Session.load()`) 计算 `session.unadapted_nodes`（O(1) 字典索引），`ios/tasks.py` (`NodeLog.on_node_action`) 在即将执行含未适配 Android 固定坐标的节点时**立即阻断并写入 `failure_report.json`**，不增加普通种植动作任何额外截图或等待；`test_phase4_2_endless_acceptance.py` 已单测验证。

## 四、自然重开链实机闭环（训练模式 `20261210-215201-183772`）

- 实机运行完整路径：`无尽挑战_组合动作_收尾 -> 无尽挑战_收尾重开 -> 通用_重开_暂停 -> 通用_重开 -> iOS_通用_重开_二次确认 -> [Anchor]下一个动作 (无尽挑战_识别开始战斗_清空卡牌) -> 无尽_选择编队 (编队 3 核对通过 ✓) -> 无尽挑战_选取植物_开始战斗 -> 无尽挑战_进入到局内 -> 无尽挑战_重开计数`
- 连续完成 **2 次**自然重开，关卡保持第 1 关不变，重开计数精确递增 1 次（`★ 重开换表计数：表2 本关第 1 次重开`），`BatchSwipe` 断点与 `JobSet` 状态正常恢复。
- 重开计数阈值换表逻辑已在 `test_phase4_1_acceptance.py` 单元测试验证达阈值切换配置表。

## 五、无尽条件分支验收矩阵

| 条件分支 | 原版入口节点 | 测试方式 | 结果 | 证据 |
|---|---|---|---|---|
| 普通关过关与跨关 | `无尽挑战_进入到局内` -> `无尽局内_继续挑战` | 实机（正赛+训练） | **PASS** | `20261210-192743` / `20261210-215815` |
| Boss 关识别与过关 | `无尽挑战_局内识别boss关` -> `无尽挑战_组合动作_循环_boss` | 实机（第 5/85 关） | **PASS** | `ranked_lv85_boss_clear.png` |
| 最后一波自然触发 | `无尽挑战_收尾` | 实机（第 86 关） | **PASS** | `ranked_lv86_last_wave.png` |
| 收尾动作与收尾重开 | `无尽挑战_组合动作_收尾` -> `无尽挑战_收尾重开` -> `iOS_通用_重开_二次确认` | 实机（训练第 1 关） | **PASS** | `20261210-215201-183772` |
| 重开计数与达阈值换表 | `无尽挑战_重开计数` / `_special_restart_tick` | 实机+单测 | **PASS** | `agent.log` L43 + `test_phase4_1_acceptance.py` |
| 编队选卡（1/2/3） | `无尽挑战_切换编队` -> `无尽_选择编队` | 实机（正赛+训练） | **PASS** | `20261210-192743` / `20261210-215815` |
| 葫芦神器核对与使用 | `无尽挑战_核对神器` / `artifact_popup` | 实机核对+离线弹窗 | **PASS** | `20261210-192743` + `gourd_overlay_fixed_1558x720.png` |
| 暂停/继续/退出 | `通用_重开_暂停` / `无尽挑战_战前动作_继续` / `定位_特殊界面_局内_退出关卡` | MaaFW 离线回放 | **PASS** | `test_phase4_full_audit_and_branches.py` |
| 失败恢复 | `无尽挑战_失败` / `无尽挑战_方案2_失败后继续` | MaaFW 离线回放 | **PASS** | `stageD_defeat_lv5.png` / `191956/before.png` |
| 普通选卡滑动 | `寻找植物_滑动` / `滑回最顶上` | 已校准（`endless.json`） | **ADAPTED** | `192250-368157/last-frame.png` |
| 80 植物选卡 / 149 通关 / 补给金币查看 | `清空植物_*` / `无尽挑战_完成` / `无尽补给_使用金币查看` | 待实机截图 | **PENDING** | 需用户提供对应游戏画面截图 |

## 六、训练模式连续运行测试（`20261210-215815-276347`）

- 使用未修改原版作业集 `pvz_20261210_090646_squad.json`，`--timeout 900`：
  - **成功通关数**：**8 关**（`1->2->3->4->5(Boss)->6->7->8->9`，至第 9 关选卡触发 900s 超时；连同此前正赛第 85、86 关共 10 关实机验证）
  - **Boss 关识别通过**：1 次（第 5 关）
  - **重开次数 / 失败次数 / 坐标异常 / 未适配触发 / 人工介入**：均为 **0**
  - **平均单关耗时**：**112.88 秒**（含选卡、编队切换、入局种植与过关结算，总耗时 `903s`）

## 七、最终门禁结果

- `audit_ios_nodes.py --check-upstream`：**PASS**（1,443 节点，0 解析错误，0 `unaudited`）
- `unittest discover -s ios/tests -v`：**39/39 PASS**
- `compileall -q ios agent`：**PASS**
- `check_resource.py assets\resource`：**PASS**
- `agent\jobset\selfcheck.py`：**PASS**
- `git diff ios-support-legacy -- agent/assets/resource/coords.json assets/resource/pipeline/`：**0 行差异**
- `pvz_20261210_090646_squad.json` SHA256：**前后一致，零修改**
