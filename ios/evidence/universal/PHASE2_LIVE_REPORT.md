# MAAPVZ iOS 通用适配第二阶段：实机闭环验证报告

**测试设备**：iPhone 12（UDID `00008101-000A09283A09001E`，原始横屏 `2532×1170`，720p `FrameSpace` `1558×720`）  
**测试环境**：Windows 10/11 + Python 3.12.10 + MaaFramework `v5.16.1` + XDB USB  
**测试关卡**：无尽挑战「兔子洞仙境」第 83 关（完成过关结算）与第 84 关（`pvz_20261210_090646_squad.json` 单次链完整实机运行）

---

## 一、第一轮代码审查发现与修复的架构问题

1. **L4 Pipeline 覆盖补齐（[platform.json](../../profiles/platform.json)、[endless.json](../../resources/pipeline/endless.json)）**：
   - 修复 `点击登录_开始游戏` 残留的 `1280×720` ROI，补齐 `无尽挑战_进入到局内(_boss)`、`无尽挑战_局内识别boss关`、`无尽挑战_收尾重开`、`通用_重开_暂停`、`无尽挑战_识别开始战斗`、`无尽挑战_选取植物_开始战斗`、`无尽挑战_识别开始战斗_清空卡牌`、`无尽局内_恭喜过关`、`无尽局内_继续挑战(_守卫)`、`无尽训练_继续训练` 的 `1558×720` `ReferenceSpace` 覆盖。
2. **`BatchSwipe` 链中动态坐标同步与 `layout_safe` 安全门禁（[batch_swipe.py](../../../agent/actions/batch_swipe.py)、[provider.py](../../geometry/provider.py)、[runner.py](../../runner.py)）**：
   - 新增 `layout_safe` 标志：第 83 关过关弹出未校准的 `恭喜过关` 结算界面时，`SceneResolver` 自动输出 `layout_safe=false` 并保存诊断图，`BatchSwipe` 实机成功阻止盲目固定坐标点击（`agent.log` 记录 `已阻止盲目固定坐标动作`）。
   - 在 `BatchSwipe._watch_check()` 截图后及 `_get_coord()` 缺失重试时触发 `_reload_runtime_coords_if_changed()`，不增加 `「」` 无间隔块内的任何延迟或截图。
3. **Agent 工作目录切换导致的相对路径失效修复（[runner.py](../../runner.py)、[main.py](../../../agent/main.py)）**：
   - 实机联调发现 `agent/main.py` 启动后会 `os.chdir(agent/)`，若 `MAAPVZ_IOS_RUNTIME_CONFIG` 为相对路径会导致 `BatchSwipe` 找不到坐标表；已在 `Session.__init__` 与 `agent/main.py` 中统一解析为绝对路径。
4. **锚点匹配加速与瞬态遮挡保持（[anchors.py](../../geometry/anchors.py)、[detector.py](../../scenes/detector.py)、[resolver.py](../../scenes/resolver.py)）**：
   - 实现粗到精 NCC 匹配与 `preferred_base` 快速路径，`SceneResolver` 热解析由 `83.59 ms` 降至 `34.85 ms`（`LayoutProvider` 缓存命中 `0.0079 ms`）。
5. **Layout Inspector 实机单连接复用（[layout_inspector.py](../../tools/layout_inspector.py)）**：
   - 新增可复用连接句柄与 `/api/disconnect`，实测 `/api/capture_live`（`200 OK`, `880.63 ms`, `[1558, 720]`）与 `/api/disconnect`（`200 OK`）正常。

---

## 二、局内坐标与场景校准状态矩阵

