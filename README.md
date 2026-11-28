# SCI Submission Copilot · 免费版

把定稿论文整理成期刊能直接收的**投稿包**，再跑一遍**投稿前预检**。
全程本地：不联网、不登录、不上传稿件、不替你点提交。

**[⬇ 下载免费版 `sci-submission-copilot-free-1.1.0.zip`](sci-submission-copilot-free-1.1.0.zip)**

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
pip install -r requirements.txt
python prep.py doctor
python prep.py prepare --source D:\paper --out D:\pkg --profile mdpi
python prep.py check --package D:\pkg
```

- `doctor`：检查 Python ≥ 3.10、Pillow、python-docx、期刊 profile、demo 包
- `prepare`：文件改名归位 → 图转 300 dpi TIFF → 清 docx 元数据 → 生成 `submission.json`
- `check`：约 40 条规则，`blocker` 是"投出去会被退回"的硬伤，`warn` 是提醒

内置 `demo-package/`，不想动自己的稿子就先跑它，输出应当是 `blocker=0 warn=2 info=2`。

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

装不上、报错看不懂、某个刊的页面跟配置对不上——开 issue 或到上面的 Discussion 里说，附上 `python prep.py doctor` 的输出。

## 许可

个人使用授权（免费版可自用与课题组内使用，禁止转售与二次分发）。见包内 `LICENSE.txt`。
