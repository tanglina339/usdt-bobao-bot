import asyncio
import logging
from datetime import datetime
import requests
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode

# ==================== 配置区 ====================
TELEGRAM_TOKEN = '8584230421:AAGVbdgQRcKeGkZElt7oexApqzpe4sNf_Oc'
CHAT_ID = '-1002859295590'
PLATFORM_ADDRESS = 'TYCBsKvJSrLoj6pudJCLFNFYdBcntNP1gU'
USDT_CONTRACT = 'TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t'
MIN_AMOUNT = 100.0

# 按钮配置
BUTTON1_TEXT = "🚀开始跑U"
BUTTON1_URL = "https://t.me/Despositusdt01_bot"      # ← 已修改为你的跑U机器人

BUTTON2_TEXT = "📣进入频道"
BUTTON2_URL = "https://t.me/UUU88321"
# ===============================================

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def send_test_message(bot):
    try:
        keyboard = [
            [InlineKeyboardButton(BUTTON1_TEXT, url=BUTTON1_URL)],
            [InlineKeyboardButton(BUTTON2_TEXT, url=BUTTON2_URL)]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await bot.send_message(
            chat_id=CHAT_ID, 
            text="✅ 机器人已成功启动！\n已切换为按钮样式",
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup
        )
        logging.info("✅ 测试消息已发送（带按钮）")
    except Exception as e:
        logging.error(f"❌ 测试消息发送失败: {e}")

def get_trc20_transfers(address, limit=15):
    url = f"https://apilist.tronscanapi.com/api/token_trc20/transfers?limit={limit}&start=0&sort=-timestamp&relatedAddress={address}"
    try:
        resp = requests.get(url, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            transfers = data.get('token_transfers', [])
            return transfers
        return []
    except Exception as e:
        logging.error(f"API 请求异常: {e}")
        return []

def get_usdt_balance(address):
    try:
        url = f"https://apilist.tronscan.org/api/account?address={address}"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            for token in data.get('trc20token_balances', []):
                if token.get('tokenId') == USDT_CONTRACT.lower() or token.get('tokenAbbr') == 'USDT':
                    balance = int(token.get('balance', 0)) / 1_000_000
                    return f"{balance:,.2f}"
        return "查询失败"
    except Exception:
        return "N/A"

def format_notification(tx):
    if not tx or tx.get('from_address', '').upper() != PLATFORM_ADDRESS.upper():
        return None
    
    to_addr = tx.get('to_address', '未知')
    amount_raw = float(tx.get('quant', 0)) / 1_000_000
    if amount_raw < MIN_AMOUNT:
        logging.info(f"过滤小额交易: {amount_raw:.2f} USDT")
        return None
    
    amount = -amount_raw
    tx_hash = tx.get('transaction_id', 'N/A')
    timestamp = int(tx.get('block_ts', 0)) / 1000
    time_str = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
    
    balance = get_usdt_balance(PLATFORM_ADDRESS)
    
    msg = f"""灰U下发通知
平台地址：{PLATFORM_ADDRESS}
用户地址：{to_addr}
金额：{amount:.2f} USDT
余额：{balance} USDT
时间：{time_str}
哈希：{tx_hash}"""
    return msg

async def monitor(bot):
    seen = set()
    logging.info(f"开始监控循环... (≥ {MIN_AMOUNT} USDT)")
    while True:
        try:
            transfers = get_trc20_transfers(PLATFORM_ADDRESS, 20)
            new_count = 0
            for tx in transfers:
                tx_hash = tx.get('transaction_id')
                if tx_hash and tx_hash not in seen:
                    text = format_notification(tx)
                    if text:
                        keyboard = [
                            [InlineKeyboardButton(BUTTON1_TEXT, url=BUTTON1_URL)],
                            [InlineKeyboardButton(BUTTON2_TEXT, url=BUTTON2_URL)]
                        ]
                        reply_markup = InlineKeyboardMarkup(keyboard)
                        
                        await bot.send_message(
                            chat_id=CHAT_ID,
                            text=text,
                            parse_mode=ParseMode.HTML,
                            reply_markup=reply_markup,
                            disable_web_page_preview=True
                        )
                        seen.add(tx_hash)
                        logging.info(f"✅ 已播报: {tx_hash[:12]}...")
                        new_count += 1
            if new_count == 0:
                logging.info("本次检查无符合条件的新交易")
            await asyncio.sleep(12)
        except Exception as e:
            logging.error(f"监控循环异常: {e}")
            await asyncio.sleep(20)

async def main():
    bot = Bot(token=TELEGRAM_TOKEN)
    logging.info("🚀 机器人启动成功")
    await send_test_message(bot)
    await monitor(bot)

if __name__ == "__main__":
    asyncio.run(main())