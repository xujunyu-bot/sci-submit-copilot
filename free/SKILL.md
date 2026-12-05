---
name: sci-submission-prep
description: 免费版 SCI 投稿前置整理。把命名混乱的正文/图/补充材料按角色归位、图批量转 TIFF 并写 dpi、docx 清身份元数据、生成标准 submission.json，再跑 40+ 项离线预检并出 preflight.md 报告。纯本地文件处理：不打开浏览器、不访问任何投稿门户、不代投、不处理任何账号信息。
whenToUse: 作者已定稿、材料还散在一个文件夹里（正文 docx/PDF、Fig1.png、补充表、cover letter 命名随意），投稿前要确认缺不缺件、图分辨率够不够、摘要与关键词超不超限、双盲稿有没有漏掉作者信息时用。需要在 Springer Snapp / Elsevier EM / Frontiers / BMJ ScholarOne / MDPI Susy 上把字段填进表单时，用专业版 sci-submission-copilot。
---

# SCI 投稿前置整理（免费版）

一句话：把你**已经定稿**的一锅乱炖，20 分钟整理成一个能直接投的投稿包，并告诉你哪里会被编辑部打回来。

## 0. 边界（先看这个）

- 本版**只处理你电脑上的文件**：不联网、不开浏览器、不登录、不提交。
- 不代写、不代改内容、不代润色、不判断学术质量。它只做重复劳动：改名、归类、转格式、填 JSON、对规格。
- 最终是否投稿、投给谁、点了什么按钮，永远是你自己。

## 1. 环境

- Python 3.10+
- 两个 pip 包（装了才做图规格检查与 docx 匿名化；不装会降级并在报告里提示）：

```powershell
python -m pip install --user -r "$env:USERPROFILE\.dsh\skills\sci-submission-prep\requirements.txt"
```

## 2. 三条命令跑完

```powershell
$S = "$env:USERPROFILE\.dsh\skills\sci-submission-prep"

# ① 自检
python "$S\scripts\prep.py" doctor

# ② 整理 + 自动预检（--profile 选目标刊的规格：mdpi / elsevier / springer / frontiers / bmj / baishideng / generic）
python "$S\scripts\prep.py" prepare --source "D:\投稿\我的稿子乱七八糟" --out "D:\投稿\package-v1" --profile mdpi --journal-name "Journal of X" --review-model double-blind

# ③ 只看检查报告
python "$S\scripts\prep.py" check --package "D:\投稿\package-v1"
```

退出码：`0` 可投（允许 warn）；`1` 有 blocker，先修材料；`2` 参数或环境错误。

## 3. 它会产出什么

```
package-v1\
├─ manuscript.docx            正文（已清作者/最后修改者等身份元数据）
├─ title_page.docx            双盲时自动拆出的标题页
├─ cover_letter.docx
├─ figures\Fig1.tif ...       统一 TIFF + 写入 dpi 元数据
├─ supplementary\
├─ submission.json            结构化投稿信息（标题/摘要/关键词/作者/单位/文件清单）
├─ prepare-report.md          这次做了什么、改了哪些名、跳过了什么
├─ preflight.json / .md       预检明细
```

`submission.json` 有 schema 校验（`schema/submission.schema.json`），字段稳定，方便你自己接脚本或交给专业版继续。

## 4. 预检查什么（40+ 项）

| 组 | 典型 blocker | 典型 warn |
| --- | --- | --- |
| 结构与 schema | 缺 journal/metadata 字段、files 为空 | 未识别的 publisher |
| 文件 | 文件不存在、0 字节 | 超过单文件上限、扩展名与角色不符、文件名含中文/空格 |
| 图 | 图编号重复 | dpi < 300、宽度超单栏、多张图争同一角色 |
| 元数据 | 标题为空/含占位词、作者缺姓、通讯作者不是恰好 1 个、单位 id 悬空 | 标题超长、摘要过短/过长、关键词数量或逗号问题 |
| 双盲 | 正文出现作者名/单位/基金号/致谢 | docx 属性暴露身份、正文是 PDF 无法逐段扫描 |

报告里每条都带 `code` 与 `hint`，能直接拿去改。

## 5. 常见坑（提前说）

- **PDF 正文不能逐段扫匿名信息**，双盲稿请同时留 docx 源文件给它扫。
- 图 dpi 是读元数据，不是重采样。它不会把你的 72 dpi 图"变清晰"，只会告诉你该重画。
- `--profile` 只影响命名约定与限额比对，不代表该刊一定接受这套格式；投稿前仍以目标刊 Guide for Authors 为准。
- 中文文件名会被改成 ASCII，原文件名记在 `prepare-report.md` 里。

