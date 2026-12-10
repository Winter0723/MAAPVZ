# MAAPVZ iOS Phase 4.1 独立验收、Inspector 实机工作流及无尽批量适配报告

> 分支：`ios-universal` | 日期：2026-12-10 | 基准：`ios-support-legacy`

## 一、作业集完整性核查（Pre-check #1）

- 核查对象：`assets/resource/jobs/pvz_20261210_090646_squad.json`
- 本轮开始与结束 SHA256（完全一致，Phase 4.1 期间零修改）：
  `7ec1c107fa20f95d33aa86eaaa8fe7e71814728cb15be0a4a22fbacf3decddde`
- 与 `ios-support-legacy` 差异来源核查：
  - 文件最后修改时间：`2026-12-10 20:09:38`（用户运行 `20261210-201048-745550` 前在作业集编辑器保存）。
  - 仅 **表 1（关卡 61~149）** 发生变更：`slotOrder` 新增 `card1`（`超级机枪射手`）、`endOrder` 移除双 `card8` `noint` 并在 `card7` 与 `card8` 间插入 `500ms` 等待、`endAfterAction` 由 `'sub'` 改为 `'restart'`、`endSettleMs` 由 `15000` 改为 `8000`、`bossEndAfterAction` 设为 `'sub'`/`15000`，以及对应 `compiled.normal` 三节点（`无尽挑战_收尾重开` `enabled: true`、`无尽挑战_组合动作_收尾`、`无尽挑战_进入到局内`）。
  - 代码写入审计：已扫描 `agent/` 与 `ios/` 全量 `.py`，仅 `agent/jobset/selfcheck.py` 与 `ios/tests/test_provider_and_jobset.py` 读取作业集，**没有任何代码会自动写回 `assets/resource/jobs/`**。
  - 历史实机记录核对：`20261210-192743-788290` 使用 20:09 前旧版本；`20261210-201048-745550` 使用 20:09:38 新版本。遵循要求未擅自还原用户文件。

## 二、Phase 4 独立审查与审计工具修复（含负向测试）

1. **修复跨任务 Anchor 泄漏问题**（`ios/tools/audit_ios_nodes.py`）：
   - 原版 `build_dependency_graph()` 将 `anchor` 全局合并，导致共用 `[Anchor]下一个动作` 的 `Fragment_Challenge/`、`Secret_realm/` 等 236 个非无尽节点被错误计入 `无尽挑战(beta)`，制造了「485 可达 / 257 待校准」的虚高统计。
   - 修复为**按任务作用域隔离 `local_anchors`**：真实无尽可达节点收窄为 **154**（静态 110 + Agent 动态 44）。
2. **修复字段级完整度校验**（`ios/tools/audit_ios_nodes.py`）：
   - 不再以 `name in ios_nodes` 判定完成，逐字段检查 `roi`/`target`/`begin`/`end`/`swipes`/内联 `all_of`/`any_of` 几何字段；未完全覆盖则降级为 `pending-calibration`。
3. **高风险护栏与运行时未适配提示**：
   - `ios/profiles/platform.json` 新增 `开始游戏_最新进度_云端` 与 `开始游戏_最新进度_本地` 禁用护栏（`enabled: false`）。
   - `ios/runner.py` 加载资源后调用 `ResourceAdapter.audit_task_overrides()` 输出未覆盖节点数量提示。
4. **新增负向测试**（`ios/tests/test_phase4_1_acceptance.py`，**7/7 通过**）：
   - 部分字段未适配检出、未适配 Android 固定坐标检出、越界坐标检出、缺失 Anchor 安全处理、跨任务 Anchor 隔离（确认 `Fragment_Challenge` 不再泄漏进无尽）、`reused` 节点零固定几何断言、`通用_重开` 向后兼容回退与新校准节点 MaaFW 离线回放。

## 三、Layout Inspector (`127.0.0.1:8765`) 实机工作流验证

