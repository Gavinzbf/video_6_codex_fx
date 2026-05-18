# 分段路由规则

视频解析后，必须根据**总时长**和**Gemini 给出的 `seedance_segments`** 决定走单段还是多段。

---

## 硬性约束（来自 Seedance 2.0 + 集梦 CLI）

| 项 | 取值 |
|---|---|
| 单段时长下限 | **4 秒** |
| 单段时长上限 | **15 秒** |
| 比例 | 9:16 |
| 默认分辨率 | **720p**（`seedance2.0_vip` 不支持 480p；user 明确要求才升 1080p） |
| 默认模型 | `seedance2.0_vip` |
| 默认生成音频 | `generate_audio: true` |

---

## 路由决策树

```
读 breakdown.json
  ↓
total_duration_seconds = duration（或 sum(seedance_segments[*].duration)）
  ↓
if total_duration <= 16s:                       # 容忍阈值
    routing = "single_segment"
    # 所有分镜合并为 1 段，duration 上限 15s
    # 15.1–16s 的视频直接压缩为 15s 单段，不再为多 1 秒单独分段
else:
    routing = "multi_segment"
```

`segment_router.py` 已实现该决策。**容忍阈值 = 16s**（`SINGLE_SEGMENT_TOLERANCE_SECONDS`）；**单段时长硬上限 = 15s**（`SEEDANCE_MAX_SECONDS`）。

---

## 时长取整规则（每段独立应用）

```
floor_value = math.floor(raw_seconds)
fraction = raw_seconds - floor_value
rounded = floor_value + 1 if fraction > 0.3 else floor_value
rounded = clamp(rounded, 4, 15)
```

例：
- 7.4s → 7s（fraction=0.4 > 0.3 进 1 = 8，但 7 也行——实际 floor=7, frac=0.4>0.3, ceil=8）
- 7.2s → 7s（fraction=0.2 ≤ 0.3 去尾=7）
- 3.9s → 4s（floor=3, frac=0.9>0.3, ceil=4，再被 clamp 上限到 4）
- 16.5s → 15s（被 clamp 下限到 15，**但这说明分段失败**，需要重新拆段）

---

## Gemini 已经做了分段，本 skill 通常不重新切

Stage 1 的 prompt（`kie-video-segmentation-v1.md`）要求 Gemini 直接输出 `seedance_segments`，约束是：
- 每段最多 4 个 visual_shots
- 每段时长不超过 15 秒
- 语义连续优先
- 产品细节镜头不要被过度压缩

`segment_router.py` 只做**取整 + 路由判断**，不重新切。

**例外情况**：如果 Gemini 输出的某段时长 > 15s（罕见），`segment_router.py` 会 clamp 到 15，但人工应该察觉并重跑 Stage 1（或手工调 breakdown.json 后再跑 Stage 2）。

---

## 单段路径（≤ 16s 视频，压缩为 ≤15s 单段）

- **跳过** Stage 3 锚点图（不生成 scene.png / person.png）
- Stage 4 只生 `grids/part1.png`，参考图仅产品一致性图
- Stage 5 只生 `seedance/part1.md`，image_inputs 只含 grids/part1.png
- 飞书复刻包表只一行

---

## 多段路径（> 16s 视频）

- **必须** Stage 3：生 `anchors/scene.png` + `anchors/person.png`
- Stage 4 每段都生 `grids/partN.png`，参考图含 [产品图, scene.png, person.png]
- Stage 5 每段都生 `seedance/partN.md`
- 飞书复刻包表每段一行
- **目标**：段间背景、人物、产品视觉一致，拼接时无明显跳变
