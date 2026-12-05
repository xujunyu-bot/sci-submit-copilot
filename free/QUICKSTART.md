# 15 分钟上手（Windows 为主）

目标是让你在 15 分钟内、用自己的稿子跑出第一份 `preflight.md`。

## 0–3 分钟：准备 Python

1. 打开 PowerShell（Win+X → 终端）。
2. 输入 `python --version`。显示 `3.12.x` 或更高就跳过下一步。
3. 没有 Python：去 python.org 装 3.12，安装时勾选 **Add python.exe to PATH**。

可选（只有你想让图和 docx 检查走"完整路径"才需要）：

```powershell
python -m pip install Pillow python-docx -i https://pypi.tuna.tsinghua.edu.cn/simple
```

装不上也不影响主流程——工具会降级并明确告诉你"哪一步降级了"。

## 3–5 分钟：自检

把 zip 解压到一个**路径里没有中文和空格**的目录（例如 `D:\tools\sci-prep`），然后：

```powershell
cd D:\tools\sci-prep
python scripts\prep.py doctor
```

七行全绿（或只有 INFO）就可以继续。常见报错：

| 报错 | 原因 | 处理 |
|---|---|---|
| `'python' 不是内部或外部命令` | 没装或没进 PATH | 重装并勾 Add to PATH，或改用 `py -3` |
| `No module named docx` | 没装 python-docx | 见上面那行 pip；或忽略（会降级） |
| `schema/... 不可解析` | 解压不完整 | 重新解压整个 zip，别只拖 scripts 文件夹 |

## 5–10 分钟：拿自己的稿子跑一遍

建一个"投稿专用"文件夹，把材料丢进去（名字随便，中文也行）：

```
D:\paper\my-submission\
   我的稿子 最终版.docx
   图1 结果.png
   SI.docx
```

然后：

```powershell
python scripts\prep.py prepare --source D:\paper\my-submission --out D:\paper\pkg --profile mdpi
```

`--profile` 可选 `mdpi / springer / elsevier / frontiers / bmj / baishideng / generic`。
不确定就先用 `generic`。

跑完 `D:\paper\pkg` 里有：

- `manuscript.docx`、`figures/Fig1.tif`、`supplementary/`……文件已按门户期望改名归位；
- `submission.json`：标题/摘要/关键词/作者/文件清单（缺的字段会留空，等你去补）；
- `preflight.md`：检查报告；有 `blocker` 时命令退出码为 1。

单独重跑检查（只想看结论时）：

```powershell
python scripts\prep.py check --package D:\paper\pkg
```

## 10–15 分钟：消掉 blocker

按这个顺序改，最省时间：

1. `metadata.authors` 为空 → 编辑 `submission.json` 的 `metadata.authors`（或写一个 `authors.json`）。
2. `标题/摘要/关键词` 相关 → 改 `submission.json`，不用重跑 Word。
3. `图 dpi 不足` → 换原图或重新导出，别用插值放大。
4. 双盲相关（`致谢段`/`正文出现邮箱`/`疑似单位行`）→ 把身份信息移到 Title Page；`疑似单位行` 是提醒，确认后可忽略。
5. 改完再跑一次 `prepare`（会重新生成包）或 `check`（只重算报告）。

## 之后：进投稿页

工具到这里就停手了。剩下的步骤（登录、选栏目、上传、确认、点提交）由你在浏览器里完成——这也是它能长期存在的原因。

最后一步 **Submit 永远是你点**。

## 常见问题

**Q：能不能直接帮我投？** 不能，也不打算做。多数出版社条款不允许脚本化投稿。
**Q：要不要联网？** 免费版全程离线，没有任何上传和遥测。
**Q：Mac 能用吗？** Python 部分可以（`python3 scripts/prep.py`），Pro 的浏览器部分需要本机有 Chrome。
**Q：报 blocker 是不是工具坏了？** 不是。blocker 是"投出去会被编辑部退回"的硬伤，正是它值钱的地方。

## 专业版激活（Pro / 课题组）

**0. 先装浏览器依赖（只需一次）**：进到 `runtime` 目录执行 `pnpm install`，然后跑一次 `python scripts\doctor.py`，它会把还缺什么直接告诉你（最常见的就这一条：`runtime/node_modules 缺少 playwright-core`）。


