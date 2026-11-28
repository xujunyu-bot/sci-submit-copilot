# 门户档案：系统、入口与自动化覆盖

> 状态：全部为骨架适配器（`status: skeleton`），选择器未在线校准。`mock` 是唯一 `verified` 的适配器。
> 每个门户首次使用需走一遍 `sci.py login` → `sci.py observe` → 回填选择器（见 SKILL.md §3.4）。

## 预置与材料整理

`sci.py prepare --profile <id>` 会读 `profiles\<id>.json`，把 publisher / portal / url / article_type / review_model / limits / figure 要求写进 `submission.json`，再交给 `preflight.py`。六个预置与六个适配器同名，另加 `generic` 基线；`limits` 是通用基线，不是某刊法定值。

文件角色的命名约定见 SKILL.md §2.2：正文 → `manuscript.*`，图 → `figures/Fig<N>.tif`，补充材料 → `supplementary/*`，标题页/投稿信单独成文件。

## 覆盖矩阵

| 门户 | 投稿系统 | 入口 | 标题/摘要 | 文件上传 | 逐文件类型选择 | 人工闸门 | 校准难度 |
|---|---|---|---|---|---|---|---|
| Elsevier | Editorial Manager (EM) | `editorialmanager.com/<journal-slug>/` | 人工（前序向导页） | 尝试自动化 | 必须人工（Item Type 下拉） | 有 | 中 |
| Springer Nature | Snapp | `snapp.springernature.com` | 自动 | 尝试自动化 | 部分自动 | 有 | 中 |
| Frontiers | 自有平台 | `frontiersin.org` → My Frontiers | 自动 | 尝试自动化 | 部分自动 | 有 | 中 |
| BMJ | ScholarOne | `mc.manuscriptcentral.com/<journal-code>` | 人工（向导页） | 尝试自动化 | 必须人工（File Designation） | 有 | 中高 |
| MDPI | Susy | `susy.mdpi.com` | 自动 | 尝试自动化 | 部分自动 | 有 | 低 |
| Baishideng | 自有系统 | `wjgnet.com/<issn>/` | 人工 | 尝试自动化 | 人工 | 有 | 高 |

“尝试自动化”= 适配器会用候选选择器把文件塞进 `input[type=file]`；若门户是“选类型 → Browse → Attach”的三段式，需要作者在 gate 处核对或按 observe 结果补步骤。

## 各系统要点

### Editorial Manager（Elsevier）

- 向导顺序：Article Type → Attach Files → General Information → Review → Approve Submission。
- Attach Files 页每个文件都要先选 Item Type（Manuscript / Figure / Table / Supplementary Material），再 Browse，再点 **Attach This File**；不选类型直接上传会错位。
- 标题、摘要、关键词在 General Information 页（另一屏），跨页自动化收益低，建议 handoff 给作者。
- 入口按刊不同，务必用 `--start-url` 指定该刊地址。

### Snapp（Springer Nature）

- 新版统一平台；老刊仍可能走 EM，遇到 EM 界面改用 `elsevier` 适配器。
- 表单字段 id 随 article type 变化，observe 后再回填最稳。
- 提交前会做 PDF 构建与作者确认邮件，gate 处务必核对通讯作者邮箱。

### Frontiers

- 表单分步细（Article Type → Basic Information → Authors → Files → Review），且与稿件 ID 绑定，没有可泛化的固定 URL。
- 作者确认邮件由系统发给每位共同作者，提交前确保邮箱正确。
- 伦理声明、数据可用性为必填。

### ScholarOne（BMJ 等）

- File Upload 是独立步骤：File Designation 下拉 + Choose File + Upload Selected File；多文件逐个来。
- 提交后生成 HTML PDF 与 Image PDF 两个校样，需人工检查图是否糊。
- 各刊 DOM 差异大，适配器只做上传尝试。

### Susy（MDPI）

- 六家里最直白：字段少、向导短，最适合先拿它练校准。
- 模板要求严格：Word/LaTeX 模板、参考文献格式、图必须单独文件且 ≥300 dpi（线条图 600 dpi）。
- 特刊稿件入口在特刊页，URL 不固定。

### Baishideng（wjgnet.com）

- 自研系统，标准化最低；作者贡献、伦理批件、COI、推荐审稿人等字段多且必填。
- 建议只用它做“上传正文/图 + gate 人工收尾”，其余字段人工填。

## 合规提醒

- Elsevier、Springer Nature、Wiley 等出版社的 Author Use Policy 普遍禁止用脚本/爬虫操作投稿系统；BMJ/ScholarOne 亦在条款中限制自动化访问。
- 本 skill 的设计是“作者在环”：登录、最终提交均由作者完成，脚本只做重复性填写与上传。即便如此，是否使用仍由作者按目标刊条款判断。
- 同一 IP 高频自动投稿会触发“论文工厂”风控，可能导致账号封禁；不要用它批量投不同刊。

## 校准记录（建议写回各 json 的 `calibrated_at`）

```json
{ "id": "mdpi", "status": "calibrated", "calibrated_at": "2026-11-25", "calibrated_by": "author" }
```

`run.mjs` 只读取 `start_url`、`login.probe`、`steps` 与 `notes`，其余字段自由。