- 启动命令：`.\.venv\Scripts\python.exe -X utf8 ios/tools/layout_inspector.py serve --host 127.0.0.1 --port 8765`
- 新增防误改与工作流接口：`preview`（保存前差异预览）、`rollback`（回退）、`batch_save`（单图批量保存）、`?scene=` 筛选，以及禁止写入 `assets/resource/` 的路径守卫。
- **实机 HTTP 闭环验证结果**：
  1. `POST /api/capture_live`：真实连接 iPhone 12 截取 `1558×720` 帧（`989.82 ms`）。
  2. `GET /api/nodes/tasks`、`GET /api/nodes?task=无尽挑战(beta)&unadapted=1`、`GET /api/nodes?search=通用_重开`：正常列出任务与原版/iOS ROI 对比（`[284,513,719,84]` vs `[680,522,198,56]`）。
  3. `POST /api/nodes/iOS_通用_重开_二次确认/test`：实机 OCR 命中 `[867, 483, 109, 33]`；`通用_重开_暂停` 模板命中 `[1495, 17, 46, 44]`。
  4. `preview -> save -> rollback -> final saved -> disconnect` 全流程通过，释放 USB 后执行 `ios/runner.py probe iOS_通用_重开_二次确认`（`ios/runs/20261210-211518-771358`）成功重载并命中 `[867, 483, 109, 33]`（`score=0.999955`）。

## 四、无尽覆盖率前后对比（Phase 4 vs Phase 4.1）

| 指标（无尽可达节点） | Phase 4（修复前） | Phase 4.1（修正+批量校准后） | 说明 |
|---|---:|---:|---|
| 无尽可达节点总数 | 485（含跨任务泄漏） | **154** | 静态 110 + Agent 动态 44 |
| `reused` | 95 | **45** | 纯业务/无固定坐标，零几何字段 |
| `adapted` | 109 | **77** | 全字段完成 iOS ReferenceSpace 适配 |
| `verified-offline` | 10 | **11** | 真实截图 MaaFW 回放通过 |
| `verified-live` | 6 | **6** | 第 85/86 关正赛实机验证通过 |
| `pending-calibration` | 257 | **7** | 仅剩 7 个缺真实 iOS 截图（见 `ENDLESS_PENDING_BY_SCENE.md`） |
| `blocked` | 0 | **0**（重开实机闭环受存档冲突阻塞） | 见第五节 |
| `unsupported` | 8 | **8** | 渠道服悬浮球等 Android 专属节点 |

- 场景归类与批量校准文档：`ios/evidence/universal/ENDLESS_PENDING_BY_SCENE.md`（本轮基于已有真实截图新校准 `定位_特殊界面_局内_退出关卡` 与 `无尽挑战_方案2_失败后继续`，均通过 MaaFramework 离线回放）。

## 五、训练模式自然重开链实机闭环阻塞说明

- 为保护正赛第 96 关进度，本轮重启 PVZ2 准备进入**训练模式**执行 `无尽挑战_收尾重开 -> 通用_重开_暂停 -> 通用_重开 -> iOS_通用_重开_二次确认 -> [Anchor]下一个动作` 实机闭环。
- 重启后游戏弹出 **`本地和云端的进度不同`**（`ios/runs/20261210-211856-619926/last-frame.png`：云端 `12/10 20:12 第5205天` vs 本地 `12/10 21:17 第5205天`，金币/钻石/植物/装扮数量一致）。
- 遵循安全铁律，**未擅自点击任何存档覆盖按钮**，需请用户手动点击「使用本地进度」并进入主界面或训练模式后，再放行完整自然重开链的真机闭环测试。

## 六、最终门禁结果

| 门禁命令 | 结果 | 详情 |
|---|---|---|
| `.\.venv\Scripts\python.exe -X utf8 ios/tools/audit_ios_nodes.py --check-upstream` | **PASS** | 1,443 节点，0 解析错误，0 `unaudited`，0 失效覆盖 |
| `.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s ios/tests -v` | **38/38 PASS** | 含 Phase 4.1 7 项负向与独立验收测试 |
| `.\.venv\Scripts\python.exe -X utf8 -m compileall -q ios agent` | **PASS** | exit 0 |
| `.\.venv\Scripts\python.exe -X utf8 check_resource.py assets\resource` | **PASS** | exit 0 |
| `.\.venv\Scripts\python.exe -X utf8 agent\jobset\selfcheck.py` | **PASS** | 全部通过，exit 0 |
| `git diff ios-support-legacy -- agent/assets/resource/coords.json assets/resource/pipeline/` | **PASS** | 0 行差异 |
| `assets/resource/jobs/pvz_20261210_090646_squad.json` SHA256 核对 | **PASS** | `7ec1c107fa20f95d33aa86eaaa8fe7e71814728cb15be0a4a22fbacf3decddde`（本轮零修改） |
