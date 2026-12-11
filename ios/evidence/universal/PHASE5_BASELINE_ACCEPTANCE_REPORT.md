# MAAPVZ iOS Phase 5：全量日活与正赛无尽基线实机验收报告

- **分支 / Git HEAD**：`ios-universal` @ `4439567ef2850088e9e4de4478b058b969825911`
- **代码冻结核验**：`git diff` 为空（0 字节改动）；仅在 `ios/evidence/universal/phase5/` 与本报告新增验收配置、统计脚本、截图与结果文件
- **测试设备**：iPhone 12（UDID `00008101-000A09283A09001E`，原始横屏 `2532×1170`，`FrameSpace` `1558×720`）
- **初始设备状态**：iOS 竖屏桌面 `720×1558`，PVZ2 未启动（[00_initial_device.png](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/00_initial_device.png)）
- **最终设备状态**：保留正赛无尽 **第 98 关战前选卡界面**（`童话世界 / 兔子洞仙境`，`编队 1`，`葫芦神器`，钻石 `2,221`，[99_final_device.png](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/99_final_device.png)）
- **作业集完整性**：`assets/resource/jobs/pvz_20261210_090646_squad.json`
  - 测试前 SHA256：`7EC1C107FA20F95D33AA86EAAA8FE7E71814728CB15BE0A4A22FBACF3DECDDDE`
  - 测试后 SHA256：`7EC1C107FA20F95D33AA86EAAA8FE7E71814728CB15BE0A4A22FBACF3DECDDDE`（零修改）
- **结构化结果文件**：[PHASE5_BASELINE_RESULTS.json](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/PHASE5_BASELINE_RESULTS.json)

---

## 一、总体结论：当前版本是否具备无人值守能力

**结论：当前冻结基线版本尚未具备全量日活与正赛无尽的完全无人值守能力。**

- **已跑通的核心能力**：冷启动自动登录（42s，0 人工介入）、`签到`/`好友点赞`/`潘妮秘宝` 3 项核心日活、以及正赛无尽 **第 96～98 关** 的自动计数、编队切换、葫芦神器核对、单次/循环/收尾链、最后一波自然触发与 `iOS_通用_重开_二次确认` 弹窗点击。
- **阻断无人值守的 P0/P1 缺陷**：
  1. **P0（正赛无尽重开黑屏中断）**：`iOS_通用_重开_二次确认` 点击紫色「重新开始」后，游戏切关黑屏淡出过渡产生单帧全黑画面，`ios/controller.py:150` 立即抛出 `RuntimeError: iOS 截图黑屏` 中止任务（第 98 关实机触发）。
  2. **P0（日活假阳性 exit 0）**：`免广告卡` 共享入口 `免广告卡_option节点` 模板不匹配直接跌落至 `定位_在主界面` 返回 `exit 0`；`碎片挑战` 未进入关卡却误命中 `碎片挑战_已完成` 返回 `exit 0`。
  3. **P1（SafetyGate 阻断与 `home` 抽屉恢复失败）**：`旅行原木`、`植物探险`、`刷胜场(埃及8)` 被 SafetyGate 阻断在未适配节点；`日常` 底部抽屉无关闭 `X` 按钮导致 `home` 超时无法自动恢复，需 3 次辅助点空（`tap 450 200`）收起抽屉。

---

## 二、Phase 5-A：冷启动与自动登录

| 项目 | 结果 |
|---|---|
| 运行命令 | `.\.venv\Scripts\python.exe -X utf8 ios\runner.py run 开始登录 --timeout 180` |
| 运行记录 | `ios/runs/20261211-071346-811390` |
| 开始 / 结束时间 | `2026-12-11 07:13:46` ~ `07:14:28`（耗时 **42s**，exit code `0`） |
| 执行链路 | `启动游戏_选择渠道服` → 等待横屏 `1558×720` → `点击登录_开始游戏` → `示范_前置检查` → `定位_不在主界面` → `定位_特殊界面_公告类` → `返回主界面_关闭按钮` → `定位_在主界面` |
| 云端/本地存档冲突 | 未触发（0 覆盖操作） |
| 人工介入次数 | **0** |
| 结果与初始资产 | **PASS**；到达主界面，初始钻石 `2,221`，金币 `263,272`（[01_cold_start_home.png](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/01_cold_start_home.png)） |

