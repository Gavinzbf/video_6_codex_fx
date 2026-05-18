# 集梦 CLI（Dreamina）调用工作流

本 skill 只用集梦 CLI 生视频，**不用 Seedance API**。

---

## 前置条件

1. 本地装好 `dreamina` CLI（或 `dreamina.exe`）
2. 已用 `dreamina login` 登录（CLI 自动维护 token）
3. 用户已在 Stage 7 明确回复"通过"
4. 每段 `prompts/<task-slug>/seedance/partN.md` 已写好

---

## Dry-run 检查（每段都先做）

```bash
python scripts/dreamina_generate.py \
  --prompt-file prompts/<task-slug>/seedance/part1.md \
  --dry-run
```

dry-run 会输出脚本要传给 CLI 的完整参数（model / ratio / duration / image_inputs / output），不真正生视频。

**检查点**：
- `model_version` = `seedance2.0_vip`
- `ratio` = `9:16`
- `duration` 是 4–15 的整数
- `image_inputs` 数量 ≥ 1，且第一张是该段宫格 png（路径必须存在）
- `output` 路径合理

任何一项不对 → 修 partN.md → 重新 dry-run。

---

## 正式提交

```bash
python scripts/dreamina_generate.py \
  --prompt-file prompts/<task-slug>/seedance/part1.md \
  --poll 1200 \
  --interval 15 \
  --response-json output/<task-slug>/seedance/part1-response.json
```

- `--poll 1200`：最多等 20 分钟
- `--interval 15`：每 15 秒查一次进度
- `--response-json`：写完整响应到文件，方便排错

多段时按 part1 → part2 → ... 顺序循环。**不要并行**（CLI 登录态可能冲突）。

---

## 完成判定

`dreamina_generate.py` 退出码 0 + `output/<task-slug>/seedance/partN.mp4` 文件存在 + 文件大小 > 100KB（避免空文件）。

---

## 常见失败与处理

| 错误 | 处理 |
|---|---|
| `Dreamina CLI not found` | 用户没装 CLI 或不在 PATH，提示安装 |
| `gen_status: failed` | CLI 返回失败码，看 stderr。常见是参考图过大或敏感词被拦 |
| poll 超时（1200s） | 增加 `--poll 2400`；或停止后手动用 `dreamina query <submit_id>` 查 |
| 视频 mp4 没下载 | 检查 `download_dir`（默认 output 同级 `dreamina-downloads/<stem>/`），手动拖文件 |
| 登录态失效 | 用户重跑 `dreamina login` |

---

## 默认硬规则（不要改）

- `model_version`：`seedance2.0_vip`（固定）
- `ratio`：`9:16`（固定）
- `resolution`：`720p`（`seedance2.0_vip` 不支持 480p；默认 720p，user 明确要求才升 1080p）
- `generate_audio`：true（让 Seedance 自动配音）
- `watermark`：false

---

## 视频回写飞书

每段视频生成完后：

```bash
python scripts/lark_upload_video.py \
  --task-slug <slug> \
  --row "Part 1" \
  --video output/<task-slug>/seedance/part1.mp4 \
  --source "集梦 CLI" \
  --note "model=seedance2.0_vip; ratio=9:16; duration=8; resolution=720p; generate_audio=true"
```

`--row` 必须与 `partN.md` 里 `lark_row` 一致（如 `"Part 1"`）。脚本会用 `任务 + 段落` 双字段定位飞书复刻包表的对应行，把 mp4 上传到"视频"附件列。

---

## 用户在飞书复核完后的下一步

视频回写完成 → 整个 skill 结束。用户在飞书查看视频，决定：
- 通过 → 自行下载多段 mp4 拼接（拼接不在本 skill 范围）
- 不通过 → 提出修改意见，本 skill 进入 revision 流程（修 prompt / 重生宫格 / 重生视频）
