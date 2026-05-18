# 第三方 API 与供应商边界

这份文档负责“哪个 Key 和哪个文件上传能力能用于哪条链路”。

## 默认供应商用途

| 供应商 / Key | 用途 | 不得用于 |
|---|---|---|
| `YUNWU_API_KEY` | 默认视频拆解、产品图分析、云雾图片生成 | Seedance 视频生成 |
| `KIE_API_KEY` | 云雾不可用时降级 KIE；用户明确选择 KIE Market 时的生图 | Seedance 参考图、参考音频、参考视频上传或中转 |
| `ARK_API_KEY` | 火山方舟 Seedance 视频生成 | KIE Gemini 或 KIE Market |
| `lark-cli auth login` | 飞书多维表、附件上传和写回 | 视频生成鉴权 |

KIE 和火山方舟不是同一家服务。KIE Files 上传后的 URL 不应默认给 Seedance 使用，也不能假设 A 服务上传的文件能被 B 服务稳定访问或授权使用。

## Seedance 本地素材规则

Seedance API 阶段必须使用火山方舟自己的鉴权和官方支持的输入格式：

- 本地参考图 / 参考音频：由 `scripts/seedance_generate.py` 转成 data URI 后提交。
- 公网 URL：原样提交。
- `asset://...` 火山素材 ID：原样提交。
- 本地参考视频：不要静默上传到 KIE 或其他第三方文件服务；需要用户提供公网 URL 或火山方舟素材 ID，或按火山官方支持方式处理。

如果脚本、文档或旧案例里出现“本地路径自动走 KIE Files 上传给 Seedance”，必须视为错误并修正。

## 拆解引擎

Stage 1 默认走 `scripts/run_video_breakdown.py --engine auto`：

- 云雾 Gemini 正常时使用云雾。
- 云雾不可用或服务错误时 fallback 到 KIE Gemini。
- 两条路径应使用同一套拆解 prompt 和输出结构，保证下游兼容。

不要因为某个 key 缺失就自动换成用户没确认的路径。当前阶段确实需要的 key 缺失时，fail-fast 告诉用户。

## 图片生成路径

图片类任务默认优先使用云雾图片生成，包括产品一致性图、场景锁定图、关键帧、人物/场景参考图、首帧图等。

默认命令（`scripts/...` 指本 Skill 目录下的脚本）：

```bash
python scripts/yunwu_image_generate.py prompts/<task-slug>/image/<name>.md
```

只有云雾失败、用户明确要求 KIE Market，或当前任务必须使用 KIE Market 特定模型能力时，才切换到 `scripts/regen.py` / KIE Market。缺少 `KIE_API_KEY` 不应阻塞默认云雾生图路径。

## 并行调用

第三方 API 调用可并行时必须并行，包括：

- 多个无依赖生图任务。
- 多个无依赖 Seedance 分段。
- 多个附件上传。

有依赖链时分批执行。不能为了并行破坏产品身份、人物连续性、场景连续性或审核顺序。
