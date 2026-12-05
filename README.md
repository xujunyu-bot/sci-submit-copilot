# SCI Submission Copilot · 免费版

把定稿论文整理成期刊能直接收的**投稿包**，再跑一遍**投稿前预检**。
全程本地：不联网、不登录、不上传稿件、不替你点提交。

## 下载

- **方式一（推荐）**：点右上角绿色 `Code` → `Download ZIP`，解压后进入 `free/` 目录，按下面三步跑。
- **方式二（单文件）**：直接打开 [free/scripts/prep.py](free/scripts/prep.py) 等文件自己复制；免费版就是 `free/` 下这 24 个文本文件，没有二进制依赖。
- 直链（GitHub 生成）：<https://github.com/xujunyu-bot/sci-submit-copilot/archive/refs/heads/main.zip>

> 说明：`free/demo-package/` 里的 `manuscript.docx` 与 `figures/fig1.png` 是二进制，没入库。想先跑 demo：把自己的 docx 和一张图丢进任意目录当 `--source` 即可，逻辑完全一样。

## 它解决什么

投稿前那两小时，几乎全花在重复劳动上：

- 正文、图、补充材料、cover letter 散在一个文件夹里，文件名是`我的稿子 最终版.docx`、`图1 结果.png`
- 期刊要 TIFF、300 dpi、单栏 85 mm，你的图是 PNG
- docx 属性里还留着作者名、内部草稿名、修订号
- 双盲期刊要求删掉正文里的邮箱和单位，靠人眼找，容易漏
- 系统里逐项填标题、摘要、关键词、作者，填到一半发现字数超了

免费版把这些做成一条命令，输出：一个能直接上传的投稿包 + 一份带 blocker / warn / info 的预检报告。

## 三步跑起来

```bat
cd free
pip install -r requirements.txt
python scripts/prep.py doctor
python scripts/prep.py prepare --source D:\paper --out D:\pkg --profile mdpi
python scripts/prep.py check --package D:\pkg
```

- `doctor`：检查 Python ≥ 3.10、Pillow、python-docx、期刊 profile 是否齐全
- `prepare`：文件改名归位 → 图转 300 dpi TIFF → 清 docx 元数据 → 生成 `submission.json`
- `check`：约 40 条规则，`blocker` 是"投出去会被退回"的硬伤，`warn` 是提醒

`--profile` 可选：`mdpi` / `elsevier` / `springer` / `frontiers` / `bmj` / `baishideng` / `generic`。

## 它不做什么

- 不替你点"提交"。最后一下永远是你自己点。
- 不碰账号、密码、验证码。
- 不保证 100% 通过任何投稿系统。
- 不代写、不代投、不做学术不端的任何一步。

## 专业版（可选）

专业版多**浏览器驱动**那几步：把标题/摘要/关键词填进门户、文件传进上传框、停在审阅页等你确认。
六个门户配置（MDPI / Elsevier / Springer / Frontiers / BMJ / Baishideng）目前是骨架，第一次用某本刊需要校准一次；内置 mock 门户已端到端跑通。

