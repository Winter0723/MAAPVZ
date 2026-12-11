# MAAPVZ iOS Phase 5.2：正赛无尽完整一轮长时间实机验收报告

## 1. 测试版本与基线完整性核验

- **启动冻结版本 (Git HEAD)**: `09c7b4ccb3cec52ee001282c5419e1eb75ac01ad`（`ios-universal` 分支，启动时工作区干净）
- **测试开始时间**: `2026-12-11T13:12:04+08:00`
- **测试设备**: iPhone 12 USB（`UDID: 00008101-000A09283A09001E`，`raw 2532x1170`，`FrameSpace 1558x720`）
- **运行配置**: [cfg_endless_ranked.json](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/cfg_endless_ranked.json)（`无尽模式_重构: 正赛`、`无尽挑战_打几轮.重复次数: "0"` 对应 `max_hit: 0` 仅打当前一轮、`无尽挑战_选择世界: 童话世界`）
- **用户原始作业集**: `assets/resource/jobs/pvz_20261210_090646_squad.json`
  - **测试前后 SHA256**: `7EC1C107FA20F95D33AA86EAAA8FE7E71814728CB15BE0A4A22FBACF3DECDDDE`（零修改）
- **Android 原版资源完整性**: `assets/resource/pipeline/`、`assets/resource/task/`、`assets/interface.json`、`agent/assets/resource/coords.json`、`assets/resource/jobs/` `git diff` 为空（零修改）。

---

## 2. 总体运行结论与分段说明

应用户最终指示（“这个无尽难度确实有些高，作业集设计的也不太合理，你把这轮要求任务做完验收即可，不必通关149”），本轮正赛实机挂机在推进至 **第 115 关（Boss 关）** 后提前收尾验收，未继续强推至第 149 关，保留当前正赛进度未重置。

本轮实际经历 **4 个运行阶段**（严格独立统计，未混入此前任何训练模式测试成绩）：

