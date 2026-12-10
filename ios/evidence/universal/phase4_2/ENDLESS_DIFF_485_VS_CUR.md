# 无尽挑战节点覆盖率 485 -> 171 差异核查说明

## 一、原 485 个节点中被排除的 331 个非无尽节点来源

原 Phase 4 `audit_ios_nodes.py` 将 `anchor` 全局合并，导致共用 `[Anchor]下一个动作` 的其他任务分支被误拉入 `无尽挑战(beta)`：

| 来源目录 | 误计入节点数 | 原因说明 |
|---|---:|---|
| `Fragment_Challenge/` | 224 | 碎片挑战关卡通过 `[Anchor]下一个动作` 泄漏 |
| `Secret_realm/` | 84 | 时空秘境关卡通过 `[Anchor]下一个动作` 泄漏 |
| `get_gold_coins/` | 12 | 刷胜场/金币关卡通过 `[Anchor]下一个动作` 泄漏 |
| `pos/` | 6 | 仅上述三个非无尽任务用到的定位节点 |
| `General_action/` | 5 | 仅上述三个非无尽任务用到的通用动作 |
| **合计排除** | **331** | **全部为跨任务 Anchor 泄漏，非无尽真实可达节点** |

## 二、Phase 4.2 补回的 17 个真实无尽节点

修复 `option.pipeline_override` 顶层解析（覆盖 `无尽挑战_打几轮` 等 `input` 选项）并将 `assets/resource/pipeline/Endless_ref/` 全部节点与 `寻找植物_滑动` / `滑回最顶上` 纳入审计后，真实无尽可达节点共 **171** 个（静态 117 + Agent 动态 54），`Endless_ref/` 121 个节点 **100% 纳入**。

## 三、全部 8 个 `unsupported` 节点合理性审查

| 节点名称 | 来源文件 | 所属功能 | 触发条件 | 不支持原因 | 是否影响无尽完整功能 |
|---|---|---|---|---|---|
| `点击登录_寻找悬浮球` | `star_game/star_game_ref_v0.json` | 渠道服悬浮球关闭 | Android 渠道服登录 | iOS 无 Android 渠道服悬浮窗 | 否 |
| `悬浮球关闭方式_4399` / `_隐藏` | `star_game/01star_game_close_ball.json` | 4399 悬浮球 | Android 4399 渠道服 | iOS 无此 SDK | 否 |
| `悬浮球关闭方式_华为` / `_隐藏` | `star_game/01star_game_close_ball.json` | 华为悬浮球 | Android 华为渠道服 | iOS 无此 SDK | 否 |
| `悬浮球关闭方式_小米` / `_隐藏` | `star_game/01star_game_close_ball.json` | 小米悬浮球 | Android 小米渠道服 | iOS 无此 SDK | 否 |
| `无尽挑战_编辑作业集` | `Endless_ref/Endless_html_ref.json` | 唤醒本地编辑器 | 调用 `OpenJobEditor` | iOS CLI/无头运行无需弹桌面浏览器编辑 | 否（直接加载本地作业集） |
