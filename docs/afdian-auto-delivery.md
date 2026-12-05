# 爱发电自动发货（创作者侧）

这套东西分两层，别混：

| 层 | 谁在处理 | 负责什么 |
|---|---|---|
| 爱发电「自动发货」字段 | 爱发电自己 | 买家付款后立刻看到的那段文字（下载链接 + 说明） |
| `tools/afdian_deliver.py` | 你的电脑 | 轮询订单、生成 **按订单绑定的 license.json**、写发货单、可选发邮件 |

免费版不需要授权文件，所以「自动发货」字段写下载链接就够了。
专业版要绑定授权，才需要这个脚本 —— 它把 `license.json` 生成好，你把内容贴进发货单或让脚本直接发邮件。

## 1. 拿 API 凭据

1. 爱发电后台 → 开发者 → API，拿到 **user_id** 和 **token**。
2. 复制一个 `plan_id`：商品编辑页地址或商品列表里能看到每个方案的 id。
3. 初始化配置：

```bash
python tools/afdian_deliver.py init
# 编辑 ~/.afdian/config.json，填 user_id / token，并把 plans 里的 <plan_id> 换成真实 id
```

配置长这样（一个方案一条，免费版可以只写 `download`）：

```json
{
  "user_id": "xxxx",
  "token": "yyyy",
  "license_secret": "自动生成，别外泄",
  "plans": {
    "a1b2c3": {
      "name": "SCI 投稿前置整理 · 免费版",
      "package": "sci-submission-copilot-free",
      "download": "https://github.com/xujunyu-bot/sci-submit-copilot",
      "note": "免费版无需授权文件，下载即用。"
    },
    "d4e5f6": {
      "name": "SCI 投稿前置整理 · 专业版",
      "package": "sci-submission-copilot-pro",
      "download": "<你的网盘或直链>",
      "note": "授权文件见下。"
    }
  }
}
```

## 2. 跑起来

```bash
# 先离线自检，不碰网络
python tools/afdian_deliver.py selftest

# 拉一次订单，把新付款的发货单写到 ~/.afdian/outbox/
python tools/afdian_deliver.py poll

# 只看不发
python tools/afdian_deliver.py poll --dry-run

# 常驻，每 5 分钟拉一次
python tools/afdian_deliver.py watch --interval 300
```

`outbox/` 里每个订单两个文件：`<订单号>.txt`（可直接贴进爱发电私信的发货单）
和 `<订单号>.license.json`（给专业版用户）。

Windows 计划任务（每 5 分钟一次，开机自启）：

```powershell
schtasks /create /tn "afdian-deliver" /sc minute /mo 5 /tr ^
  "python C:\path\to\sci-submit-copilot\tools\afdian_deliver.py poll" /f
```

## 3. 授权文件怎么落到用户那边

1. 用户拿到 zip 和 `license.json`；
2. 把 `license.json` 放到解压目录根下（和 `prep.py` 同级）；
3. 运行 `python prep.py doctor`，会打印授权状态。

`license.json` 里的 `trade` + `licensee` 绑定了订单号与买家，转给别人对不上号。
校验：

```bash
python tools/afdian_deliver.py verify ~/.afdian/outbox/20261205002.license.json
```

## 4. 常见错误

| 现象 | 原因 | 处理 |
|---|---|---|
| `api error ec=...` | 签名错或 token 失效 | 检查 `license_secret` 之外的 token；签名算法 `md5(token + 'params' + params + 'ts' + ts + 'user_id' + user_id + token)` |
| 订单拉到了但没发 | 订单状态不是 2（已完成） | 未付款/退款单会被跳过，这是故意的 |
| `plan_id ... not in config` | 后台新增了方案，配置没加 | 补一条 `plans` |
| 重复发货 | `state.json` 被删 | 别删 `~/.afdian/state.json`，它记着已发订单号 |
| 邮件没发出去 | smtp 没配 | 不配也行，`outbox/` 里的 txt 手动贴 |

## 5. 0.01 元引流款的建议

- 单独建一个方案（或商品），标题写“免费版 · 一分钱拿走”，价格 0.01 元；
- 自动发货字段直接给 GitHub 仓库链接，不给网盘 —— 免费版更新频繁，仓库永远是最新的；
- 发货话术里放一句升级引导：“专业版含浏览器驱动与六个门户配置，商品页右上角”。
- 引流款唯一的成本是爱发电的手续费，注意最低结算门槛。