整理和预检不需要授权，装好依赖直接跑。只有 `plan` / `run` / `observe` / `login` / `all` / `submit` 这六步需要 `license.json`——它们会打开浏览器。

**1. 放授权文件**：把卖家发你的 `license.json` 放进投稿包目录，或者用环境变量指过去：

```
set SCI_LICENSE_FILE=D:\keys\license.json
```

**2. 自检一次**：

```
python scripts\license.py verify --file license.json
```

看到 `[有效] you@example.com / pro / 有效` 就行。看到 `[无效]` 就三种原因：邮箱换了、版本不对（pro 的码不能当 group 用）、或者签发时绑了另一台电脑的机器码。

**3. 换电脑/重装**：把 `python scripts\license.py machine` 的输出发给卖家重签，不用重买。

买断版只有一个码，没有订阅、没有续费、也不联网校验——校验在本机完成，断网照常用，你的稿件不会因为我们家的服务器挂掉而卡住。

## 浏览器起不来（专业版）

| 报错 | 原因 | 处理 |
|---|---|---|
| launchPersistentContext: EPERM ... mkdtemp | 系统临时目录不可写（受限环境或公司电脑上很常见） | 先 set TEMP=D:\temp、set TMP=D:\temp（目录要先建好），再跑 |
| ERR_MODULE_NOT_FOUND 指向 playwright-core | 还没装浏览器依赖 | cd runtime 然后 pnpm install |
| 窗口闪一下就关 | 加了 --headless 却想看过程 | 去掉 --headless，配 --hold 600 停在审阅页 |

## 第五步：格式闸门（3 分钟，投稿前必做）

`check` 只说包是完整的；它不说这个包对不对这本刊。投稿类型选错、摘要形态选错，都会被退回草稿。

```bash
# 1) 有事实卡就直接查；没有就拷模板填一张
python scripts/check_journal_fit.py --journal pediatric-pulmonology --package <投稿包目录>

# 2) 如果这本刊还没有卡
cp profiles/factcards/_template.json profiles/factcards/<刊名>.json
# 打开它，把官网 author guidelines 里写的数字逐条抄进去，每条都要贴 URL + 日期 + 原文
```

看到 `VERDICT: PASS` 再往下走；看到 `BLOCK` 说明还没资格上传，按提示改。
`WARN` 多为"官网没写"，需要人工读一遍指南把卡补全。
# 15 分钟上手（Windows 为主）

目标是让你在 15 分钟内、用自己的稿子跑出第一份 `preflight.md`。

## 0–3 分钟：准备 Python

1. 打开 PowerShell（Win+X → 终端）。
2. 输入 `python --version`。显示 `3.12.x` 或更高就跳过下一步。
3. 没有 Python：去 python.org 装 3.12，安装时勾选 **Add python.exe to PATH**。

可选（只有你想让图和 docx 检查走"完整路径"才需要）：

```powershell
python -m pip install Pillow python-docx -i https://pypi.tuna.tsinghua.edu.cn/simple
```

装不上也不影响主流程——工具会降级并明确告诉你"哪一步降级了"。

## 3–5 分钟：自检

把 zip 解压到一个**路径里没有中文和空格**的目录（例如 `D:\tools\sci-prep`），然后：

```powershell
cd D:\tools\sci-prep
python scripts\prep.py doctor
```

七行全绿（或只有 INFO）就可以继续。常见报错：

| 报错 | 原因 | 处理 |
|---|---|---|
| `'python' 不是内部或外部命令` | 没装或没进 PATH | 重装并勾 Add to PATH，或改用 `py -3` |
| `No module named docx` | 没装 python-docx | 见上面那行 pip；或忽略（会降级） |
| `schema/... 不可解析` | 解压不完整 | 重新解压整个 zip，别只拖 scripts 文件夹 |

## 5–10 分钟：拿自己的稿子跑一遍

建一个"投稿专用"文件夹，把材料丢进去（名字随便，中文也行）：

```
D:\paper\my-submission\
   我的稿子 最终版.docx
   图1 结果.png
   SI.docx
```

然后：

```powershell
python scripts\prep.py prepare --source D:\paper\my-submission --out D:\paper\pkg --profile mdpi
```

