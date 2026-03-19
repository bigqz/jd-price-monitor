# 配置文件模板
# 复制此文件为 config.py，并填写你的信息

# 飞书机器人 Webhook 地址
# 示例：
# https://open.feishu.cn/open-apis/bot/v2/hook/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
FEISHU_WEBHOOK_URL = ""

# 监控的京东商品链接（支持多个）
# 也支持直接填商品ID（纯数字）
PRODUCT_URLS = [
    "https://item.jd.com/100086924064.html",
    # "https://item.jd.com/100012043978.html",
]

# 价格检查间隔（小时）
CHECK_INTERVAL_HOURS = 1
