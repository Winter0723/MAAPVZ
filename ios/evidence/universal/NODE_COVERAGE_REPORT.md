# MAAPVZ iOS 全量 Pipeline 节点覆盖率报告

## 一、总体统计

- 原版 + iOS 节点总数：**1453**（JSONC 解析错误：0）
- 未审计节点数（`unaudited`）：**0**
- 审计完成率：**100.00%**

### 按状态分布

| 状态 | 数量 | 占比 |
|---|---:|---:|
| `adapted` | 585 | 40.3% |
| `pending-calibration` | 442 | 30.4% |
| `reused` | 366 | 25.2% |
| `unsupported` | 43 | 3.0% |
| `verified-live` | 6 | 0.4% |
| `verified-offline` | 11 | 0.8% |

### 按适配类别分布

| 类别 | 数量 |
|---|---:|
| `A:reused` | 366 |
| `B:geometry` | 398 |
| `C:ios_resource` | 30 |
| `D:agent_platform` | 143 |
| `E:platform_specific` | 74 |
| `F:pending_calibration` | 442 |

## 二、无尽挑战 & 通用节点统计

- 无尽可达节点总数：**181** -> {'adapted': 112, 'pending-calibration': 2, 'reused': 42, 'unsupported': 8, 'verified-live': 6, 'verified-offline': 11}
- `General_action/` 节点总数：**113** -> {'adapted': 13, 'pending-calibration': 24, 'reused': 73, 'unsupported': 1, 'verified-offline': 2}

## 三、各任务覆盖明细

| 任务 | 可达节点 | reused | adapted | verified-offline | verified-live | pending-calibration | unsupported |
|---|---:|---:|---:|---:|---:|---:|---:|
| dbug（不要开启） | 1 | 0 | 0 | 0 | 0 | 1 | 0 |
| 免广告卡 | 99 | 30 | 61 | 1 | 0 | 0 | 7 |
| 关闭游戏 | 18 | 3 | 0 | 0 | 0 | 0 | 15 |
| 创意庭院 | 150 | 38 | 44 | 1 | 0 | 59 | 8 |
| 刷胜场/金币(beta) | 131 | 32 | 58 | 1 | 0 | 33 | 7 |
| 双人对决 | 85 | 47 | 0 | 0 | 0 | 38 | 0 |
| 好友点赞 | 60 | 14 | 38 | 1 | 0 | 0 | 7 |
| 小工具 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 幸运宝藏(beta) | 68 | 16 | 43 | 1 | 0 | 1 | 7 |
| 开始登录 | 83 | 21 | 36 | 1 | 0 | 1 | 24 |
| 旅行原木(beta) | 63 | 17 | 38 | 1 | 0 | 0 | 7 |
| 无尽挑战(beta) | 127 | 36 | 74 | 4 | 3 | 2 | 8 |
| 无尽挑战(beta)[Agent动态] | 54 | 6 | 38 | 7 | 3 | 0 | 0 |
| 日志清理 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| 时空秘境(beta) | 216 | 51 | 104 | 4 | 3 | 47 | 7 |
| 植物探险(beta) | 180 | 37 | 135 | 1 | 0 | 0 | 7 |
| 活动合集 | 75 | 20 | 46 | 1 | 0 | 1 | 7 |
| 潘妮秘宝(beta) | 74 | 14 | 52 | 1 | 0 | 0 | 7 |
| 碎片挑战(beta) | 351 | 98 | 241 | 1 | 0 | 3 | 8 |
| 签到 | 58 | 15 | 35 | 1 | 0 | 0 | 7 |

## 四、无尽可达但待实机校准节点清单（共 2 个）

| 节点名 | 来源文件 | 几何字段 | 说明 |
|---|---|---|---|
| `无尽挑战_完成` | `assets/resource/pipeline/Endless_ref/03_Endless_fight/0300Endless_fight.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `无尽补给_使用金币查看` | `assets/resource/pipeline/Endless_ref/04_Endless_Supply.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