`--profile` 可选 `mdpi / springer / elsevier / frontiers / bmj / baishideng / generic`。
不确定就先用 `generic`。

跑完 `D:\paper\pkg` 里有：

- `manuscript.docx`、`figures/Fig1.tif`、`supplementary/`……文件已按门户期望改名归位；
- `submission.json`：标题/摘要/关键词/作者/文件清单（缺的字段会留空，等你去补）；
- `preflight.md`：检查报告；有 `blocker` 时命令退出码为 1。

单独重跑检查（只想看结论时）：

```powershell
python scripts\prep.py check --package D:\paper\pkg
```

## 10–15 分钟：消掉 blocker

按这个顺序改，最省时间：

1. `metadata.authors` 为空 → 编辑 `submission.json` 的 `metadata.authors`（或写一个 `authors.json`）。
2. `标题/摘要/关键词` 相关 → 改 `submission.json`，不用重跑 Word。
3. `图 dpi 不足` → 换原图或重新导出，别用插值放大。
4. 双盲相关（`致谢段`/`正文出现邮箱`/`疑似单位行`）→ 把身份信息移到 Title Page；`疑似单位行` 是提醒，确认后可忽略。
5. 改完再跑一次 `prepare`（会重新生成包）或 `check`（只重算报告）。

## 之后：进投稿页

工具到这里就停手了。剩下的步骤（登录、选栏目、上传、确认、点提交）由你在浏览器里完成——这也是它能长期存在的原因。

最后一步 **Submit 永远是你点**。

## 常见问题

**Q：能不能直接帮我投？** 不能，也不打算做。多数出版社条款不允许脚本化投稿。
**Q：要不要联网？** 免费版全程离线，没有任何上传和遥测。
**Q：Mac 能用吗？** Python 部分可以（`python3 scripts/prep.py`），Pro 的浏览器部分需要本机有 Chrome。
**Q：报 blocker 是不是工具坏了？** 不是。blocker 是"投出去会被编辑部退回"的硬伤，正是它值钱的地方。

## 专业版激活（Pro / 课题组）

**0. 先装浏览器依赖（只需一次）**：进到 `runtime` 目录执行 `pnpm install`，然后跑一次 `python scripts\doctor.py`，它会把还缺什么直接告诉你（最常见的就这一条：`runtime/node_modules 缺少 playwright-core`）。


整理和预检不需要授权，装好依赖直接跑。只有 `plan` / `run` / `observe` / `login` / `all` / `submit` 这六步需要 `license.json`——它们会打开浏览器。

**1. 放授权文件**：把卖家发你的 `license.json` 放进投稿包目录，或者用环境变量指过去：

```
set SCI_LICENSE_FILE=D:\keys\license.json
```

**2. 自检一次**：

```
python scripts\license.py verify --file license.json
```

看到 `[有效] you@example.com / pro / 有效` 就行。看到 `[无效]` 就三种原因：邮箱换了、版本不对（pro 的码不能当 group 用）、或者签发时绑了另一台电脑的机器码。

**3. 换电脑/重装**：把 `python scripts\license.py machine` 的输出发给卖家重签，不用重买。

买断版只有一个码，没有订阅、没有续费、也不联网校验——校验在本机完成，断网照常用，你的稿件不会因为我们家的服务器挂掉而卡住。

## 浏览器起不来（专业版）

| 报错 | 原因 | 处理 |
|---|---|---|
| launchPersistentContext: EPERM ... mkdtemp | 系统临时目录不可写（受限环境或公司电脑上很常见） | 先 set TEMP=D:\temp、set TMP=D:\temp（目录要先建好），再跑 |
| ERR_MODULE_NOT_FOUND 指向 playwright-core | 还没装浏览器依赖 | cd runtime 然后 pnpm install |
| 窗口闪一下就关 | 加了 --headless 却想看过程 | 去掉 --headless，配 --hold 600 停在审阅页 |

## 第五步：格式闸门（3 分钟，投稿前必做）

`check` 只说包是完整的；它不说这个包对不对这本刊。投稿类型选错、摘要形态选错，都会被退回草稿。

