# 投稿前格式闸门（Pre-submission Gate）

> `prep.py check` 查的是**包完整不完整**：文件在不在、图 dpi 够不够、双盲有没有漏身份。
> 这份 SOP 查的是另一件事：**这个包对不对这本刊**。
>
> 两件事都做，才叫"可以点提交了"。

---

## 0. 为什么单独要一道闸门（一个真实案例）

2026-12 一份系统评价投稿，科学问题没被质疑，被编辑部退回 draft，理由两条：

1. **文章类型选错**——SR/MA 被当 Original Article 投了。该刊明写："We do not publish systematic review and meta-analysis as Original Article. Kindly submit under **Review** article type."
2. **摘要形态错**——Review 要**非结构式**摘要，稿子里是 Background/Methods/Results/Conclusions 四段式。

两条都不是"不知道"，而是**投稿那一刻没去官网核对，凭习惯和上一本刊的记忆在做**。所以这道闸门的重点不是多加几个检查项，而是**把"以刊物原文为准"变成流水线上一个必须留下证据的步骤**。

---

## 1. 一条铁律

**格式只认刊物自己写下的原文。** LetPub、投稿经验帖、"我上次投别的刊是这样"、模板站——**只能用来定位，不能用来定案**。

落地方式：每一次格式判断必须能指向

- 一个 **URL**（刊物作者指南页或投稿门户的 Info 页），
- 一个**抓取日期**，
- 一段**官网原文**（逐字，不是转述）。

三者缺一，这个判断就还没完成。这就是**期刊事实卡**（`profiles/factcards/<slug>.json`）。

---

## 2. Gate 0：先建卡，再动排版

顺序必须是：**建卡 → 按卡排版 → 按卡自检 → 才允许打开门户**。反过来做（先排版再看要求）必然返工，因为排版决策已经散在十几个文件里。

建卡动作（10 分钟，一次投入，全篇受用）：

1. 打开刊物官网的 **Author Guidelines / Instructions for Authors**（Wiley: `onlinelibrary.wiley.com/page/journal/<issn>/homepage/forauthors.html`；Elsevier: `.../guide-for-authors`；Springer: `link.springer.com/journal/<id>/submission-guidelines`）。
2. 找 **Manuscript Categories / Article Types**，把每个类型的限制**逐字**抄进 `evidence`，再落到 `article_types`。
3. 找 **Abstract**，确认 structured 还是 unstructured、多少词。
4. 找 **Length / References / Tables and Figures** 的上限。
5. 找 **Declarations / Required statements** 的小节名（各社叫法不同：CRediT vs Author Contributions、Competing interests vs Conflict of Interest）。
6. 官网没写的（例如 Review 的文献上限），**填 `null` 并写进 `unknowns`**，不要拿 Original Article 的数字顶替。
7. 存为 `profiles/factcards/<slug>.json`，`captured` 填今天。

模板：`profiles/factcards/_template.json`。现成示例：`profiles/factcards/pediatric-pulmonology.json`。

> 官网被 Cloudflare 挡住时不要凭记忆填。三条替代路径按可信度排序：① 浏览器打开并自己过人机验证；② **编辑部来信 / 门户 Info 页里的原文**（刊物自己说的，可信度等同官网）；③ 高校图书馆订阅页转载。第三方汇总站只能用来"定位去哪一节找"，不能作为数字来源。

---

## 3. Gate 1：文章类型 = 设计映射，不是习惯

**系统评价 / Meta 分析 / 范围综述——默认不是 Original Article。** 大量呼吸、儿科、感染病刊把它归到 **Review**，少数单列 "Systematic Review" 类型，极少数才收在 Original Research 里。

