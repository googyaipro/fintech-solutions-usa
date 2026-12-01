"""Telegram visual reporting and DSAR-compliant bot handlers via aiogram 3.x."""

from __future__ import annotations

import asyncio
import html
import io
import ipaddress
import logging
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, InlineKeyboardButton, InlineKeyboardMarkup, Message
from PIL import Image, ImageDraw, ImageFont

from fintech_core.config import get_settings
from fintech_core.i18n import SupportedLocale, translate
from fintech_core.models import FinancialSummary, TelegramReportRequest
from fintech_core.security.pii import mask_pii
from fintech_core.services.fed_rates import fetch_live_fx_rates
from fintech_core.storage.database import DatabaseManager

logger = logging.getLogger(__name__)
_FONT_BOLD_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
)
_FONT_REG_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
)


def _load_font(
    candidates: tuple[str, ...], size: int
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default(size=size)


def render_pnl_chart_png(
    company_name: str,
    period: str,
    summary: FinancialSummary,
    locale: SupportedLocale = "en",
) -> bytes:
    """Render high-DPI USD P&L bar chart in memory using Pillow (x86_64 generic safe)."""
    width, height = 1280, 720
    img = Image.new("RGB", (width, height), "#ffffff")
    draw = ImageDraw.Draw(img)

    title_font = _load_font(_FONT_BOLD_CANDIDATES, 28)
    value_font = _load_font(_FONT_BOLD_CANDIDATES, 20)
    label_font = _load_font(_FONT_REG_CANDIDATES, 20)
    axis_font = _load_font(_FONT_REG_CANDIDATES, 16)

    chart_left, chart_top = 120, 100
    chart_right, chart_bottom = 1210, 610
    draw.rectangle(
        [(chart_left, chart_top), (chart_right, chart_bottom)],
        fill="#f8fafc",
        outline="#cbd5e1",
        width=2,
    )

    title = f"{company_name} — P&L USD ({period})"
    draw.text((chart_left, 38), title[:72], fill="#0f172a", font=title_font)

    labels = [
        translate("dashboard.charts.barRevenue", locale=locale),
        translate("dashboard.charts.barOpex", locale=locale),
        translate("dashboard.charts.barEbitda", locale=locale),
        translate("dashboard.charts.barNetProfit", locale=locale),
    ]
    values = [
        float(summary.gross_revenue_usd),
        float(summary.opex_usd),
        float(summary.ebitda_usd),
        float(summary.net_profit_usd),
    ]
    colors = ["#3b82f6", "#f43f5e", "#eab308", "#10b981"]

    max_val = max([1.0, *(abs(v) for v in values)]) * 1.15
    min_val = min(0.0, *values) * 1.15
    span = max(1.0, max_val - min_val)
    zero_y = chart_bottom - int(((0.0 - min_val) / span) * (chart_bottom - chart_top))

    for step in range(5):
        frac = step / 4.0
        y = chart_bottom - int(frac * (chart_bottom - chart_top))
        grid_val = min_val + frac * span
        draw.line([(chart_left, y), (chart_right, y)], fill="#e2e8f0", width=1)
        draw.text((24, y - 9), f"${grid_val:,.0f}", fill="#64748b", font=axis_font)

    draw.line([(chart_left, zero_y), (chart_right, zero_y)], fill="#94a3b8", width=2)

    slot_width = (chart_right - chart_left) / len(values)
    bar_width = int(slot_width * 0.52)

    for idx, (label, val, color) in enumerate(zip(labels, values, colors, strict=True)):
        cx = int(chart_left + slot_width * (idx + 0.5))
        x0 = cx - bar_width // 2
        x1 = cx + bar_width // 2
        val_y = chart_bottom - int(((val - min_val) / span) * (chart_bottom - chart_top))
        top_y = min(zero_y, val_y)
        bot_y = max(zero_y, val_y)
        if bot_y - top_y < 2 and val != 0:
            bot_y = top_y + 2

        draw.rounded_rectangle(
            [(x0, top_y), (x1, bot_y)],
            radius=8,
            fill=color,
            outline="#1e293b",
            width=2,
        )

        val_txt = f"${val:,.0f}"
        val_bbox = draw.textbbox((0, 0), val_txt, font=value_font)
        tw = val_bbox[2] - val_bbox[0]
        th = val_bbox[3] - val_bbox[1]
        text_y = top_y - th - 10 if val >= 0 else bot_y + 8
        draw.text((cx - tw // 2, text_y), val_txt, fill="#1e293b", font=value_font)

        lbl_bbox = draw.textbbox((0, 0), label, font=label_font)
        lw = lbl_bbox[2] - lbl_bbox[0]
        draw.text((cx - lw // 2, chart_bottom + 20), label, fill="#0f172a", font=label_font)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    buf.seek(0)
    return buf.getvalue()


def _is_public_telegram_url(raw_url: str) -> bool:
    """Return True only if raw_url is a publicly routable HTTP(S) URL accepted by Telegram."""
    cleaned = raw_url.strip()
    if not cleaned:
        return False
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False

    host = parsed.hostname.lower().rstrip(".")
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        return False

    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return "." in host and not host.startswith(".")
    return ip.is_global


async def dispatch_executive_report(request: TelegramReportRequest) -> dict[str, Any]:
    """Generate local USD chart PNG and send bilingual briefing to Telegram channel."""
    settings = get_settings()
    if (
        not settings.telegram_bot_token
        or not settings.telegram_chat_id
        or settings.telegram_bot_token.startswith("your-")
    ):
        return {
            "status": "unavailable",
            "message": translate("errors.services.telegramMissingConfig", locale=request.locale),
        }

    png_bytes = await asyncio.to_thread(
        render_pnl_chart_png,
        request.company_name,
        request.period,
        request.financial_summary,
        request.locale,
    )

    s = request.financial_summary
    safe_company = html.escape(request.company_name)
    safe_period = html.escape(request.period)
    safe_regime = html.escape(s.recommended_regime)
    snippet = html.escape(request.ai_audit_report[:320]) if request.ai_audit_report else ""

    if request.locale == "ru":
        caption = (
            f"<b>📊 ФИНАНСОВЫЙ ОТЧЕТ США: {safe_period.upper()}</b>\n"
            f"🏢 <b>Компания:</b> {safe_company} ({s.tax_deduction_details.state_code})\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"💰 <b>Выручка:</b> ${s.gross_revenue_usd:,.0f}\n"
            f"📉 <b>OPEX:</b> ${s.opex_usd:,.0f}\n"
            f"📈 <b>EBITDA:</b> ${s.ebitda_usd:,.0f}\n"
            f"⚖️ <b>Режим:</b> {safe_regime}\n"
            f"💎 <b>Чистая прибыль:</b> <b>${s.net_profit_usd:,.0f}</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"{snippet}"
        )
        btn_label = "📊 Открыть дашборд"
    elif request.locale == "he":
        caption = (
            f"<b>📊 דוח פיננסי ארה״ב: {safe_period.upper()}</b>\n"
            f"🏢 <b>חברה:</b> {safe_company} ({s.tax_deduction_details.state_code})\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"💰 <b>הכנסות:</b> ${s.gross_revenue_usd:,.0f} USD\n"
            f"📉 <b>הוצאות תפעול (OPEX):</b> ${s.opex_usd:,.0f} USD\n"
            f"📈 <b>EBITDA:</b> ${s.ebitda_usd:,.0f} USD\n"
            f"⚖️ <b>ישות מיסוי מיטבית:</b> {safe_regime}\n"
            f"💎 <b>רווח נקי:</b> <b>${s.net_profit_usd:,.0f} USD</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"{snippet}"
        )
        btn_label = "📊 פתח לוח בקרה אינטראקטיבי"
    else:
        caption = (
            f"<b>📊 US EXECUTIVE FINANCIAL REPORT: {safe_period.upper()}</b>\n"
            f"🏢 <b>Company:</b> {safe_company} ({s.tax_deduction_details.state_code})\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"💰 <b>Revenue:</b> ${s.gross_revenue_usd:,.0f} USD\n"
            f"📉 <b>OPEX:</b> ${s.opex_usd:,.0f} USD\n"
            f"📈 <b>EBITDA:</b> ${s.ebitda_usd:,.0f} USD\n"
            f"⚖️ <b>Optimal Regime:</b> {safe_regime}\n"
            f"💎 <b>Net Profit:</b> <b>${s.net_profit_usd:,.0f} USD</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"{snippet}"
        )
        btn_label = "📊 Open Interactive Dashboard"

    dashboard_url = settings.telegram_webhook_base_url.strip()
    reply_markup: InlineKeyboardMarkup | None = None
    if _is_public_telegram_url(dashboard_url):
        reply_markup = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=btn_label, url=dashboard_url)]]
        )
    else:
        logger.info(
            "Skipping Telegram inline dashboard button for non-public URL '%s'",
            dashboard_url,
        )

    bot = Bot(token=settings.telegram_bot_token)
    try:
        photo = BufferedInputFile(png_bytes, filename="fintech_usa_pnl.png")
        await bot.send_photo(
            chat_id=settings.telegram_chat_id,
            photo=photo,
            caption=caption[:1024],
            parse_mode="HTML",
            reply_markup=reply_markup,
        )
        return {"status": "success", "message": "Dispatched to Telegram"}
    except Exception as exc:
        logger.error("Telegram dispatch failed: %s", mask_pii(str(exc)))
        return {"status": "error", "message": mask_pii(str(exc))}
    finally:
        await bot.session.close()


def create_bot_dispatcher(db: DatabaseManager) -> Dispatcher:
    """Create aiogram 3.x Dispatcher exposing operational and DSAR commands."""
    dp = Dispatcher()
    router = Router()

    @router.message(Command("start"))
    async def cmd_start(message: Message) -> None:
        await message.answer(
            "FinTech Solutions USA CFO Bot online.\n"
            "Commands: /rates | /last_audit | /export_data | /forget"
        )

    @router.message(Command("rates"))
    async def cmd_rates(message: Message) -> None:
        rates_resp = await fetch_live_fx_rates(db=db, locale="en")
        if rates_resp.status == "unavailable" or not rates_resp.rates:
            await message.answer("USD currency exchange rates are currently unavailable.")
            return
        lines = [f"{k}: ${v}" for k, v in rates_resp.rates.items() if k != "USD"]
        await message.answer(
            f"USD FX Rates (Fed Funds {rates_resp.fed_funds_rate}%):\n" + "\n".join(lines)
        )

    @router.message(Command("last_audit"))
    async def cmd_last_audit(message: Message) -> None:
        snap = await db.get_latest_snapshot()
        if not snap:
            await message.answer("No financial audit snapshots stored yet.")
            return
        await message.answer(
            f"Latest snapshot: {snap['snapshot_id']} ({snap['company_name']} - {snap['period']})"
        )

    @router.message(Command("export_data"))
    async def cmd_export_data(message: Message) -> None:
        subject_id = f"tg:{message.from_user.id}" if message.from_user else None
        payload = await db.export_all_user_data(subject_id=subject_id)
        await message.answer(f"DSAR JSON export: {len(payload['snapshots'])} snapshots")

    @router.message(Command("forget"))
    async def cmd_forget(message: Message) -> None:
        subject_id = f"tg:{message.from_user.id}" if message.from_user else None
        deleted = await db.erase_user_data(subject_id=subject_id)
        await message.answer(f"Local privacy records erased: {deleted}")

    dp.include_router(router)
    return dp