```bash
# 1) 有事实卡就直接查；没有就拷模板填一张
python scripts/check_journal_fit.py --journal pediatric-pulmonology --package <投稿包目录>

# 2) 如果这本刊还没有卡
cp profiles/factcards/_template.json profiles/factcards/<刊名>.json
# 打开它，把官网 author guidelines 里写的数字逐条抄进去，每条都要贴 URL + 日期 + 原文
```

看到 `VERDICT: PASS` 再往下走；看到 `BLOCK` 说明还没资格上传，按提示改。
`WARN` 多为"官网没写"，需要人工读一遍指南把卡补全。
# 15 分钟上手（Windows 为主）

目标是让你在 15 分钟内、用自己的稿子跑出第一份 `preflight.md`。

## 0–3 分钟：准备 Python

1. 打开 PowerShell（Win+X → 终端）。
2. 输入 `python --version`。显示 `3.12.x` 或更高就跳过下一步。
3. 没有 Python：去 python.org 装 3.12，安装时勾选 **Add python.exe to PATH**。

可选（只有你想让图和 docx 检查走"完整路径"才需要）：

```powershell
python -m pip install Pillow python-docx -i https://pypi.tuna.tsinghua.edu.cn/simple
```

装不上也不影响主流程——工具会降级并明确告诉你"哪一步降级了"。

## 3–5 分钟：自检

把 zip 解压到一个**路径里没有中文和空格**的目录（例如 `D:\tools\sci-prep`），然后：

```powershell
cd D:\tools\sci-prep
python scripts\prep.py doctor
```

七行全绿（或只有 INFO）就可以继续。常见报错：

| 报错 | 原因 | 处理 |
|---|---|---|
| `'python' 不是内部或外部命令` | 没装或没进 PATH | 重装并勾 Add to PATH，或改用 `py -3` |
| `No module named docx` | 没装 python-docx | 见上面那行 pip；或忽略（会降级） |
| `schema/... 不可解析` | 解压不完整 | 重新解压整个 zip，别只拖 scripts 文件夹 |

## 5–10 分钟：拿自己的稿子跑一遍

建一个"投稿专用"文件夹，把材料丢进去（名字随便，中文也行）：

```
D:\paper\my-submission\
   我的稿子 最终版.docx
   图1 结果.png
   SI.docx
```

然后：

```powershell
python scripts\prep.py prepare --source D:\paper\my-submission --out D:\paper\pkg --profile mdpi
```

`--profile` 可选 `mdpi / springer / elsevier / frontiers / bmj / baishideng / generic`。
不确定就先用 `generic`。

跑完 `D:\paper\pkg` 里有：

- `manuscript.docx`、`figures/Fig1.tif`、`supplementary/`……文件已按门户期望改名归位；
- `submission.json`：标题/摘要/关键词/作者/文件清单（缺的字段会留空，等你去补）；
- `preflight.md`：检查报告；有 `blocker` 时命令退出码为 1。

单独重跑检查（只想看结论时）：

```powershell
python scripts\prep.py check --package D:\paper\pkg
```

## 10–15 分钟：消掉 blocker

按这个顺序改，最省时间：

1. `metadata.authors` 为空 → 编辑 `submission.json` 的 `metadata.authors`（或写一个 `authors.json`）。
2. `标题/摘要/关键词` 相关 → 改 `submission.json`，不用重跑 Word。
3. `图 dpi 不足` → 换原图或重新导出，别用插值放大。
4. 双盲相关（`致谢段`/`正文出现邮箱`/`疑似单位行`）→ 把身份信息移到 Title Page；`疑似单位行` 是提醒，确认后可忽略。
5. 改完再跑一次 `prepare`（会重新生成包）或 `check`（只重算报告）。

## 之后：进投稿页

工具到这里就停手了。剩下的步骤（登录、选栏目、上传、确认、点提交）由你在浏览器里完成——这也是它能长期存在的原因。

最后一步 **Submit 永远是你点**。

## 常见问题

**Q：能不能直接帮我投？** 不能，也不打算做。多数出版社条款不允许脚本化投稿。
**Q：要不要联网？** 免费版全程离线，没有任何上传和遥测。
**Q：Mac 能用吗？** Python 部分可以（`python3 scripts/prep.py`），Pro 的浏览器部分需要本机有 Chrome。
**Q：报 blocker 是不是工具坏了？** 不是。blocker 是"投出去会被编辑部退回"的硬伤，正是它值钱的地方。

