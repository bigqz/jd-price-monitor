# 🛒 京东价格监控工具

定时监控京东商品价格，价格变化时通过飞书通知你！

## 功能特点

- ✅ 定时检查商品价格（可配置间隔）
- ✅ 价格变化飞书即时通知
- ✅ 支持监控多个商品
- ✅ 价格历史记录保存

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置

复制 `config_template.py` 为 `config.py`，填入你的配置：

```python
# config.py
FEISHU_WEBHOOK_URL = "https://open.feishu.cn/open-apis/bot/v2/hook/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"

PRODUCT_URLS = [
    "https://item.jd.com/100086924064.html",  # 你的商品链接
]
```

### 3. 获取飞书Webhook

1. 打开飞书群聊 → 设置 → 群机器人
2. 添加机器人 → 选择"自定义机器人"
3. 复制Webhook地址填入配置

### 4. 运行

```bash
python jd_price_monitor.py
```

## 配置说明

| 配置项 | 说明 | 示例 |
|--------|------|------|
| FEISHU_WEBHOOK_URL | 飞书机器人Webhook地址 | https://open.feishu.cn/open-apis/bot/v2/hook/xxx |
| PRODUCT_URLS | 监控的商品链接列表 | ["https://item.jd.com/100086924064.html", "https://item.jd.com/100012043978.html"] |
| CHECK_INTERVAL_HOURS | 检查间隔（小时） | 1 |

## 商品ID获取

商品链接：https://item.jd.com/100086924064.html

ID = 100086924064

## 注意事项

- 京东可能有反爬机制，建议适当增加检查间隔
- 如遇频繁请求被封，可以考虑使用代理IP
- 请遵守京东robots.txt和使用条款

## 许可证

MIT
