# 场景锚点图提示词模板（仅多段路径使用）

本模板生成**一张**纯场景锚点图，用作所有段落故事板的统一背景参考，避免不同段背景跳变。

---

## 模板

```text
生成一张【9:16】纯场景锚点图，用于锁定后续多段故事板的统一背景。

【参考图说明】
图片1 = 原视频抽帧（一张代表性空场景帧，由 build_keyframe_sheet.py 或人工挑选）—— 锁定空间布局、家具位置、灯光氛围、墙面/地面材质

【画面要求】
- 完全无人物
- 完全无产品（如果原帧有产品，移除）
- 仅保留：环境、家具、灯光、空气感、必要的空置道具（如桌面摆设、桌椅、墙面装饰）
- 视角与原帧基本一致
- 色调、灯光方向、明度、对比度与原帧一致

【风格】
真实 UGC 生活场景，无商业海报感，无字幕，无水印。

【禁止】
- 不要人物
- 不要产品
- 不要凭空发明原帧没有的家具或道具
- 不要改变空间布局
- 不要夸张特效
```

---

## 调用示例

```bash
# 1) 抽一帧空场景作为参考（人工挑或 ffmpeg）
ffmpeg -ss 00:00:03 -i <video.mp4> -frames:v 1 output/<task-slug>/anchors/scene-ref-raw.png

# 2) 生场景锚点图
python scripts/yunwu_image_generate.py \
  --prompt-file prompts/<task-slug>/anchors/scene-prompt.md \
  --image-input output/<task-slug>/anchors/scene-ref-raw.png \
  --output output/<task-slug>/anchors/scene.png \
  # size 默认 auto；prompt 里写"9:16 画幅"由模型引导
```

输出 `output/<task-slug>/anchors/scene.png`，作为每段故事板的图片2。