- 购买与说明：<https://ifdian.net/a/yiyan-tools>
- 技术说明与更新：[GitHub Discussion #14490](https://github.com/deepseek-ai/deepseek-harness/discussions/14490)

## 反馈

装不上、报错看不懂、某个刊的页面跟配置对不上——开 Issue，附上 `python scripts/prep.py doctor` 的输出和报错原文。

## 许可

个人使用授权（可自用、可在课题组内部使用；禁止转售、禁止二次分发、禁止用于代投稿服务）。见 `free/LICENSE.txt`。

## 新增：投稿前格式闸门

包做对不等于投对。这套工具新加了 **Gate 0–7** 的投稿前核对：

- `profiles/factcards/`：每本刊一张**事实卡**，记文章类型、摘要形态、字数、文献上限、
  展示项合计、声明小节名，每条都必须带证据（URL + 抓取日期 + 逐字原文）。
- `scripts/check_journal_fit.py`：拿事实卡比对投稿包，一条命令报出"类型选错 / 摘要形态错 /
  超字数 / 超展示项 / 声明名不对"，退出码 0/1/2 可直接进流水线。
- `docs/pre-submission-gate.md`：七道门的中文 SOP，含一次真实退稿事故的完整复盘
  （系统评价按 Original Article 投出去，被编辑部退回）。

```bash
python scripts/check_journal_fit.py --journal pediatric-pulmonology --package ./package
```

现成事实卡：`pediatric-pulmonology`（含编辑来信原文）。其余刊用 `_template.json` 五分钟建一张。
# SCI Submission Copilot · 免费版

把定稿论文整理成期刊能直接收的**投稿包**，再跑一遍**投稿前预检**。
全程本地：不联网、不登录、不上传稿件、不替你点提交。

## 下载

- **方式一（推荐）**：点右上角绿色 `Code` → `Download ZIP`，解压后进入 `free/` 目录，按下面三步跑。
- **方式二（单文件）**：直接打开 [free/scripts/prep.py](free/scripts/prep.py) 等文件自己复制；免费版就是 `free/` 下这 24 个文本文件，没有二进制依赖。
- 直链（GitHub 生成）：<https://github.com/xujunyu-bot/sci-submit-copilot/archive/refs/heads/main.zip>

> 说明：`free/demo-package/` 里的 `manuscript.docx` 与 `figures/fig1.png` 是二进制，没入库。想先跑 demo：把自己的 docx 和一张图丢进任意目录当 `--source` 即可，逻辑完全一样。

## 它解决什么

投稿前那两小时，几乎全花在重复劳动上：

- 正文、图、补充材料、cover letter 散在一个文件夹里，文件名是`我的稿子 最终版.docx`、`图1 结果.png`
- 期刊要 TIFF、300 dpi、单栏 85 mm，你的图是 PNG
- docx 属性里还留着作者名、内部草稿名、修订号
- 双盲期刊要求删掉正文里的邮箱和单位，靠人眼找，容易漏
- 系统里逐项填标题、摘要、关键词、作者，填到一半发现字数超了

免费版把这些做成一条命令，输出：一个能直接上传的投稿包 + 一份带 blocker / warn / info 的预检报告。

## 三步跑起来

```bat
cd free
pip install -r requirements.txt
python scripts/prep.py doctor
python scripts/prep.py prepare --source D:\paper --out D:\pkg --profile mdpi
python scripts/prep.py check --package D:\pkg
```

- `doctor`：检查 Python ≥ 3.10、Pillow、python-docx、期刊 profile 是否齐全
- `prepare`：文件改名归位 → 图转 300 dpi TIFF → 清 docx 元数据 → 生成 `submission.json`
- `check`：约 40 条规则，`blocker` 是"投出去会被退回"的硬伤，`warn` 是提醒

`--profile` 可选：`mdpi` / `elsevier` / `springer` / `frontiers` / `bmj` / `baishideng` / `generic`。

## 它不做什么

- 不替你点"提交"。最后一下永远是你自己点。
- 不碰账号、密码、验证码。
- 不保证 100% 通过任何投稿系统。
- 不代写、不代投、不做学术不端的任何一步。

## 专业版（可选）

专业版多**浏览器驱动**那几步：把标题/摘要/关键词填进门户、文件传进上传框、停在审阅页等你确认。
六个门户配置（MDPI / Elsevier / Springer / Frontiers / BMJ / Baishideng）目前是骨架，第一次用某本刊需要校准一次；内置 mock 门户已端到端跑通。

- 购买与说明：<https://ifdian.net/a/yiyan-tools>
- 技术说明与更新：[GitHub Discussion #14490](https://github.com/deepseek-ai/deepseek-harness/discussions/14490)

## 反馈

装不上、报错看不懂、某个刊的页面跟配置对不上——开 Issue，附上 `python scripts/prep.py doctor` 的输出和报错原文。

## 许可

个人使用授权（可自用、可在课题组内部使用；禁止转售、禁止二次分发、禁止用于代投稿服务）。见 `free/LICENSE.txt`。

## 新增：投稿前格式闸门

包做对不等于投对。这套工具新加了 **Gate 0–7** 的投稿前核对：

- `profiles/factcards/`：每本刊一张**事实卡**，记文章类型、摘要形态、字数、文献上限、
  展示项合计、声明小节名，每条都必须带证据（URL + 抓取日期 + 逐字原文）。
- `scripts/check_journal_fit.py`：拿事实卡比对投稿包，一条命令报出"类型选错 / 摘要形态错 /
  超字数 / 超展示项 / 声明名不对"，退出码 0/1/2 可直接进流水线。
- `docs/pre-submission-gate.md`：七道门的中文 SOP，含一次真实退稿事故的完整复盘
  （系统评价按 Original Article 投出去，被编辑部退回）。

```bash
python scripts/check_journal_fit.py --journal pediatric-pulmonology --package ./package
```

现成事实卡：`pediatric-pulmonology`（含编辑来信原文）。其余刊用 `_template.json` 五分钟建一张。
# SCI Submission Copilot · 免费版

把定稿论文整理成期刊能直接收的**投稿包**，再跑一遍**投稿前预检**。
全程本地：不联网、不登录、不上传稿件、不替你点提交。

## 下载

- **方式一（推荐）**：点右上角绿色 `Code` → `Download ZIP`，解压后进入 `free/` 目录，按下面三步跑。
- **方式二（单文件）**：直接打开 [free/scripts/prep.py](free/scripts/prep.py) 等文件自己复制；免费版就是 `free/` 下这 24 个文本文件，没有二进制依赖。
- 直链（GitHub 生成）：<https://github.com/xujunyu-bot/sci-submit-copilot/archive/refs/heads/main.zip>

> 说明：`free/demo-package/` 里的 `manuscript.docx` 与 `figures/fig1.png` 是二进制，没入库。想先跑 demo：把自己的 docx 和一张图丢进任意目录当 `--source` 即可，逻辑完全一样。

## 它解决什么

投稿前那两小时，几乎全花在重复劳动上：

- 正文、图、补充材料、cover letter 散在一个文件夹里，文件名是`我的稿子 最终版.docx`、`图1 结果.png`
- 期刊要 TIFF、300 dpi、单栏 85 mm，你的图是 PNG
- docx 属性里还留着作者名、内部草稿名、修订号
- 双盲期刊要求删掉正文里的邮箱和单位，靠人眼找，容易漏
- 系统里逐项填标题、摘要、关键词、作者，填到一半发现字数超了

免费版把这些做成一条命令，输出：一个能直接上传的投稿包 + 一份带 blocker / warn / info 的预检报告。

## 三步跑起来

```bat
cd free
pip install -r requirements.txt
python scripts/prep.py doctor
python scripts/prep.py prepare --source D:\paper --out D:\pkg --profile mdpi
python scripts/prep.py check --package D:\pkg
```

- `doctor`：检查 Python ≥ 3.10、Pillow、python-docx、期刊 profile 是否齐全
- `prepare`：文件改名归位 → 图转 300 dpi TIFF → 清 docx 元数据 → 生成 `submission.json`
- `check`：约 40 条规则，`blocker` 是"投出去会被退回"的硬伤，`warn` 是提醒

`--profile` 可选：`mdpi` / `elsevier` / `springer` / `frontiers` / `bmj` / `baishideng` / `generic`。

## 它不做什么

- 不替你点"提交"。最后一下永远是你自己点。
- 不碰账号、密码、验证码。
- 不保证 100% 通过任何投稿系统。
- 不代写、不代投、不做学术不端的任何一步。

## 专业版（可选）

专业版多**浏览器驱动**那几步：把标题/摘要/关键词填进门户、文件传进上传框、停在审阅页等你确认。
六个门户配置（MDPI / Elsevier / Springer / Frontiers / BMJ / Baishideng）目前是骨架，第一次用某本刊需要校准一次；内置 mock 门户已端到端跑通。

- 购买与说明：<https://ifdian.net/a/yiyan-tools>
- 技术说明与更新：[GitHub Discussion #14490](https://github.com/deepseek-ai/deepseek-harness/discussions/14490)

## 反馈

装不上、报错看不懂、某个刊的页面跟配置对不上——开 Issue，附上 `python scripts/prep.py doctor` 的输出和报错原文。

## 许可

个人使用授权（可自用、可在课题组内部使用；禁止转售、禁止二次分发、禁止用于代投稿服务）。见 `free/LICENSE.txt`。