## 专业版激活（Pro / 课题组）

**0. 先装浏览器依赖（只需一次）**：进到 `runtime` 目录执行 `pnpm install`，然后跑一次 `python scripts\doctor.py`，它会把还缺什么直接告诉你（最常见的就这一条：`runtime/node_modules 缺少 playwright-core`）。


整理和预检不需要授权，装好依赖直接跑。只有 `plan` / `run` / `observe` / `login` / `all` / `submit` 这六步需要 `license.json`——它们会打开浏览器。

**1. 放授权文件**：把卖家发你的 `license.json` 放进投稿包目录，或者用环境变量指过去：

```
set SCI_LICENSE_FILE=D:\keys\license.json
```

**2. 自检一次**：

```
python scripts\license.py verify --file license.json
```

看到 `[有效] you@example.com / pro / 有效` 就行。看到 `[无效]` 就三种原因：邮箱换了、版本不对（pro 的码不能当 group 用）、或者签发时绑了另一台电脑的机器码。

**3. 换电脑/重装**：把 `python scripts\license.py machine` 的输出发给卖家重签，不用重买。

买断版只有一个码，没有订阅、没有续费、也不联网校验——校验在本机完成，断网照常用，你的稿件不会因为我们家的服务器挂掉而卡住。

## 浏览器起不来（专业版）

| 报错 | 原因 | 处理 |
|---|---|---|
| launchPersistentContext: EPERM ... mkdtemp | 系统临时目录不可写（受限环境或公司电脑上很常见） | 先 set TEMP=D:\temp、set TMP=D:\temp（目录要先建好），再跑 |
| ERR_MODULE_NOT_FOUND 指向 playwright-core | 还没装浏览器依赖 | cd runtime 然后 pnpm install |
| 窗口闪一下就关 | 加了 --headless 却想看过程 | 去掉 --headless，配 --hold 600 停在审阅页 |

## 第五步：格式闸门（3 分钟，投稿前必做）

`check` 只说包是完整的；它不说这个包对不对这本刊。投稿类型选错、摘要形态选错，都会被退回草稿。

```bash
# 1) 有事实卡就直接查；没有就拷模板填一张
python scripts/check_journal_fit.py --journal pediatric-pulmonology --package <投稿包目录>

# 2) 如果这本刊还没有卡
cp profiles/factcards/_template.json profiles/factcards/<刊名>.json
# 打开它，把官网 author guidelines 里写的数字逐条抄进去，每条都要贴 URL + 日期 + 原文
```

看到 `VERDICT: PASS` 再往下走；看到 `BLOCK` 说明还没资格上传，按提示改。
`WARN` 多为"官网没写"，需要人工读一遍指南把卡补全。
# 15 分钟上手（Windows 为主）

目标是让你在 15 分钟内、用自己的稿子跑出第一份 `preflight.md`。

## 0–3 分钟：准备 Python

1. 打开 PowerShell（Win+X → 终端）。
2. 输入 `python --version`。显示 `3.12.x` 或更高就跳过下一步。
3. 没有 Python：去 python.org 装 3.12，安装时勾选 **Add python.exe to PATH**。

可选（只有你想让图和 docx 检查走"完整路径"才需要）：

```powershell
python -m pip install Pillow python-docx -i https://pypi.tuna.tsinghua.edu.cn/simple
```

装不上也不影响主流程——工具会降级并明确告诉你"哪一步降级了"。

## 3–5 分钟：自检

把 zip 解压到一个**路径里没有中文和空格**的目录（例如 `D:\tools\sci-prep`），然后：

```powershell
cd D:\tools\sci-prep
python scripts\prep.py doctor
```

七行全绿（或只有 INFO）就可以继续。常见报错：

| 报错 | 原因 | 处理 |
|---|---|---|
| `'python' 不是内部或外部命令` | 没装或没进 PATH | 重装并勾 Add to PATH，或改用 `py -3` |
| `No module named docx` | 没装 python-docx | 见上面那行 pip；或忽略（会降级） |
| `schema/... 不可解析` | 解压不完整 | 重新解压整个 zip，别只拖 scripts 文件夹 |

## 5–10 分钟：拿自己的稿子跑一遍