## 6. 什么时候该升级专业版

当你要做的是**把 submission.json 里的字段一个个填进 Editorial Manager / Snapp / ScholarOne 的表单、把文件一个个传到对应槽位**——那是专业版 `sci-submission-copilot` 的活：它驱动浏览器半自动填单，每一步截图留痕，遇到最终提交按钮会停下来让你自己点。免费版的产出可以原样交给它继续，不用重做。

## 7. 投稿前格式闸门（Gate 0–7）

`prep.py check` 查的是**包完整不完整**；这一节查的是**这个包对不对这本刊**。
完整说明见 `docs/pre-submission-gate.md`，机器检查见 `scripts/check_journal_fit.py`。

### 7.1 为什么必须有这道闸门

2026-12-02 的一次真实事故：把一篇系统评价按 **Original Article** 投给 *Pediatric Pulmonology*，
摘要用了结构式，两天后被编辑部退回草稿，两条意见——

> We do not publish systematic review and meta-analysis as Original Article.
> Kindly submit under Review article type.
>
> As per journal guidelines, we need the unstructured abstract for your 'Review'.

包本身没有任何问题（分数、dpi、声明、参考文献全过），错的是**对刊**。这类错误罚的是时间，不是质量。

### 7.2 七道门

| 门 | 查什么 | 什么时候查 | 不过的后果 |
|---|---|---|---|
| Gate 0 | 官网要求进**事实卡**（URL + 抓取日期 + 逐字原文） | 决定投这本刊的第一分钟 | 后面六道门全靠猜 |
| Gate 1 | **设计 → 文章类型**映射 | 建卡之后 | 这次事故就死在这一步 |
| Gate 2 | 摘要形态（structured / unstructured）与词数 | 写摘要之前 | 重写摘要 + 重传主文件 |
| Gate 3 | 四个数字：摘要词数、正文词数、参考文献、**展示项合计** | 排版之后、上传之前 | 上传页被拒或返修 |
| Gate 4 | 文件槽位与命名（主文件自带标题页、图单独 TIFF ≥300 dpi） | 打包时 | 重传 |
| Gate 5 | 声明小节名（按刊叫法）+ 报告规范清单 | 生成 docx 时 | 门户报错或返修 |
| Gate 6 | 门户字段（类型下拉、通讯作者、提交代理、逐条勾选） | 点进门户时 | 提交后才发现选错 |
| Gate 7 | 提交前三问 | 点 Submit 前 | 不可逆 |

### 7.3 事实卡怎么建

```bash
cp profiles/factcards/_template.json profiles/factcards/<slug>.json
# 然后逐字段填，官网没写的填 null 并写进 unknowns
```

硬规则：**卡里每条限制都要有 evidence（URL + 日期 + 原文）**。没有原文的限制等于没有限制——
`check_journal_fit.py` 会先查 `card.no_evidence`，卡不成立就直接 BLOCK，不看后面。

已有卡：`pediatric-pulmonology.json`（含编辑来信原文；Original Article 250 词/3,500 词/40 文献/6 展示项，
Review 250 词非结构式/4,000 词/未知项已标 null）。`_template.json` 复制即可。

### 7.4 一条命令

```bash
python scripts/check_journal_fit.py --journal pediatric-pulmonology \
  --package <投稿包目录>          # 或用 --submission + --manuscript(.md/.docx)
```

- 退出码：`0` PASS / `1` 有 BLOCK（不要上传）/ `2` 参数或环境错。
- 打印 `VERDICT: PASS|FAIL (blockers=…, warnings=…)`，每条带 code（`type.design_mismatch`、
  `abstract.structured_but_unstructured_required`、`display.too_many`…）。
- `warnings` 一般是 `card.unknown`：那几项官网没写，闸门不会替你猜，必须人工读指南补卡。

### 7.5 和 `prep.py check` 的分工

| | prep.py check | check_journal_fit.py |
|---|---|---|
| 问题 | 包完整吗 | 对不对这本刊 |
| 输入 | 包路径 | 事实卡 + 包 |
| 典型发现 | 缺图、dpi 不够、双盲漏身份 | 类型选错、摘要形态错、超字数、超展示项 |

