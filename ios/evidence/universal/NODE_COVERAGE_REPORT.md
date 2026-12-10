# MAAPVZ iOS 全量 Pipeline 节点覆盖率报告

## 一、总体统计

- 原版 + iOS 节点总数：**1443**（JSONC 解析错误：0）
- 未审计节点数（`unaudited`）：**0**
- 审计完成率：**100.00%**

### 按状态分布

| 状态 | 数量 | 占比 |
|---|---:|---:|
| `adapted` | 274 | 19.0% |
| `pending-calibration` | 728 | 50.5% |
| `reused` | 381 | 26.4% |
| `unsupported` | 43 | 3.0% |
| `verified-live` | 6 | 0.4% |
| `verified-offline` | 11 | 0.8% |

### 按适配类别分布

| 类别 | 数量 |
|---|---:|
| `A:reused` | 381 |
| `B:geometry` | 104 |
| `C:ios_resource` | 13 |
| `D:agent_platform` | 143 |
| `E:platform_specific` | 74 |
| `F:pending_calibration` | 728 |

## 二、无尽挑战 & 通用节点统计

- 无尽可达节点总数：**171** -> {'adapted': 87, 'pending-calibration': 12, 'reused': 47, 'unsupported': 8, 'verified-live': 6, 'verified-offline': 11}
- `General_action/` 节点总数：**113** -> {'adapted': 11, 'pending-calibration': 26, 'reused': 73, 'unsupported': 1, 'verified-offline': 2}

## 三、各任务覆盖明细

| 任务 | 可达节点 | reused | adapted | verified-offline | verified-live | pending-calibration | unsupported |
|---|---:|---:|---:|---:|---:|---:|---:|
| dbug（不要开启） | 1 | 0 | 0 | 0 | 0 | 1 | 0 |
| 免广告卡 | 90 | 36 | 22 | 1 | 0 | 24 | 7 |
| 关闭游戏 | 18 | 3 | 0 | 0 | 0 | 0 | 15 |
| 创意庭院 | 141 | 43 | 23 | 1 | 0 | 66 | 8 |
| 刷胜场/金币(beta) | 122 | 39 | 21 | 1 | 0 | 54 | 7 |
| 双人对决 | 85 | 47 | 0 | 0 | 0 | 38 | 0 |
| 好友点赞 | 51 | 19 | 21 | 1 | 0 | 3 | 7 |
| 小工具 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| 幸运宝藏(beta) | 59 | 21 | 19 | 1 | 0 | 11 | 7 |
| 开始登录 | 74 | 26 | 19 | 1 | 0 | 4 | 24 |
| 旅行原木(beta) | 54 | 22 | 20 | 1 | 0 | 4 | 7 |
| 无尽挑战(beta) | 117 | 41 | 56 | 4 | 3 | 5 | 8 |
| 无尽挑战(beta)[Agent动态] | 54 | 6 | 31 | 7 | 3 | 7 | 0 |
| 日志清理 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| 时空秘境(beta) | 206 | 56 | 86 | 4 | 3 | 50 | 7 |
| 植物探险(beta) | 171 | 42 | 97 | 1 | 0 | 24 | 7 |
| 活动合集 | 66 | 25 | 23 | 1 | 0 | 10 | 7 |
| 潘妮秘宝(beta) | 65 | 19 | 35 | 1 | 0 | 3 | 7 |
| 碎片挑战(beta) | 342 | 109 | 25 | 1 | 0 | 199 | 8 |
| 签到 | 49 | 20 | 18 | 1 | 0 | 3 | 7 |

## 四、无尽可达但待实机校准节点清单（共 12 个）

| 节点名 | 来源文件 | 几何字段 | 说明 |
|---|---|---|---|
| `定位_特殊界面_双人对决局内` | `assets/resource/pipeline/pos/ref_back_to_home_v1/extra/back_extra.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `定位_特殊界面_回忆之旅` | `assets/resource/pipeline/pos/ref_back_to_home_v1/extra/back_extra.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `定位_特殊界面_星系` | `assets/resource/pipeline/pos/ref_back_to_home_v1/extra/back_extra.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `无尽挑战_完成` | `assets/resource/pipeline/Endless_ref/03_Endless_fight/0300Endless_fight.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `无尽补给_使用金币查看` | `assets/resource/pipeline/Endless_ref/04_Endless_Supply.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `无尽选卡_80个植物_一键选择` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_2.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `无尽选卡_80个植物_确定` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_3.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `清空植物_80个植物已空` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_1.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `清空植物_一键选取` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_1.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `清空植物_滑动` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_1.json` | `begin,end` | 含 Android 固定几何字段 ['begin', 'end']，尚缺真实 iOS 截图校准 |
| `清空植物_点击全部植物` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_1.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
| `清空植物_点击白色植物` | `assets/resource/pipeline/Endless_ref/06_Endless_80plant_choose/0601_80plant_choose_1.json` | `roi` | 含 Android 固定几何字段 ['roi']，尚缺真实 iOS 截图校准 |
