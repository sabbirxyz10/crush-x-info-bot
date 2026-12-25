# ════════════════════════════════════════════════════════════
#  『 𝙏9𝙓 𝙏𝘼𝘽𝘼𝙎𝙎𝙐𝙈 』 — FREE FIRE INFO BOT
#  FINAL PREMIUM EDITION v17.0 (Render Ready + Bilingual)
# ════════════════════════════════════════════════════════════
import asyncio, os, sys, json, time, sqlite3, html, logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

import aiohttp
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramRetryAfter, TelegramBadRequest
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, BufferedInputFile,
    LinkPreviewOptions,
)

# ────────────────────────────────────────────────────────────
#  ⚙️ CONFIG — HARDCODED (No Env Vars Needed)
# ────────────────────────────────────────────────────────────
BOT_TOKEN    = "9106736941:AAHokcobWIv1ldQWDpzyncmT4jlWeLQ6Iws"
ADMIN_ID     = 8752830051
ADMIN_ID_2   = 5788253438

PORT         = int(os.environ.get("PORT", 8080))

BOT_NAME     = "『 𝙏9𝙓 𝙏𝘼𝘽𝘼𝙎𝙎𝙐𝙈 』"
OWNER_NAME   = "TABASSUM"
OWNER_USER   = "mehrima_akter_tabassum"
OWNER_URL    = f"https://t.me/{OWNER_USER}"
ADMIN_URL    = "https://t.me/SABBIR_XYZ10"
DEVELOPER    = "@mehrima_akter_tabassum"
# ────────────────────────────────────────────────────────────

BOT_USERNAME: str | None = None  # filled at startup via bot.get_me()

DEFAULT_APIS = {
    "info":     "https://info-api.raadvai.workers.dev/info",
    "guild":    "https://s9x-ff-guild-info-api.vercel.app/guild",
    "bancheck": "https://s9x-ff-ban-chack-api.vercel.app/api/bancheck",
    "banner":   "https://banner-api.raadvai.workers.dev/banner",
    "outfit":   "https://info-api.raadvai.workers.dev/outfit",
}

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
              "AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/131.0 Safari/537.36")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("tabassum")

BASE_DIR   = Path(__file__).parent.absolute()
DB_PATH    = BASE_DIR / "tabassum.db"
BACKUP_DIR = BASE_DIR / "backups"
BACKUP_DIR.mkdir(exist_ok=True)
BOT_START  = time.time()

bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher(storage=MemoryStorage())
NO_PREVIEW = LinkPreviewOptions(is_disabled=True)

# ════════════════════════════════════════════════════════════
#  🌐 HEALTH CHECK SERVER (For Render)
# ════════════════════════════════════════════════════════════
_web_runner: web.AppRunner | None = None

async def health_handler(request: web.Request) -> web.Response:
    uptime = int(time.time() - BOT_START)
    return web.json_response({
        "status": "ok",
        "bot": BOT_NAME,
        "uptime_sec": uptime,
    })

async def start_web():
    global _web_runner
    app = web.Application()
    app.router.add_get("/", health_handler)
    app.router.add_get("/health", health_handler)
    _web_runner = web.AppRunner(app)
    await _web_runner.setup()
    site = web.TCPSite(_web_runner, "0.0.0.0", PORT)
    await site.start()
    log.info(f"🌐 Health server listening on 0.0.0.0:{PORT}")

# ════════════════════════════════════════════════════════════
#  ⚡ SAFE EDIT (FloodWait & NotModified safe)
# ════════════════════════════════════════════════════════════
async def safe_edit_text(msg: Message, text: str, reply_markup=None, max_retries=3) -> bool:
    if reply_markup is not None and not isinstance(reply_markup, InlineKeyboardMarkup):
        reply_markup = None
    for attempt in range(max_retries):
        try:
            await msg.edit_text(text, reply_markup=reply_markup,
                                link_preview_options=NO_PREVIEW)
            return True
        except TelegramRetryAfter as e:
            wait = getattr(e, "retry_after", 3) + 1
            log.warning(f"FloodWait edit, sleeping {wait}s")
            await asyncio.sleep(wait)
        except TelegramBadRequest as e:
            s = str(e).lower()
            if "message is not modified" in s: return True
            if "message to edit not found" in s: return False
            if "message can't be edited" in s: return False
            log.warning(f"BadRequest edit: {e}")
            return False
        except Exception as e:
            log.warning(f"Edit error: {e}")
            return False
    return False

# ════════════════════════════════════════════════════════════
#  ⚡ PREMIUM LOADER — Spinner style (Bilingual)
# ════════════════════════════════════════════════════════════
LOADER_FRAMES_EN = [
    "⚡ <b>𝗣𝗥𝗢𝗖𝗘𝗦𝗦𝗜𝗡𝗚</b> ⚡\n\n◐ <i>Connecting to server...</i>",
    "⚡ <b>𝗣𝗥𝗢𝗖𝗘𝗦𝗦𝗜𝗡𝗚</b> ⚡\n\n◓ <i>Fetching data...</i>",
    "⚡ <b>𝗣𝗥𝗢𝗖𝗘𝗦𝗦𝗜𝗡𝗚</b> ⚡\n\n◑ <i>Processing info...</i>",
    "⚡ <b>𝗣𝗥𝗢𝗖𝗘𝗦𝗦𝗜𝗡𝗚</b> ⚡\n\n◒ <i>Almost done...</i>",
]
LOADER_FRAMES_BN = [
    "⚡ <b>𝗣𝗥𝗢𝗖𝗘𝗦𝗦𝗜𝗡𝗚</b> ⚡\n\n◐ <i>সার্ভারে সংযোগ হচ্ছে...</i>",
    "⚡ <b>𝗣𝗥𝗢𝗖𝗘𝗦𝗦𝗜𝗡𝗚</b> ⚡\n\n◓ <i>ডাটা আনা হচ্ছে...</i>",
    "⚡ <b>𝗣𝗥𝗢𝗖𝗘𝗦𝗦𝗜𝗡𝗚</b> ⚡\n\n◑ <i>ইনফো প্রসেস হচ্ছে...</i>",
    "⚡ <b>𝗣𝗥𝗢𝗖𝗘𝗦𝗦𝗜𝗡𝗚</b> ⚡\n\n◒ <i>প্রায় শেষ...</i>",
]

def loader_frames(lang: str):
    return LOADER_FRAMES_BN if lang == "bn" else LOADER_FRAMES_EN

async def _loader_task(msg: Message, title: str, lang: str):
    frames = loader_frames(lang)
    idx = 0
    try:
        while True:
            await asyncio.sleep(0.8)
            idx = (idx + 1) % len(frames)
            await safe_edit_text(msg, f"{title}\n\n{frames[idx]}")
    except asyncio.CancelledError:
        raise
    except Exception as e:
        log.warning(f"loader err: {e}")

async def start_loader(m: Message, title: str):
    lang = get_user_lang(m.from_user.id)
    frames = loader_frames(lang)
    msg = await m.answer(f"{title}\n\n{frames[0]}", link_preview_options=NO_PREVIEW)
    task = asyncio.create_task(_loader_task(msg, title, lang))
    return msg, task

async def stop_loader(task: asyncio.Task):
    task.cancel()
    try: await task
    except asyncio.CancelledError: pass
    except Exception: pass

# ════════════════════════════════════════════════════════════
#  HTTP (retry + fast timeout)
# ════════════════════════════════════════════════════════════
_session: aiohttp.ClientSession | None = None

async def _sess() -> aiohttp.ClientSession:
    global _session
    if _session is None or _session.closed:
        _session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=15, connect=5),
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "en-US,en;q=0.9",
                "Cache-Control": "no-cache",
            }
        )
    return _session

async def http_get_json(url: str, timeout: int = 12, retries: int = 2):
    s = await _sess()
    last_err = None
    for attempt in range(retries):
        try:
            async with s.get(url, timeout=aiohttp.ClientTimeout(total=timeout, connect=5)) as r:
                if r.status == 200:
                    try:
                        return await r.json(content_type=None)
                    except Exception:
                        txt = await r.text()
                        log.warning(f"Non-JSON on {url}: {txt[:150]}")
                        return None
                log.warning(f"HTTP {r.status} on {url}")
                last_err = f"HTTP {r.status}"
        except asyncio.TimeoutError:
            last_err = "timeout"
            log.warning(f"Timeout GET {url} (attempt {attempt+1}/{retries})")
        except Exception as e:
            last_err = str(e)
            log.warning(f"GET error {url}: {e}")
        if attempt < retries - 1:
            await asyncio.sleep(0.7)
    log.warning(f"GET failed permanently {url} -> {last_err}")
    return None

async def http_get_bytes(url: str, timeout: int = 20, retries: int = 2):
    s = await _sess()
    for attempt in range(retries):
        try:
            async with s.get(url, timeout=aiohttp.ClientTimeout(total=timeout, connect=5)) as r:
                if r.status == 200:
                    return await r.read()
                log.warning(f"HTTP {r.status} on {url}")
        except Exception as e:
            log.warning(f"GET bytes error {url}: {e}")
        if attempt < retries - 1:
            await asyncio.sleep(0.5)
    return None

# ════════════════════════════════════════════════════════════
#  DB
# ════════════════════════════════════════════════════════════
def db():
    c = sqlite3.connect(DB_PATH, timeout=30.0)
    c.row_factory = sqlite3.Row
    try:
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA busy_timeout=10000")
    except: pass
    return c

