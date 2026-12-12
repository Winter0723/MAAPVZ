# MaaPVZ iOS 通用适配架构

面向 iPhone / iPadOS 的通用 `FrameSpace`（短边归一化 720p）适配架构，完整复用原版任务逻辑、作业集引擎（`JobSetLoad` / `JobSetPlan` / `JobSetFight`）与 `BatchSwipe` 调度语义，不再拼接 1280×720 画面，也不在设备控制器中混入游戏业务逻辑。

详细实测报告与设备支持矩阵见 [REPORT.md](evidence/universal/REPORT.md)。

## 五层架构

| 层级 | 模块 | 职责 |
|---|---|---|
| L1 设备控制层 | `ios/device.py`、`ios/controller.py` | USB 设备发现（`xdb`）、`IOSPlatformController` 原生 `FrameSpace` 截屏与触控、手势映射锁、Dry Run、输入耗时遥测（零业务逻辑）。 |
| L2 坐标转换层 | `ios/geometry/`（`spaces.py`、`transform.py`、`grid.py`、`anchors.py`、`layout.py`、`provider.py`） | `RawSpace` / `FrameSpace` / `ReferenceSpace` / `SemanticSpace` 显式转换，9 种配置驱动锚定策略、9×5 网格插值与单格覆盖、布局缓存与坐标提供器。 |
| L3 布局与场景层 | `ios/scenes/`（`detector.py`、`resolver.py`）、`ios/profiles/` | 基于视觉锚点的可组合场景识别（基础场景 + 弹窗叠加），未知或低置信度场景安全阻断与诊断截图。 |
| L4 平台资源适配层 | `ios/resource_adapter.py`、`ios/resources/` | iOS 安全保护（防误购/付费次数/存档覆盖）、`ReferenceSpace -> FrameSpace` 节点几何转换、12 类几何审计。 |
| L5 原版业务逻辑层 | `agent/main.py`、`agent/actions/batch_swipe.py`、`agent/jobset/dsl.py` | Android 默认行为 100% 不变；iOS 通过环境变量 `MAAPVZ_IOS_RUNTIME_CONFIG` 注入动态坐标与内存守卫 ROI 覆盖。 |

## 候选布局族（`ios/profiles/reference.json`）

- `phone-wide`（`1558×720`）：全面屏 iPhone（当前已完成 iPhone 12 实机无尽局内截图离线校准）。
- `phone-classic`（`1280×720`）：传统 16:9 iPhone（骨架，待实机验证）。
- `tablet-mini`（`1100×720`）：iPad mini 系列（骨架，待实机验证）。
- `tablet-wide`（`1040×720`）：11 英寸 / 全面屏 iPad（骨架，待实机验证）。
- `tablet-classic`（`960×720`）：传统 4:3 iPad（骨架，待实机验证）。

## 常用命令

```powershell
# 1. 设备发现与截图
.\.venv\Scripts\python.exe -X utf8 ios\runner.py devices
.\.venv\Scripts\python.exe -X utf8 ios\runner.py shot

# 2. 启动可视化 Layout Inspector（Web 界面）
.\.venv\Scripts\python.exe -X utf8 ios\tools\layout_inspector.py serve --image ios\runs\20261210-143258-862214\before.png

# 3. 命令行场景检查 / 导出坐标 / 渲染标注 / 作业集 Dry Run
.\.venv\Scripts\python.exe -X utf8 ios\tools\layout_inspector.py check --image ios\runs\20261210-143258-862214\before.png --scene auto
.\.venv\Scripts\python.exe -X utf8 ios\tools\layout_inspector.py export-coords --width 1561 --height 720 --scene battle
.\.venv\Scripts\python.exe -X utf8 ios\tools\layout_inspector.py render --image ios\runs\20261210-143258-862214\before.png --scene battle --out ios\evidence\universal\battle_overlay.png
.\.venv\Scripts\python.exe -X utf8 ios\tools\layout_inspector.py dry-run --jobset assets\resource\jobs\pvz_20261210_090646_squad.json --image ios\runs\20261210-143258-862214\before.png --chain end

# 4. 运行单元测试与回归检查
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s ios/tests -v
.\.venv\Scripts\python.exe -X utf8 -m compileall -q ios agent
.\.venv\Scripts\python.exe -X utf8 check_resource.py assets\resource
```

## 新设备校准 SOP

1. 使用 `ios\tools\layout_inspector.py shot` 或离线截图获取目标设备横屏 720p `FrameSpace` 截图（禁止非等比拉伸）。
2. 运行 `layout_inspector.py check --image <截图>` 确认自动匹配的布局族与 `content_rect`。
3. 如实机 UI 与参考族存在差异，启动 `layout_inspector.py serve --image <截图>`：
   - 标注关键语义点与锚定策略（`left` / `right` / `top` / `bottom` / `center` / `relative`）。
   - 用 4 角点生成 9×5 网格并微调特殊格点。
   - 截取场景视觉锚点模板并验证识别分数。
4. 仅在完成真实截图核对或实机触控验证后，再将对应条目标记为 `verified-offline` 或 `verified-live`。


## Phase 5.3 USB 基准（不启动游戏）

```powershell
.\.venv\Scripts\python.exe -X utf8 ios\tools\phase5_3_usb_bench.py --samples 30
```

默认只截图。触控基准须在有人监督的无副作用横屏进行，参数见 `--help`。阶段状态与限制见 [Phase 5.3 报告](evidence/universal/PHASE5_3_TIMING_AND_GUARD_REPORT.md)。