| 阶段 | 代码版本 / 修复内容 | Run ID & 归档路径 | 关卡区间 | 耗时 | 过关数 | 重开次数 (`agent`/`runner`) | 补给次数 | 结束原因 |
|---|---|---|---|---:|---:|---:|---:|---|
| **阶段 1（冻结基线）** | `09c7b4ccb3cec52ee001282c5419e1eb75ac01ad` | `20261211-131323-117172` ([frozen_seg1_lv98_to_lv101](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5_2/frozen_seg1_lv98_to_lv101/)) | 99 → 101 | 3523.9s (58.7m) | **2** (99, 100 Boss) | 23 / 23 | 1 | 第 101 关收尾两甘蓝间触发 `guard` 1s 截屏延迟导致连重开，按用户指示暂停修复 |
| **阶段 2（修复 `guard` 采样）** | 修复 [batch_swipe.py](file:///d:/Code/MAAPVZ-Windows/agent/actions/batch_swipe.py) iOS 运行时中段路径 `guard` 采样 | `20261211-141338-992203` ([seg2_lv101_to_lv104](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5_2/seg2_lv101_to_lv104/)) | 101 → 104 | 546.3s (9.1m) | **3** (101, 102, 103) | 0 / 1 | 0 | 第 104 关重开后 `iOS_配队_OCR` 旧 ROI 裁掉「配」字且背景僵尸压低模板分至 `0.580` |
| **阶段 3（修复 `iOS_配队_OCR`）** | 修正 [endless.json](file:///d:/Code/MAAPVZ-Windows/ios/resources/pipeline/endless.json) `iOS_配队_OCR` ROI 为 `[835, 325, 75, 110]` | `20261211-142640-715957` ([seg3_lv104_to_lv115](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5_2/seg3_lv104_to_lv115/)) | 104 → 115 | 2201.2s (36.7m) | **11** (104~114，含 105/110 Boss) | 2 / 2 | 3 | 按用户指示暂停，修复葫芦神器二段弹窗停顿与漏点问题 |
| **阶段 4（修复葫芦二段连点）** | 修复 [batch_swipe.py](file:///d:/Code/MAAPVZ-Windows/agent/actions/batch_swipe.py) `_is_ios_artifact_pair` 原子连点 | `20261211-150507-233023` ([seg4_lv115_defeat](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5_2/seg4_lv115_defeat/)) | 115 (Boss) | 178.1s (3.0m) | **0** | 0 / 0 | 0 | 第 115 关 Boss 战败弹窗（`植物实力不够？`），触发 `unknown` 清空坐标与 `无尽挑战_失败` 淡入漏检 |

---

## 3. Section 8 全量指标汇总

| 指标 | 数值 / 状态 | 备注 |
|---|---|---|
| **正赛初始关卡** | **第 99 关** | `20261211-131323-117172` 自动计数实测识别 `第99天` |
| **最终关卡** | **第 115 关（Boss 关）** | 保留第 115 关正赛进度，未重置 |
| **成功通关总数** | **16 关**（99～114） | 阶段 1 冻结版本 2 关；阶段 2～3 修复后 14 关 |
| **普通关通过数** | **13 关** | 99, 101, 102, 103, 104, 106, 107, 108, 109, 111, 112, 113, 114 |
| **Boss 关通过数** | **3 关** | 100, 105, 110（全部 0 次重开一次通过） |
| **总重开次数（已入局计数）** | **25 次** | 阶段 1: 23 次；阶段 2: 0 次（另有 1 次点击二次确认后停在选卡界面）；阶段 3: 2 次（104 关 1 次、109 关 1 次） |
| **重开二次确认 / 成功 / 失败** | **26 次二次确认** / **25 次成功入局** / **1 次选卡中止** | 唯一未入局为阶段 2 第 104 关因 `iOS_配队_OCR` ROI 偏右导致未点击「配队」；**0 次黑屏异常** |
| **补给次数** | **4 次** | 阶段 1: 1 次；阶段 3: 3 次 |
| **换表次数** | **0 次**（同表切换编队正常） | 61~149 均属作业集表 1；普通关 `编队 1` ↔ Boss 关 `编队 2` 自动切换正常 |
| **过渡帧恢复次数** | **0 次异常中断** | 26 次重开二次确认及全部选卡/结算过渡均平稳通过（`runner.log` 未触发 `INFO/WARNING` 级黑屏超时） |
| **黑屏异常次数** | **0 次** | 全程 **0 次** `iOS 截图黑屏` 或 `持续黑屏超时` |
| **场景识别未知告警次数** | **112 次** | 均来自选卡/世界选择/战败过场等非战斗界面 `[SceneResolver] 未知或低置信度场景` 安全日志 |
| **SafetyGate 阻断次数** | **0 次** | 无尽主流程节点均已适配，未触发未适配坐标阻断 |
| **自动恢复次数** | **25 次**（重开自然恢复） | 另有 4 次跨阶段通过 `home` 任务安全回主界面（`20261211-141222-458978`, `20261211-142529-250374`, `20261211-150345-944580` PASS；`20261211-142420-331800` 超时一次后重试 PASS） |
| **人工介入次数** | **0 次** | 全程通过命令行任务与代码修复推进，手机端 0 手动点击 |
| **平均单关耗时** | **144.3s**（2.4 分钟） | 16 关实测耗时序列 `[377.0, 120.5, 84.5, 143.1, 107.5, 201.7, 131.7, 133.6, 111.0, 109.3, 220.9, 140.9, 117.7, 99.3, 99.1, 111.6]` 秒 |
| **最长单关耗时** | **377.0s**（6.3 分钟） | 第 99 关（阶段 1 冻结基线含重开） |
| **总运行时间** | **6449.6s**（107.5 分钟） | 仅统计 4 段正赛无尽运行时间，不含训练模式历史测试 |
| **是否完成第 149 关** | **否** | 按用户指示在第 115 关收尾；`无尽挑战_完成` 保持 `pending-calibration` |
| **是否成功领取本轮奖励** | **否** | 未打完第 149 关，保留正赛现场 |
| **是否正确结束当前一轮** | **否**（提前收尾） | 已核对 `cfg_endless_ranked.json` 中 `重复次数: "0"` 对应 `max_hit: 0`，逻辑上会在 `无尽挑战_完成` 后停止 |
| **是否误开启下一轮** | **否** | 未开启新轮次，正赛进度完整保留 |

---

## 4. 本轮专项问题定位与修复记录

1. **收尾两甘蓝间 ~1.14 秒延迟（已修复，效果显著）**
   - **根因**：`无尽挑战_组合动作_收尾` 携带 `guard:...@@roi:642,580,312,135|312,583,312,135`，原版 `BatchSwipe._act_touch_points` 对滑动路径每 24px 采样。甘蓝 #2（槽 8 `(148,615)` → 格子 `8_4 (1279,485)`）斜率较平，路径经过 `guard_settlement_2` 向外膨胀 50px 的区域（`y>=533`），触发 1 次 iOS USB 截屏（`~982ms`）与识别（`~31ms`），打乱四路甘蓝吹飞窗口。
   - **修复**：在 [batch_swipe.py](file:///d:/Code/MAAPVZ-Windows/agent/actions/batch_swipe.py) `_path()` 中，仅当 `self._RUNTIME_COORDS_PATH` 为真（iOS 运行时）时只校验起终点而不采样中段路径；Android 模式保留原 24px 采样逻辑。
   - **实测对比**：修复前第 101 关重开 12+ 次未过；修复后第 101、102、103 关全部 **0 次重开** 一次通过，阶段 3 连续 **11 关（104～114）仅重开 2 次**。
   - **用户反馈与核验**：针对用户指出的「魔音下完后应等 500ms 再接两个瞬发甘蓝」，核查实机 `maafw.log` 确认魔音甜菜后实际等待 **707ms**（作业集内 `sleep:0.5` + 动作间隔）、两甘蓝之间为默认 `INTERVAL=0.1`（`106ms`），无 `guard` 截屏插入。

2. **重开后偶发 `无尽挑战_切换编队` 失败（已修复）**
   - **根因**：`20261211-141338-992203` 第 104 关重开后，[error.png](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5_2/seg2_lv101_to_lv104/error.png) 显示半透明「配队」标签后方存在僵尸/植物背景，导致 `iOS_配队_暗色模板` 匹配分降至 `0.580 < 0.62`；同时 `iOS_配队_OCR` 原 ROI `[860, 150, 90, 300]` 左边界裁掉了「配」字（文字实际位于 `x=835`）。
   - **修复**：在 [endless.json](file:///d:/Code/MAAPVZ-Windows/ios/resources/pipeline/endless.json) 将 `iOS_配队_OCR` `roi` 修正为 `[835, 325, 75, 110]`，在原 `error.png` 上实测 `hit=True, score=1.0`，阶段 3 后续所有编队切换全部正常。

3. **葫芦神器二段弹窗停顿 2.2～3.6s 与偶发漏点（已修复代码，待后续验证）**
   - **根因**：`20261211-142640-715957` `maafw.log` 显示前 14 次 `click(1027,676)` 中有 8 次停顿 `2.21s～3.63s`、6 次漏点 `(1103,579)`，原因是 `every:10` 截屏与二段按钮落在 `guard_settlement_1` 内触发的第二次 `guard` 截屏恰好插在一级与二段点击之间。
   - **修复**：在 [batch_swipe.py](file:///d:/Code/MAAPVZ-Windows/agent/actions/batch_swipe.py) 新增 `_is_ios_artifact_pair()`，iOS 运行时将 `神器_初始化_神器位置` 与紧随其后的 `神器_初始化_*` 设为原子连点（中间跳过重复 `guard` 并挂起 `every` 识别），单测 `test_ios_artifact_pair_atomic_execution_in_subprocess` 已验证 `click(1027,676)` 与 `click(1103,579)` 间 0 次截屏/识别。

4. **第 115 关 Boss 战败弹窗恢复缺陷（待后续修复）**
   - **现象**：阶段 4（`20261211-150507-233023`）第 115 关 Boss 战败弹出黑底「提示：植物实力不够？……返回地图」（[error.png](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5_2/seg4_lv115_defeat/error.png)）。
   - **根因**：弹窗出现瞬间 `SceneResolver` 判定 `unknown` 并刷新空 `coords={}`，`BatchSwipe` 因缺 `种植物_初始化_能量豆位置` 提前中止；随后弹窗尚未完全淡入完成，`无尽挑战_失败` 仅识别一次未命中导致任务退出（而 0.5s 后静态复测 `error.png` 时 `iOS_无尽失败_OCR` 已可 `0.9999` 命中「提示」）。后续可在 `无尽挑战_组合动作_循环`/`_boss` 退出前增加短重试或让 `SceneResolver` 在战败弹窗出现时不立即清空有效坐标/由 Pipeline 兜底重试 `无尽挑战_失败`。

---

## 5. 最终回归门禁与完整性核对

| 门禁 / 检查项 | 命令 | 结果 |
|---|---|---|
| **iOS 全量单元测试** | `.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s ios/tests -v` | **56/56 OK**（36.579s，exit 0，含新增 [test_phase5_2_guard_timing.py](file:///d:/Code/MAAPVZ-Windows/ios/tests/test_phase5_2_guard_timing.py)） |
| **Python 字节码编译检查** | `.\.venv\Scripts\python.exe -X utf8 -m compileall -q ios agent` | **PASS (exit 0)** |
| **Android 资源完整性检查** | `.\.venv\Scripts\python.exe -X utf8 check_resource.py assets\resource` | **PASS (exit 0)** |
| **JobSet 自检门禁** | `.\.venv\Scripts\python.exe -X utf8 agent\jobset\selfcheck.py` | **PASS (exit 0)** |
| **全量节点覆盖率审计** | `.\.venv\Scripts\python.exe -X utf8 ios\tools\audit_ios_nodes.py --check-upstream` | **PASS (exit 0)**，`1451` 节点，`0` 未审计 |
| **Android 原版资源与作业集保护** | `git diff -- agent/assets/resource/coords.json assets/resource/pipeline/ assets/resource/task/ assets/interface.json assets/resource/jobs/` | **空（无修改）**，`pvz_20261210_090646_squad.json` SHA256 = `7EC1C107FA20F95D33AA86EAAA8FE7E71814728CB15BE0A4A22FBACF3DECDDDE` |

---

## 6. 补充专项：Boss 关 `guard` 短冷却节流修复与第 120 关 Boss 实机验证

- **问题描述**：原始作业集 Boss 循环链要求每 `0.5s` 连续向 `格子7_4` 喂 6 颗能量豆，但 `能量豆位置 (758,682)` 落入 `guard_settlement_2/1` 膨胀区，导致修复前第 115 关 Boss（`20261211-150507-233023`）每次喂豆前都被迫插 1 次 iOS 截屏（单次间隔拉长至 `1.01s～3.61s`），6 颗豆耗时 8～11s 导致压不住 Boss 破阵。
- **修复方案**：在 [batch_swipe.py](file:///d:/Code/MAAPVZ-Windows/agent/actions/batch_swipe.py) 为 iOS 运行时新增 `IOS_GUARD_COOLDOWN_SEC = 4.5` 短冷却节流——每次 `guard` 或 `watch_check` 确认仍在战斗中后 `4.5s` 内不再重复触发 `guard` 截屏；Android 模式（`_RUNTIME_COORDS_PATH is None`）保持原样。
- **实机验证（`20261211-172009-438095`，归档于 [boss_cooldown_verify](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5_2/boss_cooldown_verify/)）**：
  - 从第 117 关连续 **0 重开** 通过 117、118、119 关进入 **第 120 关（Boss 关）**，并 **0 重开** 一次性通过第 120 关 Boss（`过关计数：120 -> 121`）。
  - `maafw.log` 实测 `BOSS LOOP 1` 喂豆节奏：第 1 颗豆前运行 1 次 `guard` 后，第 2～5 颗豆间隔严格稳定在 **`0.708s / 0.712s / 0.709s / 0.710s`**（`sleep:0.5 + 2×INTERVAL`，**0 次多余 `guard` 截屏**），6 颗豆总耗时缩短至 **4.99s**。