---

## 三、Phase 5-B：全部日常任务验收

### 3.1 日常任务实机验收明细表

| 原版任务名称 | iOS 入口 | 具备条件 | 起止时间 / 耗时 | 实际奖励 / 次数变化 | 分类 | 回主界面 | SafetyGate | 人工介入 | 失败节点与证据 |
|---|---|---|---|---|---|---|---|---|---|
| `签到` | `runner.py run sign` | 是 | `07:14:40~07:15:01` (21s) | 金币 `263,272 -> 273,272` (+10,000) | **PASS** | 是 | 否 | 0 | [after.png](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/daily/sign/after.png) |
| `好友点赞` | `runner.py run like` | 是 | `07:15:08~07:15:32` (25s) | 界面飘字 `+10`（好友 1/50，红心 60） | **PASS** | 是 | 否 | 0 | [05-点赞.png](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/daily/like/05-定位_主界面_非主界面元素.png) |
| `潘妮秘宝(beta)` | `runner.py run penny` | 是 | `07:15:41~07:16:42` (61s) | 开启普通/稀有/装扮 3 个免费宝箱；金币 `+2,200` (`275,472`) | **PASS** | 是 | 否 | 0 | [after.png](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/daily/penny/after.png) |
| `免广告卡`（每日50钻） | `runner.py run diamonds` | 是 | `07:16:55~07:17:08` (13s) | 无变化（钻石仍 `2,221`） | **FAILED** | 是 | 否 | 0 | `免广告卡_option节点` 假阳性 exit 0 跌落至主界面 |
| `免广告卡`（潘妮/超z/转基因/红水晶） | `runner.py run 免广告卡 --config cfg_vc_penny.json` | 是 | `07:17:27~07:17:39` (13s) | 无变化（共享入口同根因） | **FAILED** | 是 | 否 | 0 | `免广告卡_option节点` 假阳性 exit 0 跌落至主界面 |
| `植物探险(beta)` | `runner.py run explore --timeout 900` | 是 | `07:17:57~07:18:41` (45s) | 无（`空闲小队 0/4`） | **FAILED** | 否（`home` 恢复） | **是** | 0 | `植物探险_探索界面_下翻` 缺 `begin/end`（[failure_report.json](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/daily/explore/failure_report.json)） |
| `碎片挑战(beta)` | `runner.py run fragment_daily --timeout 600` | 是 | `07:19:24~07:19:57` (34s) | 无（3 个挑战均仍显示 `剩余次数: 1`） | **FAILED** | 否（`home` 恢复） | 否 | 0 | `点击碎片挑战_巨人危机` 失败，误命中 `碎片挑战_已完成`（[66.png](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/daily/fragment_daily/66-碎片挑战_已完成.png)） |
| `刷胜场/金币(beta)`（埃及8） | `runner.py run "刷胜场/金币(beta)" --config cfg_egypt8.json` | 是 | `07:21:02~07:21:19` (17s) | 无 | **FAILED** | 否（`home` 恢复） | **是** | 0 | `星系滑动` 缺 `begin/end`（[failure_report.json](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/daily/egypt8/failure_report.json)） |
| `幸运宝藏(beta)` | `runner.py run "幸运宝藏(beta)"` | 是 | `07:24:22~07:24:56` (34s) | 无 | **FAILED** | 否（`home` 超时） | 否 | **1** | `幸运宝藏_点击活动集合` 未匹配，`日常` 抽屉需 `tap 450 200`（[error.png](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/daily/lucky_treasure/error.png)） |
| `创意庭院` | `runner.py run 创意庭院 --config cfg_create_yard.json` | 是 | `07:28:36~07:29:13` (37s) | 无 | **FAILED** | 否（`home` 恢复） | 否 | 0 | `创意庭院_确认自己在创意庭院` 未适配 ROI（[failure_report.json](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/daily/create_yard/failure_report.json)） |
| `活动合集`（戴夫杯） | `runner.py run 活动合集 --config cfg_activity_dave.json` | 是 | `07:30:11~07:31:08` (57s) | 无 | **FAILED** | 否（`home` 超时） | 否 | **1** | `点击戴夫杯` 未适配 ROI，`日常` 抽屉需 `tap 450 200`（[failure_report.json](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/daily/activity_dave/failure_report.json)） |
| `旅行原木(beta)` | `runner.py run wood` | 是 | `07:32:34~07:32:43` (9s) | 无 | **FAILED** | 否（抽屉未关） | **是** | **1** | `导航_旅行原木_点击` 缺 `roi`，`日常` 抽屉需 `tap 450 200`（[failure_report.json](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/daily/wood/failure_report.json)） |
| `日志清理` | 无（Android/MFW 桌面日志清理） | 否 | — | N/A | **UNSUPPORTED** | — | — | 0 | `NODE_COVERAGE_REPORT.md` 标记为 1 个不支持节点 |

