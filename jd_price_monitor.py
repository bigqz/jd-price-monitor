"""
京东商品价格监控工具
功能：定时监控京东商品价格，价格变化时通过飞书通知
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import requests
from apscheduler.schedulers.blocking import BlockingScheduler

try:
    from config import (  # type: ignore
        CHECK_INTERVAL_HOURS,
        FEISHU_WEBHOOK_URL,
        PRODUCT_URLS,
    )
except ImportError:
    # 未配置 config.py 时使用默认值，便于先运行脚本查看提示
    FEISHU_WEBHOOK_URL = ""
    PRODUCT_URLS = []
    CHECK_INTERVAL_HOURS = 1


DATA_FILE = "price_history.json"
PRICE_API_TEMPLATE = "https://p.3.cn/prices/mgets?skuIds=J_{product_id}"
JD_ITEM_URL_TEMPLATE = "https://item.jd.com/{product_id}.html"
REQUEST_TIMEOUT = 12


class JDPriceMonitor:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
                ),
                "Accept": "application/json,text/html,*/*",
                "Accept-Language": "zh-CN,zh;q=0.9",
            }
        )
        self.price_history: Dict[str, List[Dict[str, object]]] = self._load_history()
        self.watch_list = self._build_watch_list(PRODUCT_URLS)

    def _load_history(self) -> Dict[str, List[Dict[str, object]]]:
        if not os.path.exists(DATA_FILE):
            return {}

        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save_history(self) -> None:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(self.price_history, f, ensure_ascii=False, indent=2)

    def _extract_product_id(self, url_or_id: str) -> Optional[str]:
        value = (url_or_id or "").strip()
        if not value:
            return None

        if value.isdigit():
            return value

        match = re.search(r"/(\d{6,})\.html", value)
        if match:
            return match.group(1)

        fallback = re.search(r"(\d{6,})", value)
        return fallback.group(1) if fallback else None

    def _normalize_item_url(self, url_or_id: str, product_id: str) -> str:
        value = (url_or_id or "").strip()
        if value.startswith("http://") or value.startswith("https://"):
            return value
        return JD_ITEM_URL_TEMPLATE.format(product_id=product_id)

    def _build_watch_list(self, product_urls: List[str]) -> List[Tuple[str, str]]:
        watch_list: List[Tuple[str, str]] = []
        for raw in product_urls:
            product_id = self._extract_product_id(raw)
            if not product_id:
                print(f"跳过无效商品链接/ID: {raw}")
                continue

            item_url = self._normalize_item_url(raw, product_id)
            watch_list.append((product_id, item_url))
        return watch_list

    def _fetch_price(self, product_id: str) -> Optional[float]:
        try:
            api_url = PRICE_API_TEMPLATE.format(product_id=product_id)
            response = self.session.get(api_url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()

            data = response.json()
            if not data or not isinstance(data, list):
                return None

            raw_price = data[0].get("p")
            if raw_price in (None, "", "-1"):
                return None
            return float(raw_price)
        except Exception as exc:
            print(f"获取价格失败（{product_id}）: {exc}")
            return None

    def _fetch_product_name(self, product_id: str, item_url: str) -> str:
        try:
            response = self.session.get(item_url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            match = re.search(r"<title>(.*?)</title>", response.text, re.IGNORECASE)
            if not match:
                return f"商品{product_id}"
            title = match.group(1).strip()
            title = title.replace("- 京东", "").replace("-京东", "").strip()
            return title or f"商品{product_id}"
        except Exception:
            return f"商品{product_id}"

    def _send_feishu_notification(
        self,
        product_id: str,
        item_url: str,
        product_name: str,
        old_price: float,
        new_price: float,
    ) -> None:
        if not FEISHU_WEBHOOK_URL:
            print("未配置飞书 Webhook，跳过通知。")
            return

        delta = new_price - old_price
        percent = (delta / old_price * 100) if old_price > 0 else 0
        direction = "上涨" if delta > 0 else "下降"

        message_text = (
            "【京东价格变动提醒】\n"
            f"商品：{product_name}\n"
            f"商品ID：{product_id}\n"
            f"旧价格：¥{old_price:.2f}\n"
            f"新价格：¥{new_price:.2f}\n"
            f"变化：{direction} ¥{abs(delta):.2f} ({percent:+.2f}%)\n"
            f"链接：{item_url}\n"
            f"时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )

        payload = {"msg_type": "text", "content": {"text": message_text}}

        try:
            response = requests.post(FEISHU_WEBHOOK_URL, json=payload, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            result = response.json()
            if result.get("code") == 0:
                print(f"飞书通知发送成功：{product_name}")
            else:
                print(f"飞书通知发送失败：{result}")
        except Exception as exc:
            print(f"发送飞书通知失败：{exc}")

    def check_price(self) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n[{now}] 开始执行价格检查...")

        if not self.watch_list:
            print("当前没有可监控的商品，请在 config.py 中配置 PRODUCT_URLS。")
            return

        for product_id, item_url in self.watch_list:
            price = self._fetch_price(product_id)
            if price is None:
                print(f"商品 {product_id} 价格获取失败，跳过。")
                continue

            product_name = self._fetch_product_name(product_id, item_url)
            record = {
                "id": product_id,
                "url": item_url,
                "name": product_name,
                "price": price,
                "time": now,
            }

            history = self.price_history.setdefault(product_id, [])
            if history:
                old_price = float(history[-1]["price"])
                if old_price != price:
                    print(f"{product_name} 价格变化：¥{old_price:.2f} -> ¥{price:.2f}")
                    self._send_feishu_notification(
                        product_id=product_id,
                        item_url=item_url,
                        product_name=product_name,
                        old_price=old_price,
                        new_price=price,
                    )
                else:
                    print(f"{product_name} 价格未变化：¥{price:.2f}")
            else:
                print(f"{product_name} 首次记录价格：¥{price:.2f}")

            history.append(record)
            if len(history) > 200:
                self.price_history[product_id] = history[-200:]

        self._save_history()
        print("本轮价格检查完成。")

    def run(self) -> None:
        print("=" * 60)
        print("京东价格监控工具已启动")
        print(f"监控商品数：{len(self.watch_list)}")
        print(f"检查间隔：每 {CHECK_INTERVAL_HOURS} 小时")
        print("=" * 60)

        # 启动后先执行一次，避免等待下个周期
        self.check_price()

        scheduler = BlockingScheduler()
        scheduler.add_job(
            self.check_price,
            trigger="interval",
            hours=CHECK_INTERVAL_HOURS,
            id="jd_price_check",
            replace_existing=True,
        )

        try:
            scheduler.start()
        except KeyboardInterrupt:
            print("\n监控已停止。")


if __name__ == "__main__":
    monitor = JDPriceMonitor()
    monitor.run()
