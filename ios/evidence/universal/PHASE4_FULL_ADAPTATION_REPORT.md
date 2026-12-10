# MAAPVZ iOS Phase 4：全量 Pipeline 节点迁移、条件分支覆盖与鲁棒性报告

> 分支：`ios-universal` | 日期：2026-12-10 | 目标设备：iPhone 12 (`2532×1170` -> `1558×720`) + 跨设备通用架构

## 一、P0：收尾重开链根因定位与修复

### 1. 真实失败根因（来自 `ios/runs/20261210-201048-745550`）
- `通用_重开_暂停` 点击右上角暂停 `(1518, 56)` 后成功弹出暂停窗口（`35-通用_重开.png`）。
- 原版 `通用_重开`（`General_action/01_General_actions.json`）在 iOS 端缺少覆盖，仍使用 Android ROI `[284, 513, 719, 84]`；虽幸运命中了 `重新开始` `(725, 544, 108, 32)`，但 **iOS PVZ2 点击暂停面板的「重新开始」后还会弹出二次确认弹窗**（`重新开始本关？` / `你确定想要重新开始这一关卡吗？`，紫色「重新开始」位于 `[854..986, 472..524]`，`error.png`）。
- 原版 `通用_重开` 的 `next` 直接指向 `["[Anchor]下一个动作"]`（即 `无尽挑战_识别开始战斗_清空卡牌`），导致在二次确认弹窗前等待 100s 超时失败（`任务未到达预期结束节点`）。

### 2. 修复方案与离线 MaaFramework 实图验证
- `ios/profiles/phone-wide/scenes/pause.json`：新增 `pause_restart_confirm` (`[920, 498]`) 与 `pause_restart_confirm_roi` (`[845, 464, 155, 68]`, `strategy: "center"`)。
- `ios/resources/pipeline/general.json`：独立迁移 `General_action/` 节点，包含 `通用_重开_暂停`、`通用_重开`（`[680, 522, 198, 56]`, `next: ["iOS_通用_重开_二次确认", "[Anchor]下一个动作"]`）、`iOS_通用_重开_二次确认`（`OCR: ["重新开始"]`, `roi: [845, 464, 155, 68]`, `next: ["[Anchor]下一个动作", "iOS_通用_重开_二次确认"]`），以及 `通用_点波`、`通用_加速`、`通用_无尽_识别结算`、`通用动作_局内_二倍速`。
- **MaaFramework 离线回放实证**（`test_real_maafw_offline_branch_replays`）：
  - `无尽挑战_收尾重开`、`通用_重开_暂停` 在 `33-无尽挑战_收尾重开.png` 命中 `(1494, 16, 46, 44)`。
  - `通用_重开` 在 `35-通用_重开.png` 命中 `(723, 544, 110, 32)`。
  - `iOS_通用_重开_二次确认` 在 `35-通用_重开.png` 无误触发（`hit=False`），在 `error.png` 精确命中 `(867, 483, 109, 33)`。
- **JobSet 重开计数**：`_special_restart_tick` 单元测试验证重开计数递增与达阈值换表逻辑正确。
- **实机保护**：当前连接的 iPhone 12 停留在正赛第 96 关「重新开始本关？」确认弹窗（`ios/runs/20261210-203344-604960/before.png`），遵循安全原则未擅自点击确认/退出正赛。

## 二、P1 & P2：全量节点索引、依赖图与统一适配注册

- 审计工具：`ios/tools/audit_ios_nodes.py`（支持 JSONC 注释与尾逗号，114 个原版 Pipeline 文件 **0 解析错误**）。
- 覆盖统计（详见 `NODE_COVERAGE_REPORT.md` / `node_coverage.json` / `node_coverage.csv`）：
  - 节点总数：**1,443**，未审计（`unaudited`）：**0**（100% 完成分类）。
  - 状态分布：`reused: 381`、`adapted: 269`、`verified-offline: 10`、`verified-live: 6`、`unsupported: 43`、`pending-calibration: 734`。
  - 类别分布：`A:reused: 381`、`B:geometry: 100`、`C:ios_resource: 13`、`D:agent_platform: 143`、`E:platform_specific: 72`、`F:pending_calibration: 734`。
  - 无尽可达节点：**485**（`reused: 95`、`adapted: 109`、`verified-live: 6`、`verified-offline: 10`、`unsupported: 8`、`pending-calibration: 257`）。