> 注：原版 `interface.json` 其余非日活任务中，`开始登录` 已于 Phase 5-A 通过；`无尽挑战(beta)` 于 Phase 5-C 实测；`时空秘境(beta)`、`双人对决`、`小工具`、`关闭游戏`、`dbug（不要开启）` 属开荒/工具/调试类，不在日常验收范围。

### 3.2 日常任务统计汇总（Section 9）

| 指标 | 数值 |
|---|---|
| 原版日常/活动任务总数 | **13**（含 `免广告卡` 5 子项按 2 组计 / 展开计 16 项） |
| 当前可执行任务数 | **12** |
| 实际完成任务数（`PASS`） | **3**（`签到`、`好友点赞`、`潘妮秘宝`） |
| 已完成正确识别数（`ALREADY-DONE`） | **0** |
| 正确跳过数（`SKIPPED`） | **0** |
| 部分完成数（`PARTIAL`） | **0** |
| 失败数（`FAILED`） | **9**（含 5 项共享入口的 `免广告卡` 子项按 2 条测试记录计） |
| 不支持数（`UNSUPPORTED`） | **1**（`日志清理`） |
| 阻塞数（`BLOCKED`） | **0** |
| 日常总耗时 | **366s**（6m06s，不含恢复等待） |
| 人工介入次数（等效点击） | **3**（3 次 `tap 450 200` 关闭无 `X` 按钮的 `日常` 抽屉） |

---

## 四、Phase 5-C：正赛无尽实机验收（独立统计）

- **运行命令**：`.\.venv\Scripts\python.exe -X utf8 ios\runner.py run endless --config ios\evidence\universal\phase5\cfg_endless_ranked.json --jobset pvz_20261210_090646_squad --timeout 18000`
- **运行记录**：`ios/runs/20261211-073352-558685`（`2026-12-11 07:33:52` ~ `07:40:17`，独立于昨日任何训练/正赛记录）

### 4.1 关键节点实测观察

1. **真实世界与自动计数**：识别到 `第96天` → 计数器设为 `96`，匹配表 1（关卡 `61~149`，普通关 `编队 1`，Boss 关 `编队 2`，`葫芦神器`）。
2. **第 96 关（普通关）**：自动切换 `编队 1`（`[1,2,3]` 核对通过 ✓），核对 `葫芦神器` 已装备并关闭弹窗；进局执行单次/循环种植，`无尽挑战_收尾` 自然命中并执行收尾链后通关（`96 -> 97`，局内耗时 **48.97s**）。
3. **第 97 关（普通关）**：表未变直接开打，`无尽挑战_收尾` 自然触发 → `无尽挑战_组合动作_收尾` → `无尽挑战_收尾重开` → `通用_重开_暂停` 期间本关自然结算进入 `无尽局内_继续挑战`（`97 -> 98`，局内耗时 **56.67s**）。
4. **第 98 关（普通关）与失败现场**：`无尽挑战_收尾` → `无尽挑战_组合动作_收尾` → `无尽挑战_收尾重开` → `通用_重开_暂停` → `通用_重开` → `iOS_通用_重开_二次确认`（[55-二次确认.png](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/endless/55-iOS_通用_重开_二次确认.png)）成功点击紫色「重新开始」；但随后切关黑屏淡出过渡时，`ios/controller.py:150` 捕获到单帧全黑画面并立即抛出 `RuntimeError: iOS 截图黑屏` 中止运行（[error.png](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/phase5/endless/error.png) 已进入白底载入画面）。