| 研究设计 | 常见归属 | 必须核对 |
|---|---|---|
| 系统评价 / Meta 分析 | Review、Systematic Review | 该刊是否单列 SR 类型；SR 是否"受邀综述"（invited only） |
| 范围综述 / 叙述性综述 | Review | 是否只收 invited |
| RCT / 队列 / 病例对照 / 横断面 | Original Article | 有没有"必须注册"的要求 |
| 诊断准确性 | Original Article / Diagnostic | 是否要求 STARD |
| 病例报告 | Case Report | 是否只收有教学价值的 |

---

## 4. Gate 2：摘要形态（structured vs unstructured）

选错文章类型的连带后果就是摘要形态错，这两道门必须连做。

- **structured**：Background / Methods / Results / Conclusions 加粗小标题，每段 2–4 句。
- **unstructured**：一整段或 3–4 个自然段，**不出现小标题**；词数上限一样受约束。

改写要点（**保留全部数字**）：

- 只删小标题，不改句子顺序，不合并方法细节；
- 非结构式摘要里通常要把"注册号 + 数据库 + 检索截止日"塞进同一句，否则 Methods 信息丢失；
- 改完重数词数，并确认摘要里的数字与正文、表格逐字一致。

---

## 5. Gate 3：体量与展示项（四个数字）

| 项目 | 怎么数 | 常见上限 |
|---|---|---|
| 摘要词数 | Abstract 标题到 Keywords 之前 | 200–350（多数 250） |
| 正文词数 | Introduction 到 Declarations 之前（**不含**摘要、参考文献、图注、表格） | 3,000–4,000 |
| 参考文献条数 | References 下 `1.` 开头的条目数 | 30–60 |
| 展示项 | 图文件数 + 表文件数（**合计**，不是各算） | 常见 5–8 |

最容易翻车的是 **"图 3 + 表 3 = 6，但上限是合计 4"**，以及**换刊后旧刊的 40 条文献上限不适用**（Review 常无明确上限，此时填 `null` 让脚本 WARN，而不是沿用旧数字）。

超限的固定手法：

- 次要结局的森林图 → Supplementary Figure；
- 证据等级表（GRADE/SoF）→ Supplementary Table；
- 与正文表格数字不一致的探索性图 → 直接撤掉（图是负资产）；
- 参考文献按"每 500 词 ≈ 5 条"压缩，先删只用于背景铺陈的引用。

---

## 6. Gate 4：文件与命名

1. 主文件是否**自带标题页**（Wiley 等门户的 Main Document 没有独立 Title Page 槽位，标题页必须在正文文件第一段）。
2. 图是否**单独文件 + 300 dpi TIFF/RGB**（多数刊不接受图嵌在 docx 里当正式图件）。
3. 文件名是否可读（`Figure2_forest_picu.tif`，不是 `image001.tif`）。
4. 补充材料是否已按**读者视角**合并（一个附录 + 一个数据表，而不是 11 个碎文件）。
5. 每个文件在门户里被归到哪个槽位（Main Document / Figure / Supplementary / Checklist / Ethics）是否与刊物要求一致。

---

## 7. Gate 5：声明与清单

按事实卡 `required_declarations` 逐条核对小节名——**名字错了等于没写**，预检按名字匹配。

系统评价另加：

- PRISMA 2020 清单（27 项）作为独立文件上传；
- 注册号（PROSPERO CRD）写在摘要与 Methods 里；
- 若无伦理批件（纯文献研究），准备一段 "Ethics approval not applicable" 说明，部分刊要求单独上传 PDF。

---

## 8. Gate 6：门户字段自检

门户里的错误一半来自"没看清题目"，一半来自"默认值"：

- 文章类型下拉（**再次确认**，不要沿用上次默认项）；
- 通讯作者是**单选**还是可多选（Wiley 的单选 radio 意味着只能指定一位 responsible corresponding author，其余通讯身份只能写进标题页）；
- 提交代理（Submitting Agent）与账户邮箱是否一致；
- 勾选声明（COI、AIGC 使用、数据共享、伦理）逐条读，不要全选；
- 文件槽位是否与 Gate 4 的映射一致；
- **返修时**改过文章类型，上传步骤会被重置，主文件必须"先删后传"。

