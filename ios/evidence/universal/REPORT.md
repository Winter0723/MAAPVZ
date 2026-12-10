# MAAPVZ iOS 通用适配架构重构报告

## 一、架构总览

本轮在独立分支 `ios-universal`（已通过 `ios-support-legacy` 保留原 `ios-support` @ `c5997b4`）上完成五层通用适配架构重构：

1. **L1 设备控制层**（[device.py](../../device.py)、[controller.py](../../controller.py)）：
   - 原生 `IOSController` 启用 `short_side=720`，`IOSPlatformController` 对上层设置 `set_screenshot_use_raw_size(True)`，完整透传 `W×720` `FrameSpace` 画面与触控，彻底消除 1280×720 拼接与双重缩放。
   - 移除旧 `VirtualController` 中 `gourd_targets`、`_gourd_pending` 等所有游戏业务逻辑；增加横屏校验、边界校验、按触点锁定的手势映射、Dry Run 记录与调度/设备耗时遥测。
2. **L2 坐标转换层**（[spaces.py](../../geometry/spaces.py)、[transform.py](../../geometry/transform.py)、[grid.py](../../geometry/grid.py)、[anchors.py](../../geometry/anchors.py)、[layout.py](../../geometry/layout.py)、[provider.py](../../geometry/provider.py)）：
   - 显式区分 `RawSpace`、`FrameSpace`、`ReferenceSpace`、`SemanticSpace`。
   - 配置驱动支持 `relative`、`left`、`right`、`top`、`bottom`、`center`、`local`、`grid`、`detected` 九种定位策略，所有可逆策略跨 17 种归一化宽度（`960`–`1565`）及未知宽度往返误差 `< 1px`。
3. **L3 布局与场景层**（[detector.py](../../scenes/detector.py)、[resolver.py](../../scenes/resolver.py)、[reference.json](../../profiles/reference.json)）：
   - 支持基础场景与叠加弹窗组合（如 `battle + artifact_popup`）；稳定时缓存 `LayoutSnapshot`，未知或低置信度场景阻断固定坐标点击并保存诊断图。
4. **L4 平台资源适配层**（[resource_adapter.py](../../resource_adapter.py)、[endless.json](../../resources/pipeline/endless.json)）：
   - 保留 `platform.json` 安全保护；对 `assets/resource/pipeline` 执行 12 类几何审计。
5. **L5 原版业务逻辑层**（[main.py](../../../agent/main.py)、[dsl.py](../../../agent/jobset/dsl.py)、[batch_swipe.py](../../../agent/actions/batch_swipe.py)）：
   - 通过环境变量 `MAAPVZ_IOS_RUNTIME_CONFIG` 向 Agent 注入动态坐标与内存守卫 ROI 映射；未设置该变量时 Android 路径与行为 100% 不变。

### L4 原始 Pipeline 几何审计（`assets/resource/pipeline`）

| 审计类别 | 命中节点/字段数 | 处理策略 |
|---|---|---|
| `roi` | 633 | 由 iOS 独立覆盖层按策略从 `ReferenceSpace` 解析到 `FrameSpace` |
| `target` | 54 | 同上 |
| `target_offset` | 35 | 相对偏移，禁止无差别缩放 |
| `roi_offset` | 0 | 相对偏移，禁止无差别缩放 |
| `swipe_begin` / `swipe_end` | 210 / 213 | 仅对已适配 iOS 覆盖节点转换 |
| `multiswipe` | 1 | 保留 Maa 5.16.1 触点 0..4 与 10ms 整数倍约束 |
| `custom_action_param` | 140 | 按语义键或动态注入解析 |
| `batch_swipe_dsl` | 21 | 语义键由 `CoordinateProvider` 注入 |
| `guard_roi` | 0（固化在作业集 `compiled` 串内） | 通过 `guard_roi_map` 在 `BatchSwipe` 内存中映射，不修改原作业集文件 |

## 二、iPhone 12 无尽战斗校准结果

基于 iPhone 12 真实 `1558×720` 战斗截图（`ios/runs/20261210-143258-862214/before.png`）与选卡截图（`ios/runs/20261210-143248-450541/before.png`）完成校准，共解析 **86 个语义坐标**与 **17 个识别 ROI**：