### 4.2 正赛无尽统计表（Section 9）

| 指标 | 数值 |
|---|---|
| 初始关卡 / 世界 | **第 96 关**（`童话世界 / 兔子洞仙境`） |
| 最终关卡 | **第 98 关**（保留现场未重置） |
| 成功通关数 | **2**（`96->97`, `97->98`） |
| 普通关通过数 | **2** |
| Boss 关通过数 | **0** |
| 重开成功次数 | **0** |
| 重开失败次数 | **1**（第 98 关二次确认后触发 `iOS 截图黑屏`） |
| 跨表切换次数 | **0**（全程处于表 1 `61~149`） |
| 重开换表次数 | **0**（表 1 `on_restart.count = 0`） |
| 补给次数 | **0** |
| 战斗失败 / 运行时失败次数 | **0**（战败）/ **1**（运行时 `iOS 截图黑屏`） |
| 自动恢复次数 | **0** |
| 未适配节点触发次数（SafetyGate） | **0** |
| 场景识别异常次数（`unknown` 诊断） | **10**（均为过场/加载过渡帧） |
| 人工介入次数 | **0** |
| 平均单关局内耗时 | **52.82s**（含战前选卡约 `111s`） |
| 最长单关局内耗时 | **56.67s**（第 97 关） |
| 总运行时间 | **385s**（6m25s） |
| 是否完成当前一轮 | **否** |

---

## 五、失败根因清单与 Phase 5.1 修复优先级建议

| 优先级 | 模块 / 问题 | 根因与证据 | 建议修复方向（Phase 5.1） |
|---|---|---|---|
| **P0** | 重开淡出 `iOS 截图黑屏` 中止无尽 | `ios/controller.py:150` 与 `ios/tasks.py:198` 对单帧 `max<16` 零容忍，第 98 关点击 `iOS_通用_重开_二次确认` 切关淡出黑帧直接崩溃（`20261211-073352-558685/failure_report.json`） | 增加连续黑帧计数防抖（如连续 5~8 帧或持续 >3s 才判真黑屏），切关/重开瞬态黑帧直接跳过重试 |
| **P0** | `免广告卡` 假阳性 `exit 0` | `免广告卡_option节点` 依赖未适配的 Android `back_to_home/主界面特征.png`，未命中后 `有免广告卡_前置检查` 跌落至 `定位_在主界面` 静默成功（`20261211-071655-801844`） | 在 `ios/resources/pipeline/daily.json` 覆盖 `免广告卡_option节点`（复用主界面锚点或移除旧模板依赖） |
| **P0** | `碎片挑战` 假阳性 `exit 0` | `点击碎片挑战_巨人危机` 未适配，且 `碎片挑战_已完成` 在仍有 `剩余次数: 1` 时误命中（`20261211-071924-543302/66-碎片挑战_已完成.png`） | 校准 `碎片挑战` 挑战面板按钮 ROI 与 `已完成` 判定条件 |
| **P1** | `home` 无法关闭 `日常` 抽屉 | `日常` 抽屉无 `X` 按钮且遮暗底部图标，`定位_不在主界面` 死循环至超时（`20261211-072512-307911`） | 在 `home.json` 增加识别 `日常`/`竞技` 抽屉并点击空白区域收起的兜底节点 |
| **P1** | 日常任务 SafetyGate 阻断 | `导航_旅行原木_点击` 缺 `roi`、`植物探险_探索界面_下翻` 与 `星系滑动` 缺 `begin/end` | 使用 Layout Inspector 校准以上 3 个高价值日常节点写入 `ios/resources/pipeline/daily.json` |
| **P2** | `幸运宝藏`/`创意庭院`/`活动合集` 及无尽 149 关 | 各自入口/确认 ROI 未校准；无尽 `149` 关 `无尽挑战_完成` 仍待实机图校准 | 补齐实机截图校准并验证 149 关收尾与一轮结束链路 |