---

## 9. Gate 7：提交前一刻的三问

点 Submit 之前，用 30 秒回答：

1. **文章类型**：我选的是事实卡 `design_to_article_type` 给出的那个吗？
2. **摘要**：形态（structured/unstructured）与词数，和事实卡一致吗？
3. **展示项与文献**：合计数量、条数都在卡内吗？

三问答不上来，就回 Gate 0 重读官网原文。

---

## 10. 机器检查（顺序执行，全 PASS 才允许打开门户）

```powershell
cd D:\tools\sci-prep

# 1) 包自身：文件、图 dpi、双盲、schema
python scripts\prep.py check --package D:\paper\pkg

# 2) 对不对这本刊：类型 / 摘要形态 / 体量 / 展示项 / 声明 / 关键词 / 标题
python scripts\check_journal_fit.py --journal pediatric-pulmonology --package D:\paper\pkg

# 3) 参考文献六道门（专业版）
python scripts\check_refs.py --docx D:\paper\pkg\manuscript.docx
```

任一脚本报 `blocker`，**不要上传**；改完重跑，直到 `VERDICT: PASS`。

`check_journal_fit.py` 的退出码：`0` 通过（允许 warn）、`1` 有 blocker、`2` 参数或找不到事实卡。

它会检查：

| code | 含义 |
|---|---|
| `card.no_evidence` / `card.no_provenance` | 事实卡没有原文或抓取日期——规则来路不明，直接拦 |
| `type.design_mismatch` | 设计（如 systematic review）与所选文章类型不一致 |
| `type.unknown` | 选的文章类型不在事实卡列表里 |
| `abstract.structured_but_unstructured_required` | 该刊该类型要非结构式，你交的是结构式 |
| `abstract.too_long` / `body.too_long` / `refs.too_many` / `display.too_many` | 超限 |
| `declarations.missing` | 缺声明小节（按名字匹配） |
| `keywords.too_few` / `keywords.too_many` / `title.too_long` | 关键词、标题 |
| `card.unknown` | 事实卡没覆盖的项——**WARN，不是通过**，要你去官网核实 |

---

## 11. 反面清单（"以为对"的十种死法）

1. 以为 SR/MA 一定是 Original Article。
2. 以为摘要模板可以跨刊复用（structured/unstructured 由类型决定）。
3. 以为字数按 Word 的"字数"算（Word 含图注与表格，脚本只算正文）。
4. 以为图 4 表 2 是"4 个图 + 2 个表"（上限按合计）。
5. 以为换个刊只要改封面信（类型、摘要、文献上限、声明名全变）。
6. 以为官网打不开就凭记忆填（应走验证/来信原文）。
7. 以为声明小节名可以自拟（预检按名字匹配）。
8. 以为补充材料越多越全（11 个碎文件不如 2 个成册文件）。
9. 以为门户里的默认选项是"上次的设置"（多数是刊物默认，且可能不是你上次选的）。
10. 以为提交前再看一眼来不及（十分钟能救一次返修，返修动辄两周）。

---

## 12. 记录表（每次投稿填一行，攒三次就能预判哪家最磨人）

| 日期 | 期刊 | 类型 | 摘要形态 | 正文/上限 | 文献/上限 | 展示项/上限 | 闸门结果 | 门户结果 | 备注 |
|---|---|---|---|---|---|---|---|---|---|
| 2026-12-02 | Pediatric Pulmonology | Original ✗ | structured ✗ | 3,364/3,500 | 26/40 | 5/6 | 未跑（教训） | 被退回 draft | 类型与摘要形态双错 |
| 2026-12-05 | Pediatric Pulmonology | Review ✓ | unstructured ✓ | 3,364/4,000 | 26/? | 5/? | PASS | 待提交 | 改类型后上传步骤被重置 |
