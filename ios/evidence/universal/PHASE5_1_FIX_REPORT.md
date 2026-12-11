# MAAPVZ iOS Phase 5.1：基线验收缺陷集中修复与全量日活节点迁移报告

## 1. 基线与目标概览

- **基线版本 (Phase 5 冻结基线)**: `4439567ef2850088e9e4de4478b058b969825911` (`ios-universal` 分支)
- **基线验收报告**: [PHASE5_BASELINE_ACCEPTANCE_REPORT.md](file:///d:/Code/MAAPVZ-Windows/ios/evidence/universal/PHASE5_BASELINE_ACCEPTANCE_REPORT.md)
- **测试设备**: iPhone 12 USB (`UDID: 00008101-000A09283A09001E`, `raw 2532x1170`, `FrameSpace 1558x720`)
- **用户原始作业集**: `assets/resource/jobs/pvz_20261210_090646_squad.json`
  - **SHA256 核对**: `7EC1C107FA20F95D33AA86EAAA8FE7E71814728CB15BE0A4A22FBACF3DECDDDE`（未修改）
- **Android 原版资源完整性**: `assets/resource/pipeline/`, `assets/resource/task/`, `assets/interface.json`, `agent/assets/resource/coords.json`, `assets/resource/jobs/` 均无任何修改 (`git diff` 为空，临时测试作业集 `_ios_p51_restart_test.json` 已归档至 `ios/evidence/universal/phase5_1/_ios_p51_restart_test.json` 并从 `assets/resource/jobs/` 删除)。

---

## 2. Phase 5 基线失败项与根因分析

| 类别 | 基线失败现象 | 真实根因 | 修复方案与结果 |
|---|---|---|---|
| **P0 过渡帧与黑屏生命周期** | 正赛无尽第98关点击重开二次确认后，游戏正常黑屏淡出，`controller.py` 对单帧全黑立即抛 `RuntimeError("iOS 截图黑屏")`，导致任务中止 | 未区分单帧/瞬态淡出黑屏、白底加载与持续异常；`_in_transition` 期间未封锁固定坐标触控 | 在 `ios/controller.py`、`ios/scenes/resolver.py`、`ios/tasks.py`、`ios/runner.py` 建立基于 `classify_frame()` + 连续帧 + 单调时钟的过渡帧重试机制，过渡期封锁触控并在恢复后 `reset_hold()` |
| **P0 统一任务完成判定** | 免广告卡（未匹配入口直接回主界面）、碎片挑战（尚有次数误判完成）等返回 exit code 0 的假阳性 | `runner.py` 仅凭 Tasker 退出成功或回到主界面判定成功 | 新增 `ios/task_outcomes.py` 与 `ios/profiles/task_outcomes.json`，统一区分 `PASS` / `ALREADY-DONE` / `SKIPPED` / `PARTIAL` / `FAILED` / `BLOCKED` / `UNSUPPORTED` / `UNCONFIRMED`，恢复主界面不再覆盖真实业务失败 |
| **P0 主界面与抽屉恢复** | 底部抽屉（日常/竞技/植物）与嵌套弹窗无法关闭，基线需 3 次人工点空白处恢复 | `home` 缺少抽屉安全空白区识别与部分特殊弹窗/结算退出节点 | 在 `ios/profiles/phone-wide/scenes/home.json` 和 `ios/resources/pipeline/home.json` 新增 `iOS_定位_底部抽屉_日常`/`竞技`/`植物`、`iOS_定位_点击继续游戏`、`iOS_定位_戴夫杯退出`/`结算返回`、`iOS_定位_无尽训练返回`/`终止确定`，`返回主界面_关闭按钮` 增加 `order_by: Score` |
| **P1 SafetyGate 阻断节点** | `导航_旅行原木_点击`（缺 `roi`）、`植物探险_探索界面_下翻`（缺 `begin`/`end`）、`星系滑动`（缺 `begin`/`end`）触发 SafetyGate 阻断 | 对应节点确为 Android 固定坐标且未在 iOS 覆盖中提供校准字段 | 保留 SafetyGate 动作前阻断（`post_stop()`），在 `daily.json`、`explore.json`、`egypt8.json` 完整校准对应字段 |
| **P1 日常任务适配与迁移** | 基线 12 组可执行日常仅 3 组通过，9 组失败 | 缺少 iOS 坐标/ROI/OCR 节点覆盖、批量 OCR 联合识别干扰、部分模板依赖 Android 固定尺寸 | 新增/完善 `explore.json`、`video_card.json`、`fragment.json`、`egypt8.json`、`activities.json`、`daily.json`，完成逐项实机验证 |

---

## 3. 修改文件清单

### 核心框架与判定逻辑
- `ios/controller.py`：过渡帧分类 (`classify_frame`)、黑屏/白屏/竖屏单调时钟重试、`_in_transition` 触控拦截、USB 断连立即 `ConnectionError`
- `ios/scenes/resolver.py`：白底加载过渡识别与 `reset_hold()` 缓存失效
- `ios/tasks.py`：`cancel_check` 状态管理与任务执行衔接
- `ios/runner.py`：集成 `evaluate_task_outcome`、清理 `cancel_check` 后再 `session.capture("after")`、SafetyGate 动作前 `post_stop()`、输出框架状态/业务结果/完成证据/主界面恢复状态
- `ios/resource_adapter.py`：支持 iOS 节点覆盖适配与锚点隔离
- `ios/task_outcomes.py`（新增） & `ios/profiles/task_outcomes.json`（新增）：统一任务业务结果判定规则

### 场景与 Pipeline 覆盖
- `ios/profiles/phone-wide/scenes/home.json`
- `ios/resources/pipeline/home.json`
- `ios/resources/pipeline/daily.json`
- `ios/resources/pipeline/endless.json`
- `ios/resources/pipeline/explore.json`（新增）
- `ios/resources/pipeline/video_card.json`（新增）
- `ios/resources/pipeline/fragment.json`（新增）
- `ios/resources/pipeline/egypt8.json`（新增）
- `ios/resources/pipeline/activities.json`（新增）

### 测试与覆盖率证据
- `ios/tests/test_phase5_1_home_and_safetygate.py`（新增）
- `ios/tests/test_phase5_1_lifecycle_and_outcomes.py`（新增）
- `ios/evidence/universal/NODE_COVERAGE_REPORT.md`、`node_coverage.csv`、`node_coverage.json`
- `ios/evidence/universal/phase5_1/`（包含实机日志、截图、配置与临时作业集归档）

---

## 4. 逐项实机验证结果

### 4.1 公共机制与回归保护
- **日常抽屉关闭实机验证**: `20261211-113235-470311`（24s，0 人工干预，安全关闭抽屉回主界面，归档于 `ios/evidence/universal/phase5_1/home_drawer/`）。
- **嵌套弹窗恢复**: `20261211-084934-851307`（23s）、`20261211-114403-285393`（52s，连续关闭双层弹窗至 `定位_在主界面`）。
- **戴夫杯结算页与训练模式退出回主界面**: `20261211-111419-568169`（30s）、`20261211-121340-994033`（45s）、`20261211-122204-495556`（60s）、`20261211-122625-237532`（52s）、`20261211-122949-118936`（53s）、`20261211-123515-775352`（56s）均返回主界面 (`主界面恢复状态: True`)。
- **既有已通过日活回归 (`ALREADY-DONE`)**:
  - `sign`（签到）: `20261211-113413-785757`（30s，`Home=True`）
  - `like`（好友点赞）: `20261211-113553-517811`（36s，`Home=True`）
  - `penny`（潘妮秘宝）: `20261211-113730-884458`（54s，`ALREADY-DONE`，`Home=True`）

### 4.2 原失败日活与免广告卡独立子任务实机结果

| 任务 / 子任务 | Run ID | 结果分类 | 实机观测证据与说明 |
|---|---|---|---|
| **植物探险 (`explore`)** | `20261211-082559-879135` | **PASS** | 耗时 5m58s，完成全世界遍历与奖励领取（金币 +10,200），正常返回主界面 |
| **旅行原木 (`wood`)** | `20261211-113911-993005` | **PASS** | 真实领取新达成任务奖励（`旅行原木_朕收下了` ×3、`旅行原木_领取宝箱` ×2），`主界面恢复状态: True`；无待领状态另于 `20261211-082458-363595`（33s）验证干净返回 |
| **免广告卡 — 每日50钻** | `20261211-083542-566115` | **PASS** | 钻石由 2,221 增至 2,271（+50），`Home=True` |
| **免广告卡 — 潘妮** | `20261211-083705-342666` | **PASS** | 1m22s 完成，`Home=True` |
| **免广告卡 — 超Z钥匙** | `20261211-083856-050218` / `20261211-114137-666374` | **PASS** | 领取超Z钥匙；修复 `免广告卡_超z钥匙_返回` 后回归 `20261211-114137-666374` 验证从 `免广告卡_超z钥匙_返回` 正常回到 `定位_在主界面` |
| **免广告卡 — 转基因** | `20261211-084122-470668` | **PASS** | 1m54s 完成 2 次转基因操作，`Home=True` |
| **免广告卡 — 红水晶** | `20261211-084345-787138` / `20261211-114403-285393` | **PASS** | 完成 3×1000 领取；修复 `返回主界面_关闭按钮` `order_by: Score` 后回归 `20261211-114403-285393`（52s）正常关闭双层弹窗回到 `定位_在主界面` |
| **碎片挑战 — 巨人危机** | `20261211-091816-110916` | **PASS** | 正常进入战斗并完成挑战结算 |
| **碎片挑战 — 邪恶入侵** | `20261211-101416-028706` | **PASS** | 4m23s，命中 `碎片挑战_钱袋子` -> `碎片挑战_完成对局__确定` -> `邪恶入侵_次数已用完`，`业务结果: PASS` |
| **刷胜场/金币 (`埃及8`)** | `20261211-104456-635874` | **PARTIAL** | 星系->埃及->第8关->`简单`->`选择你的植物` 均正常通过；受 PvZ2 第8张卡飞入动画卡顿影响停滞于 `埃及8_开始战斗(选卡)` |
| **幸运宝藏** | `20261211-105025-656018` | **SKIPPED** | 当前服务器活动列表仅开放 `戴夫杯` 与 `天宫寻宝`，无 `幸运宝藏` 入口，按未开放状态处理 |
| **创意庭院** | `20261211-110056-041794` | **BLOCKED** | 成功进入 `选择关卡 -> 我的收藏`，当前账号无收藏关卡导致前置条件缺失 |
| **活动合集 (`戴夫杯`)** | `20261211-111600-113450` | **PARTIAL** | 通过 `戴夫杯_按兵不动` 连续完成 7 轮对局直至 360s 超时，另实采结算图 `ios/evidence/universal/phase5_1/daily/dave_cup/dave_cup_settlement_1558x720.png` 并验证结算页安全退回主界面（`20261211-111419-568169`） |

### 4.3 无尽训练模式多次重开与正常过关实机验证
- **第101关连续自然重开验证 (`20261211-123046-148094`)**:
  - 使用独立训练配置 `ios/evidence/universal/phase5_1/cfg_training_restart.json`（童话世界 101 关训练模式）与临时压力作业集 `_ios_p51_restart_test`（测试后已归档并从 `assets/resource/jobs/` 删除）。
  - 实机连续完成 **3 次完整自然重开闭环**：`无尽挑战_重开计数 -> 无尽挑战_收尾重开 -> 通用_重开_暂停 -> 通用_重开 -> iOS_通用_重开_二次确认 -> 过渡恢复 -> 无尽挑战_识别开始战斗_清空卡牌 -> 切编队/神器 -> 无尽挑战_进入到局内`（`runner.log` 行 63-67、84-88、109-113；`agent.log` 记录 `第 101 关（首次），计数归位`、`表1 本关第 1 次重开`、`表1 本关第 2 次重开`）。
  - 全程 **0 次 `iOS 截图黑屏` 崩溃**，验证了黑屏淡出与选卡过渡恢复机制在真实重开链路上稳定生效。日志已归档至 `ios/evidence/universal/phase5_1/endless_restart/`。
- **训练模式正常胜利 (`继续训练`) 验证**:
  - `20261211-121531-381523`：通过 Lv100 Boss 关与 Lv101，命中 `无尽训练_继续训练 -> 无尽局内_过关_训练`。
  - `20261211-123615-577244`：使用**未修改的原版作业集 `pvz_20261210_090646_squad`** 从童话世界第 1 关运行，完整执行种植/循环/过关链路，命中 `无尽局内_继续挑战 -> 无尽训练_继续训练 -> 无尽局内_过关_训练 -> 无尽挑战_跳转_变化` 并顺利进入第 2 关选卡。日志已归档至 `ios/evidence/universal/phase5_1/endless_normal/`。
- **正赛第98关现场保护**: 本轮未触碰正赛无尽进度，留待用户启动 Phase 5.2 冻结回归验收。

---

## 5. 第149关、补给与未覆盖分支静态审计

经 `ios/tools/audit_ios_nodes.py --check-upstream` 审计（`total_nodes: 1451`, `unaudited_count: 0`）：
- **已适配核心节点**: `无尽局内_补给`、`无尽补给_神器` / `全部植物` / `橙色` / `紫色` / `蓝色` / `绿色` / `白色植物` / `能量豆` / `黄瓜` / `兜底选择`、`神器补给_确定`、`无尽训练_继续训练`、`无尽挑战_点击内部的开始挑战` 均为 `adapted` (`B:geometry`)。
- **保留 `pending-calibration`（缺实机画面，未虚构通过）**:
  - `无尽挑战_完成`（第149关/一轮结束场景，无实机 149 关结算画面）
  - `无尽补给_使用金币查看`（可选消耗金币刷新补给）
  - 7 个 `80个植物` 选卡/清卡动态节点（`无尽选卡_80个植物_*`、`清空植物_*`，仅账号植物超过80个且触发该分支时使用）
- **日常未覆盖/外部受限分支**: `埃及8` 选卡第8卡动画偶发卡顿、`幸运宝藏` 今日服务器未开放、`创意庭院` 账号无收藏关卡、`戴夫杯` 完整打满超时预算（>360s）。

---

## 6. 自动化测试与门禁执行结果

| 门禁 / 测试项 | 命令 | 结果 |
|---|---|---|
| **iOS 全量单元测试** | `.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s ios/tests -v` | **54/54 OK**（含过渡帧/黑屏负向测试、假阳性负向测试、SafetyGate 动作前阻断测试、抽屉回放与多设备边界测试） |
| **Python 字节码编译检查** | `.\.venv\Scripts\python.exe -X utf8 -m compileall -q ios agent` | **PASS (exit 0)** |
| **Android 资源完整性检查** | `.\.venv\Scripts\python.exe -X utf8 check_resource.py assets\resource` | **PASS (exit 0)** |
| **JobSet 自检门禁** | `.\.venv\Scripts\python.exe -X utf8 agent\jobset\selfcheck.py` | **PASS (exit 0)** |
| **全量节点覆盖率审计** | `.\.venv\Scripts\python.exe -X utf8 ios\tools\audit_ios_nodes.py --check-upstream` | **PASS (exit 0)**，`1451` 节点，`0` 未审计（`adapted: 576`, `reused: 366`, `verified-offline: 11`, `verified-live: 6`, `unsupported: 43`, `pending-calibration: 449`） |
| **原版资源与作业集保护** | `git diff -- agent/assets/resource/coords.json assets/resource/pipeline/ assets/resource/task/ assets/interface.json assets/resource/jobs/` | **空（无修改）**，`pvz_20261210_090646_squad.json` SHA256 = `7EC1C107FA20F95D33AA86EAAA8FE7E71814728CB15BE0A4A22FBACF3DECDDDE` |

---

## 7. 结论与后续建议

- 本轮已完成 Phase 5.1 要求的 P0 公共机制（过渡帧/黑屏生命周期、统一业务结果判定、Home 抽屉与弹窗恢复）、SafetyGate 动作前阻断、原失败日活及免广告卡 5 项独立子任务适配，并在训练模式实机验证了连续 3 次重开（0 黑屏崩溃）与原版作业集正常过关。
- 本报告不宣布「全量无人值守验收已通过」；请确认上述修复与遗留边界（`埃及8` 选卡动画、`无尽挑战_完成` 待实机第149关采样、`戴夫杯`/`创意庭院`/`幸运宝藏` 条件限制）后，进入 **Phase 5.2 冻结版本回归测试**。