- **1–8 号植物卡槽**：`x=148`，`y=118, 189, 260, 331, 402, 473, 544, 615`（`left` 锚定，`verified-offline`）；形态切换按钮当前截图无对应植物，标记 `unverified`。
- **9×5 地图网格**（`格子{col}_{row}`，列在前行在后）：四角 `tl=(591,154)`、`tr=(1326,154)`、`bl=(591,586)`、`br=(1326,586)`，`verified-offline`。
- **工具与神器**：能量豆 `(758, 682)`、铲子 `(1504, 675)`、神器主按钮 `(1027, 676)`（`verified-offline`）；葫芦小/中/大体型标记 `simulated`（待葫芦全帧弹窗截图核验）；相机复制/粘贴无实机弹窗截图，严格标记 `unverified`。
- **局内按钮**：加速 `(1449, 39)`、暂停 `(1520, 39)`、下一波 `(1504, 219)`（`verified-offline`）；暂停弹窗继续/重开标记 `unverified`。
- **可视化证据**：
  - [battle_overlay.png](battle_overlay.png)（卡槽、网格、工具、按钮、ROI 总览）
  - [battle_grid_45.png](battle_grid_45.png)（45 格带标签中心核验）
  - [dry_run_end_chain.png](dry_run_end_chain.png)（`pvz_20261210_090646_squad.json` 收尾链轨迹，`魔音甜菜` + 两颗 `飓风甘蓝` 在 `「」` 块内保持 `0ms` 应用层额外等待）

## 三、设备支持矩阵

| 布局族 | 参考尺寸 | 状态 | 说明 |
|---|---|---|---|
| `phone-wide` (iPhone 12) | `1558×720` | `verified-offline` / USB 连接 `verified-live` | USB/XDB/720p 截屏与竖屏拦截已实机验证；战斗坐标已在真实 `1558×720` 截图完成标注与 Dry Run（真机当前处于 iOS 桌面，未强行入局触控） |
| `phone-wide` (其他全面屏 iPhone) | `1559`–`1565×720` | `simulated` | 通过统一映射引擎生成坐标，待对应机型实机验证 |
| `phone-classic` | `1280×720` | `simulated` / `unverified` | 已通过跨尺寸数学与坐标导出测试，无实机截图 |
| `tablet-mini` | `1100×720` | `simulated` / `unverified` | 同上 |
| `tablet-wide` | `1040×720` | `simulated` / `unverified` | 同上 |
| `tablet-classic` | `960×720` | `simulated` / `unverified` | 同上 |

## 四、性能测试

| 指标 | 新架构实测 | 说明 |
|---|---|---|
| iPhone 12 原始截图 (`2532×1170`) | `205.8 ms` | `device.capture_once(raw=True)` |
| iPhone 12 720p 截图 (`1558×720`) | `170.8 ms` | `device.capture_once(raw=False)` |
| `LayoutProvider.resolve`（冷 / 缓存命中） | `0.894 ms` / `0.0076 ms` | 稳定场景下连续动作零重复解析 |
| `SceneResolver.resolve`（冷 / 暖） | `86.227 ms` / `83.59 ms` | 仅在 `screencap()` 时触发，连点/连滑期间耗时 `0 ms` |
| `IOSPlatformController` Dry Run 单步/连续间隔 | `0.0002–0.001 ms` / `0.0062–0.0121 ms` | `「」` 块内无额外应用层等待 |

## 五、测试与回归结论

- `.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s ios/tests -v`：16 项全部通过（含 17+ 宽度可逆性、场景叠加与安全阻断、手势锁、Inspector Flask API、子进程 Agent 注入与 `noint` 0ms 间隔验证）。
- `.\.venv\Scripts\python.exe -X utf8 -m compileall -q ios agent`：通过。
- `.\.venv\Scripts\python.exe -X utf8 check_resource.py assets\resource`：通过。
- `.\.venv\Scripts\python.exe -X utf8 agent\jobset\selfcheck.py`：全部通过。
- `git diff -- agent/assets/resource/coords.json assets/resource/pipeline/ assets/resource/jobs/`：无任何改动。

## 六、遗留缺口与下一阶段建议

1. 在真机进入无尽训练模式后，补充采集 `pause`、`settlement`、`artifact_popup`（葫芦/相机）全帧 `1558×720` 截图并完成实机单点/滑动与收尾链实测，将 `phone-wide` 升级为 `verified-live`。
2. 收集 16:9 iPhone 与各尺寸 iPad 的真实游戏截图，替换当前 `simulated` 骨架为实测校准数据。