| 类别 | 项目 | 状态 | 实机验证证据 |
|---|---|---|---|
| 场景 | `selection`（选卡界面） | `verified-live` | `SceneResolver` `conf=1.0`，`开始战斗` OCR 识别并点击进入第 83/84 关 |
| 场景 | `battle`（无尽战斗） | `verified-live` | `SceneResolver` `conf=1.0`，能量豆 `TemplateMatch` 命中 `Rect(740,658,44,49)` |
| 场景 | `pause`（暂停弹窗） | `verified-live` | `暂停 (1520,39) -> pause_title conf=1.0 -> 继续 (985,550)` 恢复战斗 |
| 场景 | `settlement`（过关结算） | `verified-live` | 第 83 关过关自动捕获并裁剪 `settlement_title.png`，`继续挑战` OCR 点击进入第 84 关 |
| 卡槽 | 第 2、3、4、5、7 槽位 | `verified-live` | 实机拖拽种植后阳光与剩余数量同步扣减、植物落地中心准确 |
| 卡槽 | 第 1、6、8 槽位 | `verified-offline` | 叠加图对位准确；第 8 槽飓风甘蓝在冷却/占格条件下已验证调度 |
| 卡槽 | 槽 1–8 形态切换按钮 | `unverified` | 当前阵容卡面无形态切换图标，保持 `unverified` |
| 地图 | 9×5 网格（含 `(5,3)`、`(7,1)`、`(8,3)`、`(9,5)` 等） | `verified-live` | [01_battle_live_grid45.png](phase2_live/01_battle_live_grid45.png) + 第 84 关整阵实机种植 |
| 工具 | 能量豆 `(758,682)` / 铲子 `(1504,675)` / 加速 `(1449,39)` / 暂停 `(1520,39)` / 下一波 `(1504,219)` | `verified-live` | 能量豆喂豆光效、加速按钮切换、暂停弹窗、下一波点击均实机生效 |
| 神器 | 神器主按钮 `(1027,676)` | `verified-offline` | 实机中充能 `0/50` 未满，未弹出选择面板；葫芦大/中/小保持 `simulated`，相机复制/粘贴保持 `unverified` |

---

## 三、多路径触控一致性与 `BatchSwipe` 实机性能

- **6 路径对照**：原生 `IOSController.post_swipe`（`204.99 ms`）、`IOSPlatformController.swipe`（`140.44 ms`）、`LayoutProvider` 语义解析、`MaaFramework` 节点 OCR/TemplateMatch、`AgentServer + BatchSwipe` 语义键、原版 `JobSet` 编译链均统一使用 `1558×720` `FrameSpace`，**无二次缩放、无偏移错位**。
- **`noint` 无间隔实机遥测**（`「魔音甜菜 -> 9_3; 飓风甘蓝 -> 8_2; 飓风甘蓝 -> 8_4」`）：
  - 魔音甜菜：`device_ms = 144.97 ms`（实机触发音波冲击）
  - 飓风甘蓝 #1：`device_ms = 137.17 ms`，**`gap_from_prev_ms = 0.94 ms`**
  - 飓风甘蓝 #2：`device_ms = 138.27 ms`，**`gap_from_prev_ms = 0.72 ms`**
  - 应用层保持 **0 ms 额外等待**，仅存在 `< 1 ms` 的 Python/IPC 调度开销。
- **原版作业集 `pvz_20261210_090646_squad.json` 第 84 关端到端实机结果**：
  - 完整执行 `JobSetLoad(起始关卡=84) -> 继续挑战 -> 开始战斗 -> 进入到局内 -> 30 段单次链(260 次控制器底层事件) -> 重开计数 -> 组合动作_循环`：
    - `post_click`（7 次）：平均 `62.36 ms`（`51.45–104.57 ms`）
    - `post_swipe`（33 次）：平均 `145.60 ms`（`138.00–150.94 ms`）
    - 5 指 `MultiSwipe` 扫阳光（20 次 `touch_down` / 180 次 `touch_move` / 20 次 `touch_up`）：平均 `0.31–0.38 ms/事件`
  - **边界说明**：测试在进入 `组合动作_循环` 后达到 65s 脚本限时结束，尚未覆盖最后一波僵尸头像自动触发 `收尾链` 的自然等待；旧版 `ios-support` 无同口径逐事件遥测记录，故不做虚构性能对比。

---

## 四、实机证据文件

- [01_battle_live_overlay.png](phase2_live/01_battle_live_overlay.png) · [01_battle_live_grid45.png](phase2_live/01_battle_live_grid45.png)
- [02_pause_popup_frame.png](phase2_live/02_pause_popup_frame.png) · [03_after_resume_frame.png](phase2_live/03_after_resume_frame.png)
- [p5_before.png](phase2_live/path5_run/p5_before.png) · [p5_after.png](phase2_live/path5_run/p5_after.png)（能量豆喂豆 + 魔音甜菜实机生效）
- [05-无尽挑战_进入到局内.png](phase2_live/jobset_live_e2e/05-无尽挑战_进入到局内.png) · [11-无尽挑战_组合动作_循环.png](phase2_live/jobset_live_e2e/11-无尽挑战_组合动作_循环.png)（第 84 关完整单次链布阵）

## 五、后续建议

1. 在神器充能满（`50/50`）状态下采集 `葫芦` 与 `相机` 弹窗全帧截图，将 `artifact_popup` 从 `simulated`/`unverified` 升级为 `verified-live`。
2. 完整等待一局最后一波触发 `无尽挑战_收尾 -> 组合动作_收尾`，验证局内自动收尾与跨关循环。