建一个"投稿专用"文件夹，把材料丢进去（名字随便，中文也行）：

```
D:\paper\my-submission\
   我的稿子 最终版.docx
   图1 结果.png
   SI.docx
```

然后：

```powershell
python scripts\prep.py prepare --source D:\paper\my-submission --out D:\paper\pkg --profile mdpi
```

`--profile` 可选 `mdpi / springer / elsevier / frontiers / bmj / baishideng / generic`。
不确定就先用 `generic`。

跑完 `D:\paper\pkg` 里有：

- `manuscript.docx`、`figures/Fig1.tif`、`supplementary/`……文件已按门户期望改名归位；
- `submission.json`：标题/摘要/关键词/作者/文件清单（缺的字段会留空，等你去补）；
- `preflight.md`：检查报告；有 `blocker` 时命令退出码为 1。

单独重跑检查（只想看结论时）：

```powershell
python scripts\prep.py check --package D:\paper\pkg
```

## 10–15 分钟：消掉 blocker

按这个顺序改，最省时间：

1. `metadata.authors` 为空 → 编辑 `submission.json` 的 `metadata.authors`（或写一个 `authors.json`）。
2. `标题/摘要/关键词` 相关 → 改 `submission.json`，不用重跑 Word。
3. `图 dpi 不足` → 换原图或重新导出，别用插值放大。
4. 双盲相关（`致谢段`/`正文出现邮箱`/`疑似单位行`）→ 把身份信息移到 Title Page；`疑似单位行` 是提醒，确认后可忽略。
5. 改完再跑一次 `prepare`（会重新生成包）或 `check`（只重算报告）。

## 之后：进投稿页

工具到这里就停手了。剩下的步骤（登录、选栏目、上传、确认、点提交）由你在浏览器里完成——这也是它能长期存在的原因。

最后一步 **Submit 永远是你点**。

## 常见问题

**Q：能不能直接帮我投？** 不能，也不打算做。多数出版社条款不允许脚本化投稿。
**Q：要不要联网？** 免费版全程离线，没有任何上传和遥测。
**Q：Mac 能用吗？** Python 部分可以（`python3 scripts/prep.py`），Pro 的浏览器部分需要本机有 Chrome。
**Q：报 blocker 是不是工具坏了？** 不是。blocker 是"投出去会被编辑部退回"的硬伤，正是它值钱的地方。

## 专业版激活（Pro / 课题组）

**0. 先装浏览器依赖（只需一次）**：进到 `runtime` 目录执行 `pnpm install`，然后跑一次 `python scripts\doctor.py`，它会把还缺什么直接告诉你（最常见的就这一条：`runtime/node_modules 缺少 playwright-core`）。


整理和预检不需要授权，装好依赖直接跑。只有 `plan` / `run` / `observe` / `login` / `all` / `submit` 这六步需要 `license.json`——它们会打开浏览器。

**1. 放授权文件**：把卖家发你的 `license.json` 放进投稿包目录，或者用环境变量指过去：

```
set SCI_LICENSE_FILE=D:\keys\license.json
```

**2. 自检一次**：

```
python scripts\license.py verify --file license.json
```

看到 `[有效] you@example.com / pro / 有效` 就行。看到 `[无效]` 就三种原因：邮箱换了、版本不对（pro 的码不能当 group 用）、或者签发时绑了另一台电脑的机器码。

**3. 换电脑/重装**：把 `python scripts\license.py machine` 的输出发给卖家重签，不用重买。

买断版只有一个码，没有订阅、没有续费、也不联网校验——校验在本机完成，断网照常用，你的稿件不会因为我们家的服务器挂掉而卡住。

## 浏览器起不来（专业版）

| 报错 | 原因 | 处理 |
|---|---|---|
| launchPersistentContext: EPERM ... mkdtemp | 系统临时目录不可写（受限环境或公司电脑上很常见） | 先 set TEMP=D:\temp、set TMP=D:\temp（目录要先建好），再跑 |
| ERR_MODULE_NOT_FOUND 指向 playwright-core | 还没装浏览器依赖 | cd runtime 然后 pnpm install |
| 窗口闪一下就关 | 加了 --headless 却想看过程 | 去掉 --headless，配 --hold 600 停在审阅页 |