def init_db():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        uid INTEGER PRIMARY KEY,
        username TEXT DEFAULT '',
        first_name TEXT DEFAULT '',
        banned INTEGER DEFAULT 0,
        ban_reason TEXT DEFAULT '',
        joined_at TEXT,
        total_likes INTEGER DEFAULT 0,
        lang TEXT DEFAULT 'en'
    );
    CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT DEFAULT '');
    """)
    # Migration for existing DBs
    try:
        c.execute("ALTER TABLE users ADD COLUMN lang TEXT DEFAULT 'en'")
    except Exception:
        pass
    c.commit(); c.close()

def get_user(uid: int):
    c = db(); r = c.execute("SELECT * FROM users WHERE uid=?", (uid,)).fetchone(); c.close()
    return dict(r) if r else None

def create_user(uid: int, username: str, first_name: str):
    c = db()
    c.execute("INSERT OR IGNORE INTO users (uid, username, first_name, joined_at, lang) VALUES (?,?,?,?,?)",
              (uid, username or "", first_name or "",
               datetime.now(timezone.utc).isoformat(), "en"))
    c.commit(); c.close()

def get_user_lang(uid: int) -> str:
    c = db()
    r = c.execute("SELECT lang FROM users WHERE uid=?", (uid,)).fetchone()
    c.close()
    if r and r["lang"] in ("en", "bn"):
        return r["lang"]
    return "en"

def set_user_lang(uid: int, lang: str):
    c = db()
    c.execute("UPDATE users SET lang=? WHERE uid=?", (lang, uid))
    c.commit(); c.close()

def get_setting(k, d=""):
    c = db(); r = c.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone(); c.close()
    return r["value"] if r else d

def save_setting(k, v):
    c = db(); c.execute("INSERT OR REPLACE INTO settings (key,value) VALUES (?,?)", (k, v)); c.commit(); c.close()

def get_api(name: str) -> str:
    return get_setting(f"api_{name}", DEFAULT_APIS.get(name, ""))

def all_users():
    c = db(); rows = c.execute("SELECT * FROM users ORDER BY joined_at DESC").fetchall(); c.close()
    return [dict(r) for r in rows]

# ════════════════════════════════════════════════════════════
#  HELPERS
# ════════════════════════════════════════════════════════════
def esc(v): return html.escape(str(v), quote=False)

def fmt_num(n):
    try:
        if isinstance(n, float) and not n.is_integer(): return f"{n:,}"
        return f"{int(n):,}"
    except: return str(n)

def now_ist(): return datetime.now(timezone.utc) + timedelta(hours=6)

def fmt_date(iso: str):
    try:
        dt = datetime.fromisoformat(iso)
        if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
        dt = dt + timedelta(hours=6)
        return dt.strftime("%d %b %Y, %I:%M %p")
    except: return iso or "N/A"

def is_admin(uid: int) -> bool:
    return uid == ADMIN_ID or (ADMIN_ID_2 and uid == ADMIN_ID_2)

def is_maintenance() -> bool:
    return get_setting("maintenance", "0") == "1"

def is_private(m: Message) -> bool:
    return m.chat.type == "private"

def to_premium(s: str) -> str:
    out = []
    for ch in str(s):
        o = ord(ch)
        if 65 <= o <= 90:      out.append(chr(0x1D63C + (o - 65)))
        elif 97 <= o <= 122:   out.append(chr(0x1D656 + (o - 97)))
        elif 48 <= o <= 57:    out.append(chr(0x1D7EC + (o - 48)))
        else: out.append(ch)
    return "".join(out)

def extract_api_message(d) -> str:
    if not isinstance(d, dict): return ""
    for k in ("message", "msg", "error", "reason", "detail", "description"):
        v = d.get(k)
        if v: return str(v)
    inner = d.get("data")
    if isinstance(inner, dict):
        for k in ("message", "msg", "error", "reason", "detail", "description"):
            v = inner.get(k)
            if v: return str(v)
    return ""

def info_not_found_text(uid_str: str, message: str, lang: str) -> str:
    if lang == "bn":
        return (
            "❌ <b>𝗜𝗡𝗙𝗢 𝗡𝗢𝗧 𝗙𝗢𝗨𝗡𝗗</b> ❌\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            f"🆔 <b>ইউআইডি:</b> <code>{esc(uid_str)}</code>\n\n"
            "📄 <b>মেসেজ:</b>\n"
            f"<i>{esc(message)}</i>\n\n"
            "💡 <b>টিপস:</b>\n"
            "▫️ UID সঠিক আছে কিনা চেক করুন\n"
            "▫️ Region সঠিক আছে কিনা দেখুন\n"
            "▫️ আবার চেষ্টা করুন\n\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"✨ <b>ডেভেলপার:</b> {DEVELOPER}"
        )
    return (
        "❌ <b>𝗜𝗡𝗙𝗢 𝗡𝗢𝗧 𝗙𝗢𝗨𝗡𝗗</b> ❌\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        f"🆔 <b>𝗨𝗜𝗗:</b> <code>{esc(uid_str)}</code>\n\n"
        "📄 <b>𝗠𝗲𝘀𝘀𝗮𝗴𝗲:</b>\n"
        f"<i>{esc(message)}</i>\n\n"
        "💡 <b>𝗧𝗶𝗽𝘀:</b>\n"
        "▫️ Check if UID is correct\n"
        "▫️ Check if Region is correct\n"
        "▫️ Try again later\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"✨ <b>𝗗𝗲𝘃𝗲𝗹𝗼𝗽𝗲𝗿:</b> {DEVELOPER}"
    )

def api_timeout_text(uid_str: str, lang: str) -> str:
    if lang == "bn":
        return (
            "❌ <b>𝗔𝗣𝗜 𝗧𝗜𝗠𝗘𝗢𝗨𝗧</b> ❌\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            f"🆔 <b>ইউআইডি:</b> <code>{esc(uid_str)}</code>\n\n"
            "📄 <b>মেসেজ:</b>\n"
            "<i>API সার্ভার সময়মতো সাড়া দেয়নি।</i>\n\n"
            "💡 <b>টিপস:</b>\n"
            "▫️ একটু পরে আবার চেষ্টা করুন\n"
            "▫️ সার্ভার ব্যস্ত থাকতে পারে\n\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"✨ <b>ডেভেলপার:</b> {DEVELOPER}"
        )
    return (
        "❌ <b>𝗔𝗣𝗜 𝗧𝗜𝗠𝗘𝗢𝗨𝗧</b> ❌\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        f"🆔 <b>𝗨𝗜𝗗:</b> <code>{esc(uid_str)}</code>\n\n"
        "📄 <b>𝗠𝗲𝘀𝘀𝗮𝗴𝗲:</b>\n"
        "<i>API server did not respond in time.</i>\n\n"
        "💡 <b>𝗧𝗶𝗽𝘀:</b>\n"
        "▫️ Try again in a few seconds\n"
        "▫️ Server may be busy\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"✨ <b>𝗗𝗲𝘃𝗲𝗹𝗼𝗽𝗲𝗿:</b> {DEVELOPER}"
    )

def uid_prompt_text(title_emoji: str, title: str, is_guild: bool, lang: str) -> str:
    if lang == "bn":
        if is_guild:
            return (
                f"{title_emoji} <b>{title}</b> ✨\n\n"
                "📩 <b>আপনার গিল্ড আইডি পাঠান</b>\n\n"
                "┣ 🆔 গিল্ড আইডি: আপনার গিল্ড আইডি দিন\n"
                "┗ 💡 উদাহরণ: 1234567890\n\n"
                "⚡ চালিয়ে যেতে আপনার গিল্ড আইডি পাঠান!"
            )
        return (
            f"{title_emoji} <b>{title}</b> ✨\n\n"
            "📩 <b>আপনার ফ্রি ফায়ার ইউআইডি পাঠান</b>\n\n"
            "┣ 🆔 ইউআইডি: আপনার ফ্রি ফায়ার ইউআইডি দিন\n"
            "┗ 💡 উদাহরণ: 2215616505\n\n"
            "⚡ চালিয়ে যেতে আপনার ইউআইডি পাঠান!"
        )
    if is_guild:
        return (
            f"{title_emoji} <b>{to_premium(title)}</b> ✨\n\n"
            f"📩 <b>{to_premium('Send Your Guild ID')}</b>\n\n"
            f"┣ 🆔 {to_premium('Guild ID: Enter Your Guild ID')}\n"
            f"┗ 💡 {to_premium('Example: 1234567890')}\n\n"
            f"⚡ {to_premium('Send Your Guild ID To Continue!')}"
        )
    return (
        f"{title_emoji} <b>{to_premium(title)}</b> ✨\n\n"
        f"📩 <b>{to_premium('Send Your FF UID')}</b>\n\n"
        f"┣ 🆔 {to_premium('UID: Enter Your Free Fire UID')}\n"
        f"┗ 💡 {to_premium('Example: 2215616505')}\n\n"
        f"⚡ {to_premium('Send Your UID To Continue!')}"
    )

def url_with(base: str, key: str, val: str) -> str:
    sep = "&" if "?" in base else "?"
    return f"{base}{sep}{key}={val}"

# ════════════════════════════════════════════════════════════
#  BUTTONS
# ════════════════════════════════════════════════════════════
def _make_inline_btn(text, callback_data=None, url=None, style="primary"):
    kw = {"text": text}
    if callback_data: kw["callback_data"] = callback_data
    if url: kw["url"] = url
    try: return InlineKeyboardButton(**kw, style=style)
    except Exception: return InlineKeyboardButton(**kw)

def _make_reply_btn(text, style="primary"):
    try: return KeyboardButton(text=str(text), style=style)
    except Exception: return KeyboardButton(text=str(text))

def ibtn(text, callback_data=None, url=None, style="primary"):
    return {"text": text, "callback_data": callback_data, "url": url, "style": style}

def ikb(rows):
    kb_rows = []
    for row in rows:
        kb_row = []
        for b in row:
            kb_row.append(_make_inline_btn(
                b["text"], b.get("callback_data"), b.get("url"), b.get("style", "primary")
            ))
        kb_rows.append(kb_row)
    return InlineKeyboardMarkup(inline_keyboard=kb_rows)

def rkb(rows, persistent=True):
    kb_rows = []
    for row in rows:
        kb_row = []
        for b in row:
            if isinstance(b, tuple): kb_row.append(_make_reply_btn(b[0], b[1]))
            else: kb_row.append(_make_reply_btn(b, "primary"))
        kb_rows.append(kb_row)
    return ReplyKeyboardMarkup(keyboard=kb_rows, resize_keyboard=True, is_persistent=persistent)

def kb_main():
    rows = [
        [("🔎 UID TO INFO", "primary")],
        [("👕 OUTFITS", "success"), ("🎨 BANNERS", "success")],
        [("🛡️ GUILD INFO", "primary")],
        [("🚫 CHECK BAN", "danger"), ("🌐 LANGUAGE", "primary")],
        [("👑 OWNER", "success")],
    ]
    return rkb(rows)

def kb_language():
    return rkb([
        [("🇧🇩 বাংলা", "primary"), ("🇬🇧 English", "success")],
        [("🔙 Back", "danger")],
    ])

def kb_cancel(): return rkb([[("🔙 BACK", "primary")]])

def owner_inline():
    return ikb([[
        ibtn("👑 OWNERS", url=OWNER_URL, style="success"),
        ibtn("🛡️ ADMIN", url=ADMIN_URL, style="danger"),
    ]])

def add_group_inline():
    uname = BOT_USERNAME or "your_bot"
    url = f"https://t.me/{uname}?startgroup=true"
    return ikb([[ibtn("➕ ADD ME TO YOUR GROUP", url=url, style="success")]])

def owner_footer(lang: str = "en"):
    if lang == "bn":
        return f"\n\n👑 <b>ওনার</b> ➠ <a href=\"{OWNER_URL}\">{OWNER_NAME}</a>\n✨ <b>ধন্যবাদ</b> 💖"
    return f"\n\n👑 <b>𝗢𝗪𝗡𝗘𝗥</b> ➠ <a href=\"{OWNER_URL}\">{OWNER_NAME}</a>\n✨ <b>Thank You</b> 💖"

# ════════════════════════════════════════════════════════════
#  SEND MAIN MESSAGE WITH BOTH KEYBOARDS
#  (ReplyKeyboard bottom + Inline ADD GROUP attached to message)
# ════════════════════════════════════════════════════════════
async def send_with_main_kb(chat_id: int, text: str):
    sent = await bot.send_message(
        chat_id, text,
        reply_markup=kb_main(),
        link_preview_options=NO_PREVIEW
    )
    try:
        await bot.edit_message_reply_markup(
            chat_id=chat_id,
            message_id=sent.message_id,
            reply_markup=add_group_inline()
        )
    except Exception as e:
        log.warning(f"edit_message_reply_markup err: {e}")
    return sent

# ════════════════════════════════════════════════════════════
#  WELCOME
# ════════════════════════════════════════════════════════════
async def send_welcome(chat_id: int, user, is_priv: bool):
    if not get_user(user.id):
        create_user(user.id, user.username, user.first_name)

    lang = get_user_lang(user.id)
    name = user.first_name or "User"
    pname = to_premium(name.upper())

    if lang == "bn":
        text = (
            "✨ <b>ফ্রি ফায়ার ইনফো বটে স্বাগতম</b> ✨\n\n"
            f"👋 হ্যালো, <b>{pname}</b>! 💫\n"
            "আমাদের বটে স্বাগতম!\n\n"
            "🤖 <b>ফ্রি ফায়ার ইনফো বট</b>\n\n"
            "📌 <b>বটের ফিচারসমূহ</b>\n"
            "┣ 🔍 UID ➜ অ্যাকাউন্ট ইনফো\n"
            "┣ 🎨 UID ➜ আউটফিট ডিটেইলস\n"
            "┣ 🛡️ Guild ➜ গিল্ড ইনফরমেশন\n"
            "┣ 🚫 UID ➜ ব্যান চেক\n"
            "┣ 🖼️ UID ➜ প্রোফাইল ব্যানার\n"
            "┗ ⚡ আরও ফিচার শীঘ্রই আসছে...\n\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            f"👑 <b>বট ওনার ➥</b> "
            f"<a href=\"{OWNER_URL}\">𝙏𝘼𝘽𝘼𝙎𝙎𝙐𝙈</a>\n\n"
            "💖 <b>আমাদের সাথে যোগ দেওয়ার জন্য ধন্যবাদ!</b>\n\n"
            "🚀 <i>আপনার অভিজ্ঞতা উপভোগ করুন! ✨</i>"
        )
    else:
        text = (
            "✨ <b>𝗪𝗘𝗟𝗖𝗢𝗠𝗘 𝗧𝗢 𝗙𝗥𝗘𝗘 𝗙𝗜𝗥𝗘 𝗜𝗡𝗙𝗢 𝗕𝗢𝗧</b> ✨\n\n"
            f"👋 Hello, <b>{pname}</b>! 💫\n"
            "Welcome To Our Bot!\n\n"
            "🤖 <b>𝗙𝗥𝗘𝗘 𝗙𝗜𝗥𝗘 𝗜𝗡𝗙𝗢 𝗕𝗢𝗧</b>\n\n"
            "📌 <b>𝗕𝗢𝗧 𝗙𝗘𝗔𝗧𝗨𝗥𝗘𝗦</b>\n"
            "┣ 🔍 UID ➜ Account Info\n"
            "┣ 🎨 UID ➜ Outfit Details\n"
            "┣ 🛡️ Guild ➜ Guild Information\n"
            "┣ 🚫 UID ➜ Ban Check\n"
            "┣ 🖼️ UID ➜ Profile Banner\n"
            "┗ ⚡ More Features Coming Soon...\n\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            f"👑 <b>𝗕𝗢𝗧 𝗢𝗪𝗡𝗘𝗥 ➥</b> "
            f"<a href=\"{OWNER_URL}\">𝙏𝘼𝘽𝘼𝙎𝙎𝙐𝙈</a>\n\n"
            "💖 <b>𝗧𝗛𝗔𝗡𝗞𝗦 𝗙𝗢𝗥 𝗝𝗢𝗜𝗡𝗜𝗡𝗚 𝗨𝗦!</b>\n\n"
            "🚀 <i>Enjoy Your Experience! ✨</i>"
        )

    if is_priv:
        await send_with_main_kb(chat_id, text)
    else:
        await bot.send_message(chat_id, text,
                               reply_markup=add_group_inline(),
                               link_preview_options=NO_PREVIEW)

async def show_welcome(message: Message):
    await send_welcome(message.chat.id, message.from_user, is_private(message))

# ════════════════════════════════════════════════════════════
#  /start
# ════════════════════════════════════════════════════════════
@dp.message(Command("start"))
async def on_start(m: Message):
    if not get_user(m.from_user.id):
        create_user(m.from_user.id, m.from_user.username, m.from_user.first_name)
    user = get_user(m.from_user.id)
    lang = get_user_lang(m.from_user.id)
    if user and user["banned"]:
        if lang == "bn":
            await m.answer(f"🚫 <b>আপনি ব্যান করা হয়েছে</b>\n\n<b>কারণ:</b> {esc(user['ban_reason'])}",
                           link_preview_options=NO_PREVIEW)
        else:
            await m.answer(f"🚫 <b>You are banned</b>\n\n<b>Reason:</b> {esc(user['ban_reason'])}",
                           link_preview_options=NO_PREVIEW)
        return
    if is_maintenance() and not is_admin(m.from_user.id):
        if lang == "bn":
            await m.answer("🔧 <b>বট মেইনটেনেন্সে আছে</b>\n\nপরে আবার চেষ্টা করুন।",
                           link_preview_options=NO_PREVIEW)
        else:
            await m.answer("🔧 <b>Bot is under maintenance</b>\n\nPlease try again later.",
                           link_preview_options=NO_PREVIEW)
        return
    await show_welcome(m)

# ════════════════════════════════════════════════════════════
#  /info
# ════════════════════════════════════════════════════════════
async def do_info(m: Message, args: list):
    lang = get_user_lang(m.from_user.id)
    if not args:
        usage = "📖 <b>ব্যবহার:</b>\n<code>/info UID</code>" if lang == "bn" else "📖 <b>Usage:</b>\n<code>/info UID</code>"
        await m.answer(usage, link_preview_options=NO_PREVIEW); return
    uid_str = str(args[0]).strip()
    if not uid_str.isdigit():
        err = "❌ <b>সঠিক UID দিন</b>" if lang == "bn" else "❌ <b>Enter a valid UID</b>"
        await m.answer(err, link_preview_options=NO_PREVIEW); return

    title = "🔎 <b>ইনফো আনা হচ্ছে</b>" if lang == "bn" else "🔎 <b>𝗙𝗘𝗧𝗖𝗛𝗜𝗡𝗚 𝗜𝗡𝗙𝗢</b>"
    anim, task = await start_loader(m, title)
    try:
        url = url_with(get_api("info"), "uid", uid_str)
        raw = await http_get_json(url, timeout=15, retries=2)
        await stop_loader(task)

        if raw is None or not isinstance(raw, dict):
            await safe_edit_text(anim, api_timeout_text(uid_str, lang), reply_markup=add_group_inline())
            return

        api_msg = extract_api_message(raw)
        data = raw
        status_ok = False
        st = str(raw.get("status", "")).lower()
        if st in ("success", "ok", "true", "1") or raw.get("success") is True:
            status_ok = True
        if isinstance(raw.get("data"), dict):
            inner = raw["data"]
            ist = str(inner.get("status", "")).lower()
            if ist in ("success", "ok", "true", "1") or inner.get("success") is True \
               or "identity" in inner or "profile" in inner:
                data = inner; status_ok = True
        if isinstance(raw.get("result"), dict) and ("identity" in raw["result"] or "profile" in raw["result"]):
            data = raw["result"]; status_ok = True
        if isinstance(data, dict) and ("identity" in data or "profile" in data):
            status_ok = True

        if (not status_ok) or (not isinstance(data.get("identity"), dict)):
            msg_text = api_msg or "Player UID not found or invalid on Free Fire server."
            await safe_edit_text(anim, info_not_found_text(uid_str, msg_text, lang),
                                 reply_markup=add_group_inline())
            return

        identity = data.get("identity", {}) or {}
        profile  = data.get("profile", {}) or {}
        rank     = data.get("rank_info", {}) or {}
        account  = data.get("account", {}) or {}
        pet      = data.get("pet", {}) or {}
        guild    = data.get("guild", {}) or {}
        equip    = data.get("equipment", {}) or {}
        pbadges  = data.get("pass_and_badges", {}) or {}
        bstats   = data.get("battle_statistics", {}) or data.get("battle_stats", {}) or {}

        uid  = identity.get("uid") or uid_str
        name = identity.get("name") or "N/A"
        reg  = identity.get("region") or "N/A"

        level       = profile.get("level", 0)
        prime_lv    = profile.get("prime_level", 0)
        likes_fmt   = profile.get("likes_formatted") or fmt_num(profile.get("likes", 0))
        exp_fmt     = profile.get("exp_formatted") or fmt_num(profile.get("exp", 0))
        bio         = profile.get("bio") or "N/A"
        created_at  = profile.get("created_at") or "N/A"
        acc_age     = profile.get("account_age") or "N/A"
        last_login  = profile.get("last_login") or "N/A"
        last_update = profile.get("last_update") or "N/A"

        br_pts_fmt = rank.get("br_points_formatted") or fmt_num(rank.get("br_points", 0))
        br_max     = rank.get("br_max_rank", 0)
        cs_pts_fmt = rank.get("cs_points_formatted") or fmt_num(rank.get("cs_points", 0))
        cs_max     = rank.get("cs_max_rank", 0)

        title_id     = account.get("title_id", 0)
        release      = account.get("release") or "N/A"
        season       = account.get("season", 0)
        credit_score = account.get("credit_score", 0)
        credit_state = account.get("credit_state") or "N/A"
        language     = account.get("language") or "N/A"
        gender       = account.get("gender") or "N/A"

        pet_name  = pet.get("pet_name") or pet.get("name") or "None"
        pet_level = pet.get("pet_level") or pet.get("level", 0)
        pet_exp   = pet.get("pet_exp") or pet.get("exp", 0)
        pet_skin  = pet.get("pet_skin_id") or pet.get("skin_id", 0)

        g_id      = guild.get("guild_id") or "N/A"
        g_name    = guild.get("guild_name") or "N/A"
        g_level   = guild.get("guild_level", 0)
        g_members = guild.get("members_formatted") or f"{guild.get('member_count', 0)}/{guild.get('capacity', 0)}"
        g_leader  = guild.get("leader") or "N/A"
        g_lead_lv = guild.get("leader_level", 0)

        avatar_id  = equip.get("avatar_id", 0)
        banner_id  = equip.get("banner_id", 0)
        char_id    = equip.get("equipped_character_id", 0)
        outfit_id  = equip.get("equipped_outfit_id", 0)
        weapon_id  = equip.get("equipped_weapon_skin_id", 0)
        skills     = equip.get("skills") or equip.get("skill_ids") or []
        all_items  = equip.get("all_equipped_item_ids") or []

        booyah = pbadges.get("booyah_pass_badges") or data.get("booyah_pass_badges", 0)

        solo  = bstats.get("solo", {}) or {}
        duo   = bstats.get("duo", {}) or {}
        squad = bstats.get("squad", {}) or {}

        def stat_block(s):
            matches    = s.get("matches_played", s.get("matches", 0))
            wins       = s.get("wins", 0)
            kd         = s.get("kd_ratio", s.get("kd", 0))
            kills      = s.get("kills", 0)
            headshots  = s.get("headshots", 0)
            knockdowns = s.get("knockdowns", 0)
            damage     = s.get("damage_dealt", s.get("damage", 0))
            win_rate   = s.get("win_rate_percentage", s.get("win_rate", 0))
            survival   = s.get("survival_time_seconds", s.get("survival_time", 0))
            if lang == "bn":
                return (
                    f"▫️ ম্যাচ: {fmt_num(matches)} | উইন: {fmt_num(wins)} | কেডি: {kd}\n"
                    f"▫️ কিল: {fmt_num(kills)} | হেডশট: {fmt_num(headshots)} | নকডাউন: {fmt_num(knockdowns)}\n"
                    f"▫️ ড্যামেজ: {fmt_num(damage)} | উইন রেট: {win_rate}% | সারভাইভাল: {fmt_num(survival)}s"
                )
            return (
                f"▫️ 𝗠𝗮𝘁𝗰𝗵𝗲𝘀: {fmt_num(matches)} | 𝗪𝗶𝗻𝘀: {fmt_num(wins)} | 𝗞𝗗: {kd}\n"
                f"▫️ 𝗞𝗶𝗹𝗹𝘀: {fmt_num(kills)} | 𝗛𝗲𝗮𝗱𝘀𝗵𝗼𝘁𝘀: {fmt_num(headshots)} | 𝗞𝗻𝗼𝗰𝗸𝗱𝗼𝘄𝗻𝘀: {fmt_num(knockdowns)}\n"
                f"▫️ 𝗗𝗮𝗺𝗮𝗴𝗲: {fmt_num(damage)} | 𝗪𝗶𝗻 𝗥𝗮𝘁𝗲: {win_rate}% | 𝗦𝘂𝗿𝘃𝗶𝘃𝗮𝗹: {fmt_num(survival)}s"
            )

        if lang == "bn":
            body = (
                "📊 <b>প্রোফাইল</b>\n"
                f"▫️ লেভেল: {level}\n"
                f"▫️ প্রাইম লেভেল: {prime_lv}\n"
                f"▫️ লাইকস: {likes_fmt}\n"
                f"▫️ এক্সপি: {exp_fmt}\n"
                f"▫️ বায়ো: {esc(bio)}\n"
                f"▫️ তৈরি: {esc(created_at)}\n"
                f"▫️ অ্যাকাউন্ট বয়স: {esc(acc_age)}\n"
                f"▫️ শেষ লগইন: {esc(last_login)}\n"
                f"▫️ শেষ আপডেট: {esc(last_update)}\n\n"
                "🏆 <b>র‍্যাঙ্ক ইনফো</b>\n"
                f"▫️ বিআর পয়েন্ট: {br_pts_fmt}\n"
                f"▫️ বিআর ম্যাক্স র‍্যাঙ্ক: {br_max}\n"
                f"▫️ সিএস পয়েন্ট: {cs_pts_fmt}\n"
                f"▫️ সিএস ম্যাক্স র‍্যাঙ্ক: {cs_max}\n\n"
                "⚙️ <b>অ্যাকাউন্ট</b>\n"
                f"▫️ টাইটেল আইডি: {title_id}\n"
                f"▫️ রিলিজ: {esc(release)}\n"
                f"▫️ সিজন: {season}\n"
                f"▫️ ক্রেডিট স্কোর: {credit_score}\n"
                f"▫️ ক্রেডিট স্টেট: {esc(credit_state)}\n"
                f"▫️ ভাষা: {esc(language)}\n"
                f"▫️ জেন্ডার: {esc(gender)}\n\n"
                "🐾 <b>পেট</b>\n"
                f"▫️ পেট নাম: {esc(pet_name)}\n"
                f"▫️ পেট লেভেল: {pet_level}\n"
                f"▫️ পেট এক্সপি: {fmt_num(pet_exp)}\n"
                f"▫️ পেট স্কিন আইডি: {pet_skin}\n\n"
                "🛡️ <b>গিল্ড</b>\n"
                f"▫️ গিল্ড আইডি: {esc(str(g_id))}\n"
                f"▫️ গিল্ড নাম: {esc(str(g_name))}\n"
                f"▫️ গিল্ড লেভেল: {g_level}\n"
                f"▫️ মেম্বার: {esc(str(g_members))}\n"
                f"▫️ লিডার: {esc(str(g_leader))}\n"
                f"▫️ লিডার লেভেল: {g_lead_lv}\n\n"
                "⚔️ <b>ইকুইপমেন্ট</b>\n"
                f"▫️ অ্যাভাটার আইডি: {avatar_id}\n"
                f"▫️ ব্যানার আইডি: {banner_id}\n"
                f"▫️ ইকুইপড ক্যারেক্টার আইডি: {char_id}\n"
                f"▫️ ইকুইপড আউটফিট আইডি: {outfit_id}\n"
                f"▫️ ইকুইপড ওয়েপন স্কিন আইডি: {weapon_id}\n"
                f"▫️ স্কিল: {', '.join(map(str, skills)) or 'N/A'}\n"
                f"▫️ সব ইকুইপড আইটেম আইডি: {', '.join(map(str, all_items)) or 'N/A'}\n\n"
                "🎖️ <b>পাস ও ব্যাজ</b>\n"
                f"▫️ বুয়াহ পাস ব্যাজ: {booyah}\n\n"
                "⚔️ <b>ব্যাটল স্ট্যাটিস্টিকস</b>\n\n"
                "🎯 <b>সোলো</b>\n" + stat_block(solo) + "\n\n"
                "🎯 <b>ডুও</b>\n" + stat_block(duo) + "\n\n"
                "🎯 <b>স্কোয়াড</b>\n" + stat_block(squad)
            )
            text = (
                "🎮 <b>ফ্রি ফায়ার ইউআইডি ইনফো</b> 🎮\n"
                "━━━━━━━━━━━━━━━━━━\n"
                f"🆔 <b>ইউআইডি:</b> <code>{esc(str(uid))}</code>\n"
                f"👤 <b>নাম:</b> {esc(str(name))}\n"
                f"🌍 <b>রিজিয়ন:</b> {esc(str(reg))}\n\n"
                f"<blockquote expandable>{body}</blockquote>"
                + owner_footer("bn")
            )
        else:
            body = (
                "📊 <b>𝗣𝗥𝗢𝗙𝗜𝗟𝗘</b>\n"
                f"▫️ 𝗟𝗲𝘃𝗲𝗹: {level}\n"
                f"▫️ 𝗣𝗿𝗶𝗺𝗲 𝗟𝗲𝘃𝗲𝗹: {prime_lv}\n"
                f"▫️ 𝗟𝗶𝗸𝗲𝘀: {likes_fmt}\n"
                f"▫️ 𝗘𝗫𝗣: {exp_fmt}\n"
                f"▫️ 𝗕𝗶𝗼: {esc(bio)}\n"
                f"▫️ 𝗖𝗿𝗲𝗮𝘁𝗲𝗱 𝗔𝘁: {esc(created_at)}\n"
                f"▫️ 𝗔𝗰𝗰𝗼𝘂𝗻𝘁 𝗔𝗴𝗲: {esc(acc_age)}\n"
                f"▫️ 𝗟𝗮𝘀𝘁 𝗟𝗼𝗴𝗶𝗻: {esc(last_login)}\n"
                f"▫️ 𝗟𝗮𝘀𝘁 𝗨𝗽𝗱𝗮𝘁𝗲: {esc(last_update)}\n\n"
                "🏆 <b>𝗥𝗔𝗡𝗞 𝗜𝗡𝗙𝗢</b>\n"
                f"▫️ 𝗕𝗥 𝗣𝗼𝗶𝗻𝘁𝘀: {br_pts_fmt}\n"
                f"▫️ 𝗕𝗥 𝗠𝗔𝗫 𝗥𝗮𝗻𝗸: {br_max}\n"
                f"▫️ 𝗖𝗦 𝗣𝗼𝗶𝗻𝘁𝘀: {cs_pts_fmt}\n"
                f"▫️ 𝗖𝗦 𝗠𝗔𝗫 𝗥𝗮𝗻𝗸: {cs_max}\n\n"
                "⚙️ <b>𝗔𝗖𝗖𝗢𝗨𝗡𝗧</b>\n"
                f"▫️ 𝗧𝗶𝘁𝗹𝗲 𝗜𝗗: {title_id}\n"
                f"▫️ 𝗥𝗲𝗹𝗲𝗮𝘀𝗲: {esc(release)}\n"
                f"▫️ 𝗦𝗲𝗮𝘀𝗼𝗻: {season}\n"
                f"▫️ 𝗖𝗿𝗲𝗱𝗶𝘁 𝗦𝗰𝗼𝗿𝗲: {credit_score}\n"
                f"▫️ 𝗖𝗿𝗲𝗱𝗶𝘁 𝗦𝘁𝗮𝘁𝗲: {esc(credit_state)}\n"
                f"▫️ 𝗟𝗮𝗻𝗴𝘂𝗮𝗴𝗲: {esc(language)}\n"
                f"▫️ 𝗚𝗲𝗻𝗱𝗲𝗿: {esc(gender)}\n\n"
                "🐾 <b>𝗣𝗘𝗧</b>\n"
                f"▫️ 𝗣𝗲𝘁 𝗡𝗮𝗺𝗲: {esc(pet_name)}\n"
                f"▫️ 𝗣𝗲𝘁 𝗟𝗲𝘃𝗲𝗹: {pet_level}\n"
                f"▫️ 𝗣𝗲𝘁 𝗘𝗫𝗣: {fmt_num(pet_exp)}\n"
                f"▫️ 𝗣𝗲𝘁 𝗦𝗸𝗶𝗻 𝗜𝗗: {pet_skin}\n\n"
                "🛡️ <b>𝗚𝗨𝗜𝗟𝗗</b>\n"
                f"▫️ 𝗚𝘂𝗶𝗹𝗱 𝗜𝗗: {esc(str(g_id))}\n"
                f"▫️ 𝗚𝘂𝗶𝗹𝗱 𝗡𝗮𝗺𝗲: {esc(str(g_name))}\n"
                f"▫️ 𝗚𝘂𝗶𝗹𝗱 𝗟𝗲𝘃𝗲𝗹: {g_level}\n"
                f"▫️ 𝗠𝗲𝗺𝗯𝗲𝗿𝘀: {esc(str(g_members))}\n"
                f"▫️ 𝗟𝗲𝗮𝗱𝗲𝗿: {esc(str(g_leader))}\n"
                f"▫️ 𝗟𝗲𝗮𝗱𝗲𝗿 𝗟𝗲𝘃𝗲𝗹: {g_lead_lv}\n\n"
                "⚔️ <b>𝗘𝗤𝗨𝗜𝗣𝗠𝗘𝗡𝗧</b>\n"
                f"▫️ 𝗔𝘃𝗮𝘁𝗮𝗿 𝗜𝗗: {avatar_id}\n"
                f"▫️ 𝗕𝗮𝗻𝗻𝗲𝗿 𝗜𝗗: {banner_id}\n"
                f"▫️ 𝗘𝗾𝘂𝗶𝗽𝗽𝗲𝗱 𝗖𝗵𝗮𝗿𝗮𝗰𝘁𝗲𝗿 𝗜𝗗: {char_id}\n"
                f"▫️ 𝗘𝗾𝘂𝗶𝗽𝗽𝗲𝗱 𝗢𝘂𝘁𝗳𝗶𝘁 𝗜𝗗: {outfit_id}\n"
                f"▫️ 𝗘𝗾𝘂𝗶𝗽𝗽𝗲𝗱 𝗪𝗲𝗮𝗽𝗼𝗻 𝗦𝗸𝗶𝗻 𝗜𝗗: {weapon_id}\n"
                f"▫️ 𝗦𝗸𝗶𝗹𝗹𝘀: {', '.join(map(str, skills)) or 'N/A'}\n"
                f"▫️ 𝗔𝗹𝗹 𝗘𝗾𝘂𝗶𝗽𝗽𝗲𝗱 𝗜𝘁𝗲𝗺 𝗜𝗱𝘀: {', '.join(map(str, all_items)) or 'N/A'}\n\n"
                "🎖️ <b>𝗣𝗔𝗦𝗦 𝗔𝗡𝗗 𝗕𝗔𝗗𝗚𝗘𝗦</b>\n"
                f"▫️ 𝗕𝗼𝗼𝘆𝗮𝗵 𝗣𝗮𝘀𝘀 𝗕𝗮𝗱𝗴𝗲𝘀: {booyah}\n\n"
                "⚔️ <b>𝗕𝗔𝗧𝗧𝗟𝗘 𝗦𝗧𝗔𝗧𝗜𝗦𝗧𝗜𝗖𝗦</b>\n\n"
                "🎯 <b>𝗦𝗢𝗟𝗢</b>\n" + stat_block(solo) + "\n\n"
                "🎯 <b>𝗗𝗨𝗢</b>\n" + stat_block(duo) + "\n\n"
                "🎯 <b>𝗦𝗤𝗨𝗔𝗗</b>\n" + stat_block(squad)
            )
            text = (
                "🎮 <b>𝗙𝗥𝗘𝗘 𝗙𝗜𝗥𝗘 𝗨𝗜𝗗 𝗜𝗡𝗙𝗢</b> 🎮\n"
                "━━━━━━━━━━━━━━━━━━\n"
                f"🆔 <b>𝗨𝗜𝗗:</b> <code>{esc(str(uid))}</code>\n"
                f"👤 <b>𝗡𝗮𝗺𝗲:</b> {esc(str(name))}\n"
                f"🌍 <b>𝗥𝗲𝗴𝗶𝗼𝗻:</b> {esc(str(reg))}\n\n"
                f"<blockquote expandable>{body}</blockquote>"
                + owner_footer("en")
            )

        await safe_edit_text(anim, text, reply_markup=add_group_inline())
    except Exception as e:
        await stop_loader(task)
        log.error(f"info err: {e}")
        await safe_edit_text(anim, f"❌ <b>Error</b>\n\n<code>{esc(str(e))}</code>")

# ════════════════════════════════════════════════════════════
#  /guild
# ════════════════════════════════════════════════════════════
async def do_guild(m: Message, args: list):
    lang = get_user_lang(m.from_user.id)
    if not args:
        usage = "📖 <b>ব্যবহার:</b>\n<code>/guild ID</code>" if lang == "bn" else "📖 <b>Usage:</b>\n<code>/guild ID</code>"
        await m.answer(usage, link_preview_options=NO_PREVIEW); return
    gid_str = str(args[0]).strip()
    if not gid_str.isdigit():
        err = "❌ <b>সঠিক Guild ID দিন</b>" if lang == "bn" else "❌ <b>Enter a valid Guild ID</b>"
        await m.answer(err, link_preview_options=NO_PREVIEW); return

    title = "🛡️ <b>গিল্ড আনা হচ্ছে</b>" if lang == "bn" else "🛡️ <b>𝗙𝗘𝗧𝗖𝗛𝗜𝗡𝗚 𝗚𝗨𝗜𝗟𝗗</b>"
    anim, task = await start_loader(m, title)
    try:
        url = url_with(get_api("guild"), "id", gid_str)
        raw = await http_get_json(url, timeout=12, retries=2)
        await stop_loader(task)

        if raw is None or not isinstance(raw, dict):
            await safe_edit_text(anim, api_timeout_text(gid_str, lang), reply_markup=add_group_inline())
            return

        api_msg = extract_api_message(raw)
        data = raw
        status_ok = False
        st = str(raw.get("status", "")).lower()
        if st in ("success", "ok", "true", "1") or raw.get("success") is True:
            status_ok = True
        if isinstance(raw.get("data"), dict):
            inner = raw["data"]
            ist = str(inner.get("status", "")).lower()
            if ist in ("success", "ok", "true", "1") or inner.get("success") is True or "guild" in inner:
                data = inner; status_ok = True
        if isinstance(raw.get("result"), dict) and "guild" in raw["result"]:
            data = raw["result"]; status_ok = True
        if isinstance(data, dict) and "guild" in data:
            status_ok = True

        if not status_ok or not isinstance(data.get("guild"), dict):
            if lang == "bn":
                nf = (
                    "❌ <b>গিল্ড পাওয়া যায়নি</b> ❌\n"
                    "━━━━━━━━━━━━━━━━━━\n\n"
                    f"🆔 <b>গিল্ড আইডি:</b> <code>{esc(gid_str)}</code>\n\n"
                    f"📄 <b>মেসেজ:</b>\n<i>{esc(api_msg or 'গিল্ড পাওয়া যায়নি অথবা আইডি ভুল।')}</i>"
                )
            else:
                nf = (
                    "❌ <b>𝗚𝗨𝗜𝗟𝗗 𝗡𝗢𝗧 𝗙𝗢𝗨𝗡𝗗</b> ❌\n"
                    "━━━━━━━━━━━━━━━━━━\n\n"
                    f"🆔 <b>𝗚𝘂𝗶𝗹𝗱 𝗜𝗗:</b> <code>{esc(gid_str)}</code>\n\n"
                    f"📄 <b>𝗠𝗲𝘀𝘀𝗮𝗴𝗲:</b>\n<i>{esc(api_msg or 'Guild not found or invalid ID.')}</i>"
                )
            await safe_edit_text(anim, nf, reply_markup=add_group_inline())
            return

        g = data.get("guild") or {}
        leader = data.get("leader") or {}
        extra = data.get("extra_fields") or {}
        members = g.get("members") or {}
        entry = g.get("entry") or {}
        avatar = g.get("avatar") or {}

        gid    = g.get("guild_id") or gid_str
        name   = g.get("name") or "N/A"
        level  = g.get("level", 0)
        reg    = g.get("region") or "N/A"
        glory  = g.get("glory_formatted") or fmt_num(g.get("glory", 0))
        hpoint = fmt_num(g.get("honor_point", 0))
        wglory = g.get("weekly_glory_formatted") or fmt_num(g.get("weekly_glory", 0))
        slogan = g.get("slogan") or ""
        created = g.get("created_at") or "N/A"
        created_ts = g.get("created_timestamp", 0)
        age_days = g.get("guild_age_days", 0)
        captain_uid = g.get("captain_uid") or "N/A"

        badge_id = avatar.get("badge_id", 0)
        frame_id = avatar.get("frame_id", 0)

        member_count = members.get("member_count", 0)
        capacity = members.get("capacity", 0)
        slots_full = members.get("slots_full", 0)
        slots_remaining = members.get("slots_remaining", 0)
        members_fmt = members.get("members_formatted") or f"{member_count}/{capacity}"

        entry_type = entry.get("entry_type", 0)
        entry_type_name = entry.get("entry_type_name") or "N/A"

        l_name = leader.get("name") or "N/A"
        l_uid  = leader.get("uid") or "N/A"
        l_level = leader.get("level", 0)
        l_likes = leader.get("likes", 0)

        f20 = extra.get("field_20", 0)
        f38 = extra.get("field_38", 0)
        f39 = extra.get("field_39", 0)
        f44 = extra.get("field_44", 0)

        if lang == "bn":
            body = (
                "👑 <b>লিডার</b>\n"
                f"▫️ নাম: {esc(str(l_name))}\n"
                f"▫️ ইউআইডি: {esc(str(l_uid))}\n"
                f"▫️ লেভেল: {l_level}\n"
                f"▫️ লাইকস: {fmt_num(l_likes)}\n\n"
                "🗂️ <b>এক্সট্রা ফিল্ডস</b>\n"
                f"▫️ ফিল্ড ২০: {fmt_num(f20)}\n"
                f"▫️ ফিল্ড ৩৮: {fmt_num(f38)}\n"
                f"▫️ ফিল্ড ৩৯: {fmt_num(f39)}\n"
                f"▫️ ফিল্ড ৪৪: {fmt_num(f44)}\n\n"
                "📌 <b>মেম্বার</b>\n"
                f"▫️ মেম্বার সংখ্যা: {member_count}\n"
                f"▫️ ক্যাপাসিটি: {capacity}\n"
                f"▫️ স্লট ফুল: {slots_full}\n"
                f"▫️ স্লট বাকি: {slots_remaining}\n"
                f"▫️ মেম্বার: {members_fmt}\n\n"
                "🚪 <b>এন্ট্রি</b>\n"
                f"▫️ এন্ট্রি টাইপ: {entry_type}\n"
                f"▫️ এন্ট্রি টাইপ নাম: {esc(str(entry_type_name))}\n\n"
                "🎨 <b>অ্যাভাটার</b>\n"
                f"▫️ ব্যাজ আইডি: {badge_id}\n"
                f"▫️ ফ্রেম আইডি: {frame_id}\n\n"
                f"▫️ গ্লোরি: {glory}\n"
                f"▫️ অনার পয়েন্ট: {hpoint}\n"
                f"▫️ সাপ্তাহিক গ্লোরি: {wglory}\n"
                f"▫️ স্লোগান: {esc(str(slogan))}\n"
                f"▫️ তৈরি: {esc(str(created))}\n"
                f"▫️ তৈরি টাইমস্ট্যাম্প: {created_ts}\n"
                f"▫️ গিল্ড বয়স দিন: {age_days}\n"
                f"▫️ ক্যাপ্টেন ইউআইডি: {esc(str(captain_uid))}"
            )
            text = (
                "🛡️ <b>ফ্রি ফায়ার গিল্ড ইনফো</b> 🛡️\n"
                "━━━━━━━━━━━━━━━━━━\n"
                f"🆔 <b>গিল্ড আইডি:</b> <code>{esc(str(gid))}</code>\n"
                f"🏰 <b>নাম:</b> {esc(str(name))}\n"
                f"⭐ <b>লেভেল:</b> {level}\n"
                f"🌍 <b>রিজিয়ন:</b> {esc(str(reg))}\n\n"
                f"<blockquote expandable>{body}</blockquote>"
                + owner_footer("bn")
            )
        else:
            body = (
                "👑 <b>𝗟𝗘𝗔𝗗𝗘𝗥</b>\n"
                f"▫️ 𝗡𝗮𝗺𝗲: {esc(str(l_name))}\n"
                f"▫️ 𝗨𝗜𝗗: {esc(str(l_uid))}\n"
                f"▫️ 𝗟𝗲𝘃𝗲𝗹: {l_level}\n"
                f"▫️ 𝗟𝗶𝗸𝗲𝘀: {fmt_num(l_likes)}\n\n"
                "🗂️ <b>𝗘𝗫𝗧𝗥𝗔 𝗙𝗜𝗘𝗟𝗗𝗦</b>\n"
                f"▫️ 𝗙𝗶𝗲𝗹𝗱 𝟮𝟬: {fmt_num(f20)}\n"
                f"▫️ 𝗙𝗶𝗲𝗹𝗱 𝟯𝟴: {fmt_num(f38)}\n"
                f"▫️ 𝗙𝗶𝗲𝗹𝗱 𝟯𝟵: {fmt_num(f39)}\n"
                f"▫️ 𝗙𝗶𝗲𝗹𝗱 𝟰𝟰: {fmt_num(f44)}\n\n"
                "📌 <b>𝗠𝗲𝗺𝗯𝗲𝗿𝘀</b>\n"
                f"▫️ 𝗠𝗲𝗺𝗯𝗲𝗿 𝗖𝗼𝘂𝗻𝘁: {member_count}\n"
                f"▫️ 𝗖𝗮𝗽𝗮𝗰𝗶𝘁𝘆: {capacity}\n"
                f"▫️ 𝗦𝗹𝗼𝘁𝘀 𝗙𝘂𝗹𝗹: {slots_full}\n"
                f"▫️ 𝗦𝗹𝗼𝘁𝘀 𝗥𝗲𝗺𝗮𝗶𝗻𝗶𝗻𝗴: {slots_remaining}\n"
                f"▫️ 𝗠𝗲𝗺𝗯𝗲𝗿𝘀: {members_fmt}\n\n"
                "🚪 <b>𝗘𝗡𝗧𝗥𝗬</b>\n"
                f"▫️ 𝗘𝗻𝘁𝗿𝘆 𝗧𝘆𝗽𝗲: {entry_type}\n"
                f"▫️ 𝗘𝗻𝘁𝗿𝘆 𝗧𝘆𝗽𝗲 𝗡𝗮𝗺𝗲: {esc(str(entry_type_name))}\n\n"
                "🎨 <b>𝗔𝗩𝗔𝗧𝗔𝗥</b>\n"
                f"▫️ 𝗕𝗮𝗱𝗴𝗲 𝗜𝗗: {badge_id}\n"
                f"▫️ 𝗙𝗿𝗮𝗺𝗲 𝗜𝗗: {frame_id}\n\n"
                f"▫️ 𝗚𝗹𝗼𝗿𝘆: {glory}\n"
                f"▫️ 𝗛𝗼𝗻𝗼𝗿 𝗣𝗼𝗶𝗻𝘁: {hpoint}\n"
                f"▫️ 𝗪𝗲𝗲𝗸𝗹𝘆 𝗚𝗹𝗼𝗿𝘆: {wglory}\n"
                f"▫️ 𝗦𝗹𝗼𝗴𝗮𝗻: {esc(str(slogan))}\n"
                f"▫️ 𝗖𝗿𝗲𝗮𝘁𝗲𝗱 𝗔𝘁: {esc(str(created))}\n"
                f"▫️ 𝗖𝗿𝗲𝗮𝘁𝗲𝗱 𝗧𝗶𝗺𝗲𝘀𝘁𝗮𝗺𝗽: {created_ts}\n"
                f"▫️ 𝗚𝘂𝗶𝗹𝗱 𝗔𝗴𝗲 𝗗𝗮𝘆𝘀: {age_days}\n"
                f"▫️ 𝗖𝗮𝗽𝘁𝗮𝗶𝗻 𝗨𝗜𝗗: {esc(str(captain_uid))}"
            )
            text = (
                "🛡️ <b>𝗙𝗥𝗘𝗘 𝗙𝗜𝗥𝗘 𝗚𝗨𝗜𝗟𝗗 𝗜𝗡𝗙𝗢</b> 🛡️\n"
                "━━━━━━━━━━━━━━━━━━\n"
                f"🆔 <b>𝗚𝘂𝗶𝗹𝗱 𝗜𝗗:</b> <code>{esc(str(gid))}</code>\n"
                f"🏰 <b>𝗡𝗮𝗺𝗲:</b> {esc(str(name))}\n"
                f"⭐ <b>𝗟𝗲𝘃𝗲𝗹:</b> {level}\n"
                f"🌍 <b>𝗥𝗲𝗴𝗶𝗼𝗻:</b> {esc(str(reg))}\n\n"
                f"<blockquote expandable>{body}</blockquote>"
                + owner_footer("en")
            )

        await safe_edit_text(anim, text, reply_markup=add_group_inline())
    except Exception as e:
        await stop_loader(task)
        log.error(f"guild err: {e}")
        await safe_edit_text(anim, f"❌ <b>Error</b>\n\n<code>{esc(str(e))}</code>")

# ════════════════════════════════════════════════════════════
#  /checkban
# ════════════════════════════════════════════════════════════
async def do_bancheck(m: Message, args: list):
    lang = get_user_lang(m.from_user.id)
    if not args:
        usage = "📖 <b>ব্যবহার:</b>\n<code>/checkban UID</code>" if lang == "bn" else "📖 <b>Usage:</b>\n<code>/checkban UID</code>"
        await m.answer(usage, link_preview_options=NO_PREVIEW); return
    uid_str = str(args[0]).strip()
    if not uid_str.isdigit():
        err = "❌ <b>সঠিক UID দিন</b>" if lang == "bn" else "❌ <b>Enter a valid UID</b>"
        await m.answer(err, link_preview_options=NO_PREVIEW); return

    title = "🔎 <b>ব্যান চেক করা হচ্ছে</b>" if lang == "bn" else "🔎 <b>𝗕𝗔𝗡 𝗖𝗛𝗘𝗖𝗞𝗜𝗡𝗚</b>"
    anim, task = await start_loader(m, title)
    try:
        url = url_with(get_api("bancheck"), "uid", uid_str)
        data = await http_get_json(url, timeout=12, retries=2)
        await stop_loader(task)

        if not data or not isinstance(data, dict):
            await safe_edit_text(anim, api_timeout_text(uid_str, lang), reply_markup=add_group_inline())
            return

        banned = False
        name = data.get("name") or data.get("player_name") or "N/A"
        reg  = data.get("region") or "N/A"

        if "is_banned" in data: banned = bool(data["is_banned"])
        elif "banned" in data: banned = bool(data["banned"])
        elif "ban_status" in data:
            bs = str(data["ban_status"]).lower()
            banned = "banned" in bs and "not" not in bs
        elif "status" in data:
            st = str(data["status"]).lower()
            if st in ("banned", "true"): banned = True
            elif "not" in st or st in ("not_banned", "clean", "false", "success"): banned = False
        elif "data" in data and isinstance(data["data"], dict):
            d = data["data"]
            name = d.get("name") or name; reg = d.get("region") or reg
            banned = bool(d.get("is_banned") or d.get("banned") or
                          ("banned" in str(d.get("status", "")).lower() and
                           "not" not in str(d.get("status", "")).lower()))

        ban_reason = data.get("ban_reason") or data.get("reason") or "N/A"
        ban_type   = data.get("ban_type") or "Permanent"
        banned_at  = data.get("banned_at") or "N/A"
        unban_at   = data.get("unban_at") or "N/A"
        duration   = data.get("ban_duration") or data.get("duration") or "Permanent"
        issued_by  = data.get("issued_by") or "N/A"
        appeal     = data.get("appeal_url") or data.get("appeal") or "N/A"

        if lang == "bn":
            if banned:
                body = (
                    "🔎 <b>ব্যান রেজাল্ট</b>\n"
                    "▫️ 🔴 স্ট্যাটাস: ব্যানড\n"
                    "▫️ ⚠️ এই ইউআইডি ব্যানড অবস্থায় আছে!\n\n"
                    "📋 <b>ব্যান ডিটেইলস</b>\n"
                    f"▫️ কারণ: {esc(str(ban_reason))}\n"
                    f"▫️ ব্যান টাইপ: {esc(str(ban_type))}\n"
                    f"▫️ ব্যানড এট: {esc(str(banned_at))}\n"
                    f"▫️ আনব্যান এট: {esc(str(unban_at))}\n"
                    f"▫️ সময়কাল: {esc(str(duration))}\n"
                    f"▫️ ইস্যু বাই: {esc(str(issued_by))}\n"
                    f"▫️ আপিল: {esc(str(appeal))}"
                )
                header = "🚫 <b>ফ্রি ফায়ার ব্যান চেক</b> 🚫"
            else:
                body = (
                    "🔎 <b>ব্যান রেজাল্ট</b>\n"
                    "▫️ 🟢 স্ট্যাটাস: নট ব্যানড\n"
                    "▫️ ✅ এই ইউআইডি ব্যানড নয় — একদম ক্লিন!"
                )
                header = "✅ <b>ফ্রি ফায়ার ব্যান চেক</b> ✅"
        else:
            if banned:
                body = (
                    "🔎 <b>𝗕𝗔𝗡 𝗥𝗘𝗦𝗨𝗟𝗧</b>\n"
                    "▫️ 🔴 STATUS: BANNED\n"
                    "▫️ ⚠️ This UID is currently banned!\n\n"
                    "📋 <b>𝗕𝗔𝗡 𝗗𝗘𝗧𝗔𝗜𝗟𝗦</b>\n"
                    f"▫️ 𝗥𝗲𝗮𝘀𝗼𝗻: {esc(str(ban_reason))}\n"
                    f"▫️ 𝗕𝗮𝗻 𝗧𝘆𝗽𝗲: {esc(str(ban_type))}\n"
                    f"▫️ 𝗕𝗮𝗻𝗻𝗲𝗱 𝗔𝘁: {esc(str(banned_at))}\n"
                    f"▫️ 𝗨𝗻𝗯𝗮𝗻 𝗔𝘁: {esc(str(unban_at))}\n"
                    f"▫️ 𝗗𝘂𝗿𝗮𝘁𝗶𝗼𝗻: {esc(str(duration))}\n"
                    f"▫️ 𝗜𝘀𝘀𝘂𝗲𝗱 𝗕𝘆: {esc(str(issued_by))}\n"
                    f"▫️ 𝗔𝗽𝗽𝗲𝗮𝗹: {esc(str(appeal))}"
                )
                header = "🚫 <b>𝗙𝗥𝗘𝗘 𝗙𝗜𝗥𝗘 𝗕𝗔𝗡 𝗖𝗛𝗘𝗖𝗞</b> 🚫"
            else:
                body = (
                    "🔎 <b>𝗕𝗔𝗡 𝗥𝗘𝗦𝗨𝗟𝗧</b>\n"
                    "▫️ 🟢 STATUS: NOT BANNED\n"
                    "▫️ ✅ This UID is NOT banned — completely clean!"
                )
                header = "✅ <b>𝗙𝗥𝗘𝗘 𝗙𝗜𝗥𝗘 𝗕𝗔𝗡 𝗖𝗛𝗘𝗖𝗞</b> ✅"

        if lang == "bn":
            text = (
                f"{header}\n"
                "━━━━━━━━━━━━━━━━━━\n"
                f"🆔 <b>ইউআইডি:</b> <code>{esc(uid_str)}</code>\n"
                f"👤 <b>নাম:</b> {esc(str(name))}\n"
                f"🌍 <b>রিজিয়ন:</b> {esc(str(reg))}\n\n"
                f"<blockquote expandable>{body}</blockquote>"
                + owner_footer("bn")
            )
        else:
            text = (
                f"{header}\n"
                "━━━━━━━━━━━━━━━━━━\n"
                f"🆔 <b>𝗨𝗜𝗗:</b> <code>{esc(uid_str)}</code>\n"
                f"👤 <b>𝗡𝗮𝗺𝗲:</b> {esc(str(name))}\n"
                f"🌍 <b>𝗥𝗲𝗴𝗶𝗼𝗻:</b> {esc(str(reg))}\n\n"
                f"<blockquote expandable>{body}</blockquote>"
                + owner_footer("en")
            )

        await safe_edit_text(anim, text, reply_markup=add_group_inline())
    except Exception as e:
        await stop_loader(task)
        log.error(f"ban err: {e}")
        await safe_edit_text(anim, f"❌ <b>Error</b>\n\n<code>{esc(str(e))}</code>")

# ════════════════════════════════════════════════════════════
#  /banner & /outfits
# ════════════════════════════════════════════════════════════
async def do_banner(m: Message, args: list):
    lang = get_user_lang(m.from_user.id)
    if not args or not str(args[0]).isdigit():
        usage = "📖 <b>ব্যবহার:</b>\n<code>/banner UID</code>" if lang == "bn" else "📖 <b>Usage:</b>\n<code>/banner UID</code>"
        await m.answer(usage, link_preview_options=NO_PREVIEW); return
    uid_str = str(args[0]).strip()
    title = "🎨 <b>ব্যানার তৈরি হচ্ছে</b>" if lang == "bn" else "🎨 <b>𝗚𝗘𝗡𝗘𝗥𝗔𝗧𝗜𝗡𝗚 𝗕𝗔𝗡𝗡𝗘𝗥</b>"
    anim, task = await start_loader(m, title)
    try:
        url = url_with(get_api("banner"), "uid", uid_str)
        img = await http_get_bytes(url, timeout=20, retries=2)
        await stop_loader(task)
        if not img or not (img[:2] == b'\xff\xd8' or img[:8] == b'\x89PNG\r\n\x1a\n'):
            nf = "❌ <b>ব্যানার পাওয়া যায়নি</b>" if lang == "bn" else "❌ <b>Banner not found</b>"
            await safe_edit_text(anim, nf, reply_markup=add_group_inline())
            return
        cap = (
            f"🎨 <b>ব্যানার</b>\n🆔 <code>{esc(uid_str)}</code>" + owner_footer("bn")
            if lang == "bn" else
            f"🎨 <b>BANNER</b>\n🆔 <code>{esc(uid_str)}</code>" + owner_footer("en")
        )
        await m.answer_photo(
            BufferedInputFile(img, filename=f"banner_{uid_str}.png"),
            caption=cap,
            reply_markup=add_group_inline(),
        )
        try: await anim.delete()
        except: pass
    except Exception as e:
        await stop_loader(task)
        await safe_edit_text(anim, f"❌ <b>Error:</b> <code>{esc(str(e))}</code>")

async def do_outfits(m: Message, args: list):
    lang = get_user_lang(m.from_user.id)
    if not args or not str(args[0]).isdigit():
        usage = "📖 <b>ব্যবহার:</b>\n<code>/outfits UID</code>" if lang == "bn" else "📖 <b>Usage:</b>\n<code>/outfits UID</code>"
        await m.answer(usage, link_preview_options=NO_PREVIEW); return
    uid_str = str(args[0]).strip()
    title = "👕 <b>আউটফিট তৈরি হচ্ছে</b>" if lang == "bn" else "👕 <b>𝗚𝗘𝗡𝗘𝗥𝗔𝗧𝗜𝗡𝗚 𝗢𝗨𝗧𝗙𝗜𝗧</b>"
    anim, task = await start_loader(m, title)
    try:
        url = url_with(get_api("outfit"), "uid", uid_str)
        img = await http_get_bytes(url, timeout=20, retries=2)
        await stop_loader(task)
        if not img or not (img[:2] == b'\xff\xd8' or img[:8] == b'\x89PNG\r\n\x1a\n'):
            nf = "❌ <b>আউটফিট পাওয়া যায়নি</b>" if lang == "bn" else "❌ <b>Outfit not found</b>"
            await safe_edit_text(anim, nf, reply_markup=add_group_inline())
            return
        cap = (
            f"👕 <b>আউটফিট</b>\n🆔 <code>{esc(uid_str)}</code>" + owner_footer("bn")
            if lang == "bn" else
            f"👕 <b>OUTFIT</b>\n🆔 <code>{esc(uid_str)}</code>" + owner_footer("en")
        )
        await m.answer_photo(
            BufferedInputFile(img, filename=f"outfit_{uid_str}.png"),
            caption=cap,
            reply_markup=add_group_inline(),
        )
        try: await anim.delete()
        except: pass
    except Exception as e:
        await stop_loader(task)
        await safe_edit_text(anim, f"❌ <b>Error:</b> <code>{esc(str(e))}</code>")

# ════════════════════════════════════════════════════════════
#  COMMANDS
# ════════════════════════════════════════════════════════════
@dp.message(Command("info"))
async def cmd_info(m: Message):
    await do_info(m, (m.text or "").split()[1:])

@dp.message(Command("guild"))
async def cmd_guild(m: Message):
    await do_guild(m, (m.text or "").split()[1:])

@dp.message(Command("checkban"))
@dp.message(Command("bancheck"))
async def cmd_checkban(m: Message):
    await do_bancheck(m, (m.text or "").split()[1:])

@dp.message(Command("banner"))
async def cmd_banner(m: Message):
    await do_banner(m, (m.text or "").split()[1:])

@dp.message(Command("outfits"))
async def cmd_outfits(m: Message):
    await do_outfits(m, (m.text or "").split()[1:])

# ════════════════════════════════════════════════════════════
#  ADMIN PANEL (only via /admin command)
# ════════════════════════════════════════════════════════════
def ikb_admin():
    maint = is_maintenance()
    return ikb([
        [ibtn("👥 ALL USERS", callback_data="admin:users", style="primary"),
         ibtn("📊 STATS", callback_data="admin:status", style="success")],
        [ibtn("🔎 INFO API", callback_data="api:set:info", style="primary"),
         ibtn("👕 OUTFITS API", callback_data="api:set:outfit", style="success")],
        [ibtn("🎨 BANNER API", callback_data="api:set:banner", style="success"),
         ibtn("🛡️ GUILD API", callback_data="api:set:guild", style="primary")],
        [ibtn("🚫 BANCHECK API", callback_data="api:set:bancheck", style="danger")],
        [ibtn("📢 BROADCAST", callback_data="admin:broadcast", style="primary"),
         ibtn("💾 DATABASE BACKUP", callback_data="admin:backup", style="success")],
        [ibtn("🔧 MAINTENANCE OFF" if maint else "🔧 MAINTENANCE ON",
              callback_data="admin:maint", style="danger" if maint else "primary")],
        [ibtn("❌ CLOSE", callback_data="back:main", style="danger")],
    ])

def ikb_user_detail(uid: int, banned: bool):
    return ikb([
        [ibtn("✅ UNBAN" if banned else "🚫 BAN",
              callback_data=f"admin:{'unban' if banned else 'ban'}:{uid}",
              style="success" if banned else "danger")],
        [ibtn("🔙 USERS", callback_data="admin:users", style="primary")],
        [ibtn("🏠 MAIN MENU", callback_data="back:main", style="success")],
    ])

STATE: dict[int, dict] = {}

@dp.message(Command("admin"))
async def cmd_admin(m: Message):
    if not is_admin(m.from_user.id): return
    await m.answer(
        "╔═══════════════════════╗\n"
        "    👑 <b>ADMIN PANEL</b>\n"
        "╚═══════════════════════╝\n\n"
        "নিচের যেকোনো অপশন বেছে নিন:",
        reply_markup=ikb_admin(), link_preview_options=NO_PREVIEW
    )

@dp.callback_query(F.data == "back:main")
async def cb_back_main(cb: CallbackQuery):
    STATE.pop(cb.from_user.id, None)
    chat_id = cb.message.chat.id
    is_priv = cb.message.chat.type == "private"
    try: await cb.message.delete()
    except: pass
    lang = get_user_lang(cb.from_user.id)
    if is_priv:
        msg = "✨ <b>আবার স্বাগতম!</b>" if lang == "bn" else "✨ <b>Welcome Back!</b>"
        await send_with_main_kb(chat_id, msg)
    else:
        await send_welcome(chat_id, cb.from_user, False)
    await cb.answer()

@dp.callback_query(F.data == "admin:users")
async def cb_admin_users(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        await cb.answer("⛔ Admin only", show_alert=True); return
    users = all_users()
    if not users:
        await cb.answer("কোনো user নেই", show_alert=True); return
    rows = [[ibtn(f"{'🚫' if u['banned'] else '👤'} {u['first_name'][:20] or 'User'} • {u['uid']}",
                  callback_data=f"admin:user:{u['uid']}", style="primary")] for u in users[:50]]
    rows.append([ibtn("🔙 ADMIN HOME", callback_data="admin:home", style="primary")])
    await cb.message.edit_text(
        f"👥 <b>ALL USERS ({len(users)})</b>\n\nকোনো user কে দেখতে চাইলে ট্যাপ করুন:",
        reply_markup=ikb(rows), link_preview_options=NO_PREVIEW
    )
    await cb.answer()

@dp.callback_query(F.data == "admin:home")
async def cb_admin_home(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        await cb.answer("⛔ Admin only", show_alert=True); return
    await cb.message.edit_text(
        "╔═══════════════════════╗\n"
        "    👑 <b>ADMIN PANEL</b>\n"
        "╚═══════════════════════╝\n\n"
        "নিচের যেকোনো অপশন বেছে নিন:",
        reply_markup=ikb_admin(), link_preview_options=NO_PREVIEW
    )
    await cb.answer()

@dp.callback_query(F.data.startswith("api:set:"))
async def cb_api_set(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        await cb.answer("⛔ Admin only", show_alert=True); return
    key = cb.data.split(":")[2]
    STATE[cb.from_user.id] = {"state": "await_api_url", "api_key": key}
    await cb.message.edit_text(
        f"🔧 <b>SET API — {key.upper()}</b>\n\n"
        f"বর্তমান URL:\n<code>{esc(get_api(key))}</code>\n\n"
        f"নতুন URL পাঠান (শুধু http দিয়ে শুরু):",
        reply_markup=ikb([[ibtn("🔙 BACK", callback_data="admin:home", style="primary")]]),
        link_preview_options=NO_PREVIEW
    )
    await cb.answer()

@dp.callback_query(F.data.startswith("admin:user:"))
async def cb_admin_user_detail(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        await cb.answer("⛔ Admin only", show_alert=True); return
    target = int(cb.data.split(":")[2])
    u = get_user(target)
    if not u:
        await cb.answer("User found হয়নি", show_alert=True); return
    text = (
        f"╔═══════════════════════╗\n"
        f"  👤 <b>USER DETAILS</b>\n"
        f"╚═══════════════════════╝\n\n"
        f"📛 <b>Name:</b> {esc(u['first_name'])}\n"
        f"🔗 <b>Username:</b> @{esc(u['username'] or '—')}\n"
        f"🆔 <b>ID:</b> <code>{target}</code>\n"
        f"🚫 <b>Banned:</b> {'Yes ❌' if u['banned'] else 'No ✅'}\n"
        f"🌐 <b>Lang:</b> {esc(u.get('lang') or 'en')}\n"
        f"📅 <b>Joined:</b> {fmt_date(u.get('joined_at', ''))}\n"
    )
    if u["banned"]:
        text += f"\n<b>Ban Reason:</b> {esc(u.get('ban_reason') or 'N/A')}\n"
    await cb.message.edit_text(text, reply_markup=ikb_user_detail(target, bool(u["banned"])), link_preview_options=NO_PREVIEW)
    await cb.answer()

@dp.callback_query(F.data.startswith("admin:ban:"))
async def cb_admin_ban(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        await cb.answer("⛔ Admin only", show_alert=True); return
    target = int(cb.data.split(":")[2])
    c = db(); c.execute("UPDATE users SET banned=1, ban_reason=? WHERE uid=?", ("Admin has banned you.", target)); c.commit(); c.close()
    await cb.answer("✅ User banned")
    tlang = get_user_lang(target)
    try:
        msg = ("🚫 <b>আপনি ব্যান হয়েছেন</b>\n\n<b>কারণ:</b> Admin has banned you."
               if tlang == "bn" else
               "🚫 <b>You have been banned</b>\n\n<b>Reason:</b> Admin has banned you.")
        await bot.send_message(target, msg)
    except: pass
    await cb_admin_user_detail(cb)

@dp.callback_query(F.data.startswith("admin:unban:"))
async def cb_admin_unban(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        await cb.answer("⛔ Admin only", show_alert=True); return
    target = int(cb.data.split(":")[2])
    c = db(); c.execute("UPDATE users SET banned=0, ban_reason='' WHERE uid=?", (target,)); c.commit(); c.close()
    await cb.answer("✅ User unbanned")
    tlang = get_user_lang(target)
    try:
        msg = "✅ <b>আপনি আনব্যান হয়েছেন!</b>" if tlang == "bn" else "✅ <b>You have been unbanned!</b>"
        await bot.send_message(target, msg)
    except: pass
    await cb_admin_user_detail(cb)

@dp.callback_query(F.data == "admin:status")
async def cb_admin_status(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        await cb.answer("⛔ Admin only", show_alert=True); return
    users = all_users(); total = len(users); banned = sum(1 for u in users if u["banned"])
    uptime = int(time.time() - BOT_START)
    text = (
        "╔═══════════════════════╗\n"
        "  📊 <b>BOT STATUS</b>\n"
        "╚═══════════════════════╝\n\n"
        f"👥 <b>Total Users:</b> {total}\n"
        f"🚫 <b>Banned:</b> {banned}\n"
        f"✅ <b>Active:</b> {total - banned}\n"
        f"⏱ <b>Uptime:</b> {uptime // 3600}h {(uptime % 3600) // 60}m\n"
        f"🤖 <b>Bot:</b> {BOT_NAME}\n"
        f"🔧 <b>Maintenance:</b> {'ON' if is_maintenance() else 'OFF'}\n"
    )
    await cb.message.edit_text(
        text,
        reply_markup=ikb([
            [ibtn("🔙 ADMIN HOME", callback_data="admin:home", style="primary")],
            [ibtn("🏠 MAIN MENU", callback_data="back:main", style="success")],
        ]),
        link_preview_options=NO_PREVIEW
    )
    await cb.answer()

@dp.callback_query(F.data == "admin:broadcast")
async def cb_admin_broadcast(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        await cb.answer("⛔ Admin only", show_alert=True); return
    STATE[cb.from_user.id] = {"state": "await_broadcast"}
    await cb.message.edit_text(
        "📢 <b>BROADCAST</b>\n\n"
        "যেকোনো মেসেজ পাঠান — Photo, Sticker, Text, File, Video সবই চলবে।\n"
        "বাতিল করতে <code>/cancel</code>।",
        reply_markup=ikb([[ibtn("🔙 BACK", callback_data="admin:home", style="primary")]]),
        link_preview_options=NO_PREVIEW
    )
    await cb.answer()

@dp.callback_query(F.data == "admin:backup")
async def cb_admin_backup(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        await cb.answer("⛔ Admin only", show_alert=True); return
    await cb.answer("📦 Backup তৈরি হচ্ছে...")
    fp = await make_backup_json()
    if fp and fp.exists():
        await bot.send_document(cb.from_user.id, BufferedInputFile(fp.read_bytes(), filename=fp.name),
                                caption="💾 <b>Backup.json</b>")
    else:
        await bot.send_message(cb.from_user.id, "❌ Backup fail")

@dp.callback_query(F.data == "admin:maint")
async def cb_admin_maint(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        await cb.answer("⛔ Admin only", show_alert=True); return
    new_state = "0" if is_maintenance() else "1"
    save_setting("maintenance", new_state)
    await cb.answer(f"Maintenance {'ON' if new_state=='1' else 'OFF'}")
    await cb.message.edit_text(
        "╔═══════════════════════╗\n"
        "    👑 <b>ADMIN PANEL</b>\n"
        "╚═══════════════════════╝\n\n"
        "নিচের যেকোনো অপশন বেছে নিন:",
        reply_markup=ikb_admin(), link_preview_options=NO_PREVIEW
    )

# ════════════════════════════════════════════════════════════
#  DAILY BACKUP
# ════════════════════════════════════════════════════════════
async def make_backup_json():
    try:
        fp = BACKUP_DIR / f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        users = all_users()
        with open(fp, "w", encoding="utf-8") as f:
            json.dump({"timestamp": datetime.now().isoformat(), "total_users": len(users), "users": users},
                      f, ensure_ascii=False, indent=2, default=str)
        files = sorted(BACKUP_DIR.glob("backup_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in files[10:]:
            try: old.unlink()
            except: pass
        return fp
    except Exception as e:
        log.error(f"backup err: {e}"); return None

async def daily_backup_loop():
    await asyncio.sleep(30)
    last_sent = None
    while True:
        try:
            now = now_ist()
            key = f"{now.strftime('%Y-%m-%d')}_{'AM' if now.hour < 12 else 'PM'}"
            if now.hour in (9, 21) and now.minute < 2 and last_sent != key:
                fp = await make_backup_json()
                if fp:
                    caption = (f"💾 <b>DAILY BACKUP</b>\n"
                               f"📅 {now.strftime('%d %b %Y, %I:%M %p')}\n"
                               f"👥 Users: {len(all_users())}")
                    for adm in [ADMIN_ID, ADMIN_ID_2]:
                        if adm:
                            try:
                                await bot.send_document(adm, BufferedInputFile(fp.read_bytes(), filename=fp.name),
                                                        caption=caption)
                            except Exception as e:
                                log.warning(f"backup send {adm}: {e}")
                    last_sent = key
                await asyncio.sleep(120)
            else:
                await asyncio.sleep(60)
        except Exception as e:
            log.error(f"backup loop: {e}"); await asyncio.sleep(60)

# ════════════════════════════════════════════════════════════
#  REPLY KEYBOARD HANDLERS
# ════════════════════════════════════════════════════════════
@dp.message(F.text == "🔎 UID TO INFO")
async def btn_info(m: Message):
    if not is_private(m): return
    lang = get_user_lang(m.from_user.id)
    STATE[m.from_user.id] = {"state": "await_info_uid"}
    title = "ইউআইডি টু ইনফো" if lang == "bn" else "UID TO INFO"
    await m.answer(uid_prompt_text("🔍", title, False, lang),
                   reply_markup=kb_cancel(), link_preview_options=NO_PREVIEW)

@dp.message(F.text == "👕 OUTFITS")
async def btn_outfit(m: Message):
    if not is_private(m): return
    lang = get_user_lang(m.from_user.id)
    STATE[m.from_user.id] = {"state": "await_outfit_uid"}
    title = "ইউআইডি টু আউটফিট" if lang == "bn" else "UID TO OUTFIT"
    await m.answer(uid_prompt_text("🎨", title, False, lang),
                   reply_markup=kb_cancel(), link_preview_options=NO_PREVIEW)

@dp.message(F.text == "🎨 BANNERS")
async def btn_banner(m: Message):
    if not is_private(m): return
    lang = get_user_lang(m.from_user.id)
    STATE[m.from_user.id] = {"state": "await_banner_uid"}
    title = "ইউআইডি টু ব্যানার" if lang == "bn" else "UID TO BANNER"
    await m.answer(uid_prompt_text("🖼️", title, False, lang),
                   reply_markup=kb_cancel(), link_preview_options=NO_PREVIEW)

@dp.message(F.text == "🛡️ GUILD INFO")
async def btn_guild(m: Message):
    if not is_private(m): return
    lang = get_user_lang(m.from_user.id)
    STATE[m.from_user.id] = {"state": "await_guild_id"}
    title = "গিল্ড ইনফো" if lang == "bn" else "GUILD INFO"
    await m.answer(uid_prompt_text("🛡️", title, True, lang),
                   reply_markup=kb_cancel(), link_preview_options=NO_PREVIEW)

@dp.message(F.text == "🚫 CHECK BAN")
async def btn_bancheck(m: Message):
    if not is_private(m): return
    lang = get_user_lang(m.from_user.id)
    STATE[m.from_user.id] = {"state": "await_bancheck_uid"}
    title = "ব্যান চেক" if lang == "bn" else "BAN CHECK"
    await m.answer(uid_prompt_text("🚫", title, False, lang),
                   reply_markup=kb_cancel(), link_preview_options=NO_PREVIEW)

@dp.message(F.text == "🌐 LANGUAGE")
async def btn_language(m: Message):
    if not is_private(m): return
    uid = m.from_user.id
    STATE[uid] = {"state": "await_language"}
    lang = get_user_lang(uid)
    prompt = (
        "🌐 <b>ভাষা নির্বাচন করুন</b>\n\nনিচের বাটন থেকে আপনার পছন্দের ভাষা বেছে নিন:"
        if lang == "bn" else
        "🌐 <b>Select Language</b>\n\nChoose your preferred language from the buttons below:"
    )
    await m.answer(prompt, reply_markup=kb_language(), link_preview_options=NO_PREVIEW)

@dp.message(F.text == "👑 OWNER")
async def btn_owner(m: Message):
    if not is_private(m): return
    lang = get_user_lang(m.from_user.id)
    if lang == "bn":
        text = (
            "👑 <b>𝙊𝙒𝙉𝙀𝙍 𝙄𝙉𝙁𝙊</b>\n\n"
            f"┣ 👤 নাম: <b>{OWNER_NAME}</b>\n"
            f"┣ 🔗 টেলিগ্রাম: @{OWNER_USER}\n"
            "┗ 💬 যোগাযোগ: যেকোনো ধরনের সাহায্য\n\n"
            "💖 যেকোনো প্রশ্ন বা সাপোর্টের জন্য নির্দ্বিধায় আমাদের সাথে যোগাযোগ করুন! ✨"
        )
    else:
        text = (
            "👑 <b>𝙊𝙒𝙉𝙀𝙍 𝙄𝙉𝙁𝙊</b>\n\n"
            f"┣ 👤 𝙉𝙖𝙢𝙚: <b>{OWNER_NAME}</b>\n"
            f"┣ 🔗 𝙏𝙚𝙡𝙚𝙜𝙧𝙖𝙢: @{OWNER_USER}\n"
            "┗ 💬 𝘾𝙤𝙣𝙩𝙖𝙘𝙩: 𝘼𝙣𝙮 𝙆𝙞𝙣𝙙 𝙊𝙛 𝙃𝙚𝙡𝙥\n\n"
            "💖 𝙁𝙤𝙧 𝘼𝙣𝙮 𝙌𝙪𝙚𝙧𝙮 𝙊𝙧 𝙎𝙪𝙥𝙥𝙤𝙧𝙩, 𝙁𝙚𝙚𝙡 𝙁𝙧𝙚𝙚 𝙏𝙤 𝘾𝙤𝙣𝙩𝙖𝙘𝙩 𝙐𝙨! ✨"
        )
    await m.answer(text, reply_markup=owner_inline(), link_preview_options=NO_PREVIEW)

@dp.message(F.text.in_({"🔙 BACK", "🔙 Back"}))
async def btn_back(m: Message):
    if not is_private(m): return
    uid = m.from_user.id
    STATE.pop(uid, None)
    lang = get_user_lang(uid)
    msg = "✨ <b>আবার স্বাগতম!</b>" if lang == "bn" else "✨ <b>Welcome Back!</b>"
    await send_with_main_kb(m.chat.id, msg)

@dp.message(F.text == "❌ CANCEL")
async def btn_cancel(m: Message):
    if not is_private(m): return
    uid = m.from_user.id
    STATE.pop(uid, None)
    lang = get_user_lang(uid)
    msg = "❌ বাতিল করা হয়েছে" if lang == "bn" else "❌ Cancelled"
    await m.answer(msg, link_preview_options=NO_PREVIEW)

# ════════════════════════════════════════════════════════════
#  ROUTER
# ════════════════════════════════════════════════════════════
@dp.message()
async def router(m: Message):
    uid = m.from_user.id
    text = (m.text or "").strip()

    if not get_user(uid):
        create_user(uid, m.from_user.username, m.from_user.first_name)
    u = get_user(uid)
    lang = get_user_lang(uid)
    if u and u["banned"]:
        if lang == "bn":
            await m.answer(f"🚫 <b>আপনি ব্যান করা হয়েছে</b>\n\n<b>কারণ:</b> {esc(u['ban_reason'])}",
                           link_preview_options=NO_PREVIEW)
        else:
            await m.answer(f"🚫 <b>You are banned</b>\n\n<b>Reason:</b> {esc(u['ban_reason'])}",
                           link_preview_options=NO_PREVIEW)
        return

    cur = STATE.get(uid, {})
    state = cur.get("state")

    # ── Language selection state ──
    if state == "await_language":
        if text == "🇧🇩 বাংলা":
            set_user_lang(uid, "bn")
            STATE.pop(uid, None)
            await send_with_main_kb(m.chat.id, "✅ <b>ভাষা পরিবর্তন করে বাংলা করা হয়েছে!</b>")
            return
        if text == "🇬🇧 English":
            set_user_lang(uid, "en")
            STATE.pop(uid, None)
            await send_with_main_kb(m.chat.id, "✅ <b>Language changed to English!</b>")
            return
        if text in ("🔙 Back", "🔙 BACK"):
            STATE.pop(uid, None)
            msg = "✨ <b>আবার স্বাগতম!</b>" if lang == "bn" else "✨ <b>Welcome Back!</b>"
            await send_with_main_kb(m.chat.id, msg)
            return
        # Other text while awaiting language
        err = ("⚠️ নিচের বাটন থেকে ভাষা নির্বাচন করুন।"
               if lang == "bn" else
               "⚠️ Please select a language from the buttons below.")
        await m.answer(err, reply_markup=kb_language(), link_preview_options=NO_PREVIEW)
        return

    # ── Broadcast: handles ANY message type (photo/sticker/text/file/video) ──
    if state == "await_broadcast" and is_admin(uid):
        if text == "/cancel":
            STATE.pop(uid, None)
            await m.answer("❌ Broadcast বাতিল", link_preview_options=NO_PREVIEW)
            return
        await m.answer("📢 Broadcast শুরু হচ্ছে...", link_preview_options=NO_PREVIEW)
        users = all_users(); ok = fail = 0
        for user in users:
            if user["banned"]: continue
            try:
                await bot.copy_message(chat_id=user["uid"], from_chat_id=m.chat.id, message_id=m.message_id)
                ok += 1; await asyncio.sleep(0.05)
            except: fail += 1
        STATE.pop(uid, None)
        await m.answer(f"✅ Broadcast সম্পন্ন\n✅ Success: {ok}\n❌ Failed: {fail}",
                       link_preview_options=NO_PREVIEW)
        return

    if not text:
        return

    if state == "await_api_url" and is_admin(uid):
        key = cur.get("api_key")
        if text.startswith("http"):
            save_setting(f"api_{key}", text)
            STATE.pop(uid, None)
            await m.answer(f"✅ <b>{key.upper()} API</b> আপডেট হয়েছে।",
                           link_preview_options=NO_PREVIEW)
        else:
            await m.answer("❌ সঠিক URL দিন (http দিয়ে শুরু)।", link_preview_options=NO_PREVIEW)
        return

    if state == "await_info_uid": STATE.pop(uid, None); await do_info(m, text.split()); return
    if state == "await_guild_id": STATE.pop(uid, None); await do_guild(m, text.split()); return
    if state == "await_bancheck_uid": STATE.pop(uid, None); await do_bancheck(m, text.split()); return
    if state == "await_banner_uid": STATE.pop(uid, None); await do_banner(m, text.split()); return
    if state == "await_outfit_uid": STATE.pop(uid, None); await do_outfits(m, text.split()); return

    if not is_private(m):
        return

    if lang == "bn":
        await m.answer(
            "🤖 <b>কমান্ড লিস্ট</b>\n\n"
            "🔹 /info UID — প্লেয়ার ইনফো\n"
            "🔹 /guild ID — গিল্ড ইনফো\n"
            "🔹 /checkban UID — ব্যান চেক\n"
            "🔹 /banner UID — ব্যানার\n"
            "🔹 /outfits UID — আউটফিট\n\n"
            "অথবা নিচের বাটনগুলো ব্যবহার করুন 👇",
            link_preview_options=NO_PREVIEW
        )
    else:
        await m.answer(
            "🤖 <b>Command List</b>\n\n"
            "🔹 /info UID — Player Info\n"
            "🔹 /guild ID — Guild Info\n"
            "🔹 /checkban UID — Ban Check\n"
            "🔹 /banner UID — Banner\n"
            "🔹 /outfits UID — Outfit\n\n"
            "Or use the buttons below 👇",
            link_preview_options=NO_PREVIEW
        )

# ════════════════════════════════════════════════════════════
#  STARTUP
# ════════════════════════════════════════════════════════════
async def main():
    global BOT_USERNAME
    init_db()
    log.info("🤖 Starting 『 𝙏9𝙓 𝙏𝘼𝘽𝘼𝙎𝙎𝙐𝙈 』 Bot v17.0...")

    try:
        me = await bot.get_me()
        BOT_USERNAME = me.username
        log.info(f"✅ Bot username: @{BOT_USERNAME}")
    except Exception as e:
        log.warning(f"⚠️ Could not fetch bot username: {e}")
        BOT_USERNAME = "your_bot"

    await start_web()
    asyncio.create_task(daily_backup_loop())

    try:
        await bot.delete_webhook(drop_pending_updates=False)
    except Exception as e:
        log.warning(f"delete_webhook: {e}")

    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Stopped.")
    except Exception as e:
        log.error(f"FATAL: {e}")
        sys.exit(1)