两个都过，再进门户。顺序建议：`prep.py check` → `check_journal_fit.py` → 门户。
---
name: sci-submission-prep
description: 免费版 SCI 投稿前置整理。把命名混乱的正文/图/补充材料按角色归位、图批量转 TIFF 并写 dpi、docx 清身份元数据、生成标准 submission.json，再跑 40+ 项离线预检并出 preflight.md 报告。纯本地文件处理：不打开浏览器、不访问任何投稿门户、不代投、不处理任何账号信息。
whenToUse: 作者已定稿、材料还散在一个文件夹里（正文 docx/PDF、Fig1.png、补充表、cover letter 命名随意），投稿前要确认缺不缺件、图分辨率够不够、摘要与关键词超不超限、双盲稿有没有漏掉作者信息时用。需要在 Springer Snapp / Elsevier EM / Frontiers / BMJ ScholarOne / MDPI Susy 上把字段填进表单时，用专业版 sci-submission-copilot。
---

# SCI 投稿前置整理（免费版）

一句话：把你**已经定稿**的一锅乱炖，20 分钟整理成一个能直接投的投稿包，并告诉你哪里会被编辑部打回来。

## 0. 边界（先看这个）

- 本版**只处理你电脑上的文件**：不联网、不开浏览器、不登录、不提交。
- 不代写、不代改内容、不代润色、不判断学术质量。它只做重复劳动：改名、归类、转格式、填 JSON、对规格。
- 最终是否投稿、投给谁、点了什么按钮，永远是你自己。

## 1. 环境

- Python 3.10+
- 两个 pip 包（装了才做图规格检查与 docx 匿名化；不装会降级并在报告里提示）：

```powershell
python -m pip install --user -r "$env:USERPROFILE\.dsh\skills\sci-submission-prep\requirements.txt"
```

## 2. 三条命令跑完

```powershell
$S = "$env:USERPROFILE\.dsh\skills\sci-submission-prep"

# ① 自检
python "$S\scripts\prep.py" doctor

# ② 整理 + 自动预检（--profile 选目标刊的规格：mdpi / elsevier / springer / frontiers / bmj / baishideng / generic）
python "$S\scripts\prep.py" prepare --source "D:\投稿\我的稿子乱七八糟" --out "D:\投稿\package-v1" --profile mdpi --journal-name "Journal of X" --review-model double-blind

# ③ 只看检查报告
python "$S\scripts\prep.py" check --package "D:\投稿\package-v1"
```

退出码：`0` 可投（允许 warn）；`1` 有 blocker，先修材料；`2` 参数或环境错误。

## 3. 它会产出什么

```
package-v1\
├─ manuscript.docx            正文（已清作者/最后修改者等身份元数据）
├─ title_page.docx            双盲时自动拆出的标题页
├─ cover_letter.docx
├─ figures\Fig1.tif ...       统一 TIFF + 写入 dpi 元数据
├─ supplementary\
├─ submission.json            结构化投稿信息（标题/摘要/关键词/作者/单位/文件清单）
├─ prepare-report.md          这次做了什么、改了哪些名、跳过了什么
├─ preflight.json / .md       预检明细
```

`submission.json` 有 schema 校验（`schema/submission.schema.json`），字段稳定，方便你自己接脚本或交给专业版继续。

## 4. 预检查什么（40+ 项）

| 组 | 典型 blocker | 典型 warn |
| --- | --- | --- |
| 结构与 schema | 缺 journal/metadata 字段、files 为空 | 未识别的 publisher |
| 文件 | 文件不存在、0 字节 | 超过单文件上限、扩展名与角色不符、文件名含中文/空格 |
| 图 | 图编号重复 | dpi < 300、宽度超单栏、多张图争同一角色 |
| 元数据 | 标题为空/含占位词、作者缺姓、通讯作者不是恰好 1 个、单位 id 悬空 | 标题超长、摘要过短/过长、关键词数量或逗号问题 |
| 双盲 | 正文出现作者名/单位/基金号/致谢 | docx 属性暴露身份、正文是 PDF 无法逐段扫描 |

报告里每条都带 `code` 与 `hint`，能直接拿去改。

## 5. 常见坑（提前说）

- **PDF 正文不能逐段扫匿名信息**，双盲稿请同时留 docx 源文件给它扫。
- 图 dpi 是读元数据，不是重采样。它不会把你的 72 dpi 图"变清晰"，只会告诉你该重画。
- `--profile` 只影响命名约定与限额比对，不代表该刊一定接受这套格式；投稿前仍以目标刊 Guide for Authors 为准。
- 中文文件名会被改成 ASCII，原文件名记在 `prepare-report.md` 里。

## 6. 什么时候该升级专业版