- `ios/resource_adapter.py` 升级：
  - 新增 `_loads_jsonc`、MultiSwipe (`swipes`) 与 `all_of`/`any_of` 内联几何转换，严格跳过字符串节点引用与 `roi_offset`/`target_offset`。
  - 新增 `audit_task_overrides()` 用于检测可达节点中仍残留未适配 Android 固定坐标的节点。
- `ios/profiles/node_registry.json`：统一登记已校准节点的 `verified-live` / `verified-offline` 证据与说明。
- 新增已校准覆盖：`无尽挑战_战前动作_*`（5 个暂停面板开关/继续）、`无尽挑战_149点击开始挑战`、`无尽挑战_确认已返回`、`无尽挑战_计数重复次数`、`无尽挑战_结束或循环_返回`、`无尽挑战_重置*`（3 个）、`定位_全局_服务器通讯中`、`导航_点击竞技`。
- 高风险护栏：云端/本地存档冲突节点（`开始游戏_使用云端进度`、`开始游戏_使用本地进度`、`开始游戏_存档覆盖`、`开始游戏_最新进度`）在 `ios/profiles/platform.json` 保持 `enabled: false`。

## 三、P3：调试日志、失败诊断包与 Layout Inspector 节点校准模式

- `ios/tasks.py` & `ios/runner.py`：
  - 修复 `BatchSwipe_MultiSwipe` 等内部子动作触发 `Node.Action.Starting` 时 `detail.name == ""` 导致的 `[ios] 节点 ` 空行日志问题，不再对空节点名调用 `get_node_object("")`。
  - 新增 `--log-level info|debug|trace`，并在任务失败时自动生成 `failure_report.json`（含最近节点轨迹与候选 ROI）与 `failure_roi_overlay.png`（FrameSpace ROI 可视化框）。
- `ios/tools/layout_inspector.py`：
  - 新增节点级校准模式 Web UI（按任务/未适配/缺少实机验证筛选、画框标定 ROI、OCR/模板实时测试、一键保存至 `ios/resources/pipeline/*.json` 与 `node_registry.json`）。
  - 新增 API：`/api/nodes/tasks`、`/api/nodes`、`/api/nodes/<name>`、`/api/nodes/<name>/test`、`/api/nodes/<name>/save`，及 CLI `audit-nodes`。

## 四、P4 & P5：门禁与回归测试结果

| 门禁 | 结果 | 说明 |
|---|---|---|
| `ios/tools/audit_ios_nodes.py --check-upstream` | **PASS** | 1,443 节点，0 解析错误，0 `unaudited`，0 失效覆盖 |
| `unittest discover -s ios/tests -v` | **31/31 PASS** | 含 Phase 4 全量审计、多分辨率越界、NodeLog 诊断、Inspector API 与 MaaFW 离线分支回放 |
| `compileall -q ios agent` | **PASS** | exit 0 |
| `check_resource.py assets\resource` | **PASS** | exit 0 |
| `agent\jobset\selfcheck.py` | **PASS** | 全部通过，exit 0 |
| Android 原版坐标与 Pipeline 零修改检查 | **PASS** | `agent/assets/resource/coords.json` 与 `assets/resource/pipeline/` 零 diff（`pvz_20261210_090646_squad.json` 为用户本轮前自行在编辑器调整） |

## 五、待实机校准与后续建议

1. **待实机校准**：`pending-calibration` 节点（734 个，其中无尽 257 个，主要集中在 80 选卡列表、补给稀有度分支、双人对决、秘境、创意庭院、活动与星系导航），后续可直接在 Layout Inspector 节点校准模式中逐批框选实机截图并保存，无需修改通用引擎代码。
2. **建议下一步实机动作**：请用户确认是否可在当前第 96 关「重新开始本关？」弹窗或进入训练模式后，实机放行点击一次紫色「重新开始」以完成 `通用_重开 -> iOS_通用_重开_二次确认 -> 无尽挑战_识别开始战斗_清空卡牌` 的真机闭环验证。