当你要做的是**把 submission.json 里的字段一个个填进 Editorial Manager / Snapp / ScholarOne 的表单、把文件一个个传到对应槽位**——那是专业版 `sci-submission-copilot` 的活：它驱动浏览器半自动填单，每一步截图留痕，遇到最终提交按钮会停下来让你自己点。免费版的产出可以原样交给它继续，不用重做。

## 7. 投稿前格式闸门（Gate 0–7）

`prep.py check` 查的是**包完整不完整**；这一节查的是**这个包对不对这本刊**。
完整说明见 `docs/pre-submission-gate.md`，机器检查见 `scripts/check_journal_fit.py`。

### 7.1 为什么必须有这道闸门

2026-12-02 的一次真实事故：把一篇系统评价按 **Original Article** 投给 *Pediatric Pulmonology*，
摘要用了结构式，两天后被编辑部退回草稿，两条意见——

> We do not publish systematic review and meta-analysis as Original Article.
> Kindly submit under Review article type.
>
> As per journal guidelines, we need the unstructured abstract for your 'Review'.

包本身没有任何问题（分数、dpi、声明、参考文献全过），错的是**对刊**。这类错误罚的是时间，不是质量。

### 7.2 七道门

| 门 | 查什么 | 什么时候查 | 不过的后果 |
|---|---|---|---|
| Gate 0 | 官网要求进**事实卡**（URL + 抓取日期 + 逐字原文） | 决定投这本刊的第一分钟 | 后面六道门全靠猜 |
| Gate 1 | **设计 → 文章类型**映射 | 建卡之后 | 这次事故就死在这一步 |
| Gate 2 | 摘要形态（structured / unstructured）与词数 | 写摘要之前 | 重写摘要 + 重传主文件 |
| Gate 3 | 四个数字：摘要词数、正文词数、参考文献、**展示项合计** | 排版之后、上传之前 | 上传页被拒或返修 |
| Gate 4 | 文件槽位与命名（主文件自带标题页、图单独 TIFF ≥300 dpi） | 打包时 | 重传 |
| Gate 5 | 声明小节名（按刊叫法）+ 报告规范清单 | 生成 docx 时 | 门户报错或返修 |
| Gate 6 | 门户字段（类型下拉、通讯作者、提交代理、逐条勾选） | 点进门户时 | 提交后才发现选错 |
| Gate 7 | 提交前三问 | 点 Submit 前 | 不可逆 |

### 7.3 事实卡怎么建

```bash
cp profiles/factcards/_template.json profiles/factcards/<slug>.json
# 然后逐字段填，官网没写的填 null 并写进 unknowns
```

硬规则：**卡里每条限制都要有 evidence（URL + 日期 + 原文）**。没有原文的限制等于没有限制——
`check_journal_fit.py` 会先查 `card.no_evidence`，卡不成立就直接 BLOCK，不看后面。

已有卡：`pediatric-pulmonology.json`（含编辑来信原文；Original Article 250 词/3,500 词/40 文献/6 展示项，
Review 250 词非结构式/4,000 词/未知项已标 null）。`_template.json` 复制即可。

### 7.4 一条命令

```bash
python scripts/check_journal_fit.py --journal pediatric-pulmonology \
  --package <投稿包目录>          # 或用 --submission + --manuscript(.md/.docx)
```

- 退出码：`0` PASS / `1` 有 BLOCK（不要上传）/ `2` 参数或环境错。
- 打印 `VERDICT: PASS|FAIL (blockers=…, warnings=…)`，每条带 code（`type.design_mismatch`、
  `abstract.structured_but_unstructured_required`、`display.too_many`…）。
- `warnings` 一般是 `card.unknown`：那几项官网没写，闸门不会替你猜，必须人工读指南补卡。

### 7.5 和 `prep.py check` 的分工

| | prep.py check | check_journal_fit.py |
|---|---|---|
| 问题 | 包完整吗 | 对不对这本刊 |
| 输入 | 包路径 | 事实卡 + 包 |
| 典型发现 | 缺图、dpi 不够、双盲漏身份 | 类型选错、摘要形态错、超字数、超展示项 |

两个都过，再进门户。顺序建议：`prep.py check` → `check_journal_fit.py` → 门户。
---
name: sci-submission-prep
description: 免费版 SCI 投稿前置整理。把命名混乱的正文/图/补充材料按角色归位、图批量转 TIFF 并写 dpi、docx 清身份元数据、生成标准 submission.json，再跑 40+ 项离线预检并出 preflight.md 报告。纯本地文件处理：不打开浏览器、不访问任何投稿门户、不代投、不处理任何账号信息。
whenToUse: 作者已定稿、材料还散在一个文件夹里（正文 docx/PDF、Fig1.png、补充表、cover letter 命名随意），投稿前要确认缺不缺件、图分辨率够不够、摘要与关键词超不超限、双盲稿有没有漏掉作者信息时用。需要在 Springer Snapp / Elsevier EM / Frontiers / BMJ ScholarOne / MDPI Susy 上把字段填进表单时，用专业版 sci-submission-copilot。
---

# SCI 投稿前置整理（免费版）

一句话：把你**已经定稿**的一锅乱炖，20 分钟整理成一个能直接投的投稿包，并告诉你哪里会被编辑部打回来。

## 0. 边界（先看这个）

- 本版**只处理你电脑上的文件**：不联网、不开浏览器、不登录、不提交。
- 不代写、不代改内容、不代润色、不判断学术质量。它只做重复劳动：改名、归类、转格式、填 JSON、对规格。
- 最终是否投稿、投给谁、点了什么按钮，永远是你自己。

## 1. 环境

- Python 3.10+
- 两个 pip 包（装了才做图规格检查与 docx 匿名化；不装会降级并在报告里提示）：

```powershell
python -m pip install --user -r "$env:USERPROFILE\.dsh\skills\sci-submission-prep\requirements.txt"
```

## 2. 三条命令跑完

```powershell
$S = "$env:USERPROFILE\.dsh\skills\sci-submission-prep"

# ① 自检
python "$S\scripts\prep.py" doctor

# ② 整理 + 自动预检（--profile 选目标刊的规格：mdpi / elsevier / springer / frontiers / bmj / baishideng / generic）
python "$S\scripts\prep.py" prepare --source "D:\投稿\我的稿子乱七八糟" --out "D:\投稿\package-v1" --profile mdpi --journal-name "Journal of X" --review-model double-blind

# ③ 只看检查报告
python "$S\scripts\prep.py" check --package "D:\投稿\package-v1"
```

退出码：`0` 可投（允许 warn）；`1` 有 blocker，先修材料；`2` 参数或环境错误。

## 3. 它会产出什么

```
package-v1\
├─ manuscript.docx            正文（已清作者/最后修改者等身份元数据）
├─ title_page.docx            双盲时自动拆出的标题页
├─ cover_letter.docx
├─ figures\Fig1.tif ...       统一 TIFF + 写入 dpi 元数据
├─ supplementary\
├─ submission.json            结构化投稿信息（标题/摘要/关键词/作者/单位/文件清单）
├─ prepare-report.md          这次做了什么、改了哪些名、跳过了什么
├─ preflight.json / .md       预检明细
```

`submission.json` 有 schema 校验（`schema/submission.schema.json`），字段稳定，方便你自己接脚本或交给专业版继续。

## 4. 预检查什么（40+ 项）

| 组 | 典型 blocker | 典型 warn |
| --- | --- | --- |
| 结构与 schema | 缺 journal/metadata 字段、files 为空 | 未识别的 publisher |
| 文件 | 文件不存在、0 字节 | 超过单文件上限、扩展名与角色不符、文件名含中文/空格 |
| 图 | 图编号重复 | dpi < 300、宽度超单栏、多张图争同一角色 |
| 元数据 | 标题为空/含占位词、作者缺姓、通讯作者不是恰好 1 个、单位 id 悬空 | 标题超长、摘要过短/过长、关键词数量或逗号问题 |
| 双盲 | 正文出现作者名/单位/基金号/致谢 | docx 属性暴露身份、正文是 PDF 无法逐段扫描 |

报告里每条都带 `code` 与 `hint`，能直接拿去改。

## 5. 常见坑（提前说）

- **PDF 正文不能逐段扫匿名信息**，双盲稿请同时留 docx 源文件给它扫。
- 图 dpi 是读元数据，不是重采样。它不会把你的 72 dpi 图"变清晰"，只会告诉你该重画。
- `--profile` 只影响命名约定与限额比对，不代表该刊一定接受这套格式；投稿前仍以目标刊 Guide for Authors 为准。
- 中文文件名会被改成 ASCII，原文件名记在 `prepare-report.md` 里。

## 6. 什么时候该升级专业版

当你要做的是**把 submission.json 里的字段一个个填进 Editorial Manager / Snapp / ScholarOne 的表单、把文件一个个传到对应槽位**——那是专业版 `sci-submission-copilot` 的活：它驱动浏览器半自动填单，每一步截图留痕，遇到最终提交按钮会停下来让你自己点。免费版的产出可以原样交给它继续，不用重做。
