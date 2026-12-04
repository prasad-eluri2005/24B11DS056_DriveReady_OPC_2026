import asyncio
import logging
import os
import uuid
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, filters
)
from langgraph.types import Command
from langgraph.errors import GraphRecursionError
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.FileHandler("pharmacy_ai.log", encoding="utf-8"), logging.StreamHandler()],
)
logging.getLogger("httpx").setLevel(logging.WARNING)

from team import graph
from tools import MEDICINES

log = logging.getLogger("pharmacy_ai")
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
PHARMACIST_CHAT_ID = os.getenv("PHARMACIST_CHAT_ID", "")
STAFF_CHAT_IDS = {
    value.strip() for value in os.getenv("STAFF_CHAT_IDS", "").split(",") if value.strip()
}
pending = {}


def caller_role(chat_id: int) -> str:
    value = str(chat_id)
    if PHARMACIST_CHAT_ID and value == PHARMACIST_CHAT_ID:
        return "pharmacist"
    if value in STAFF_CHAT_IDS:
        return "staff"
    return "customer"


def run_team(payload, thread_id):
    config = {"configurable": {"thread_id": thread_id}, "recursion_limit": 12}
    return graph.invoke(payload, config)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Welcome to Pharmacy Management AI. You can search the demo medicine catalogue, "
        "check pharmacy hours, or ask about store policies. This assistant cannot diagnose "
        "or prescribe. Orders require pharmacist review."
    )


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lines = ["Pharmacy AI — DEMO catalogue (not live stock):"]
    for item in MEDICINES.values():
        lines.append(f"• {item['name']}: Rs {item['price']:.2f} | stock {item['stock']}")
    await update.message.reply_text("\n".join(lines))


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Your Telegram chat ID is {update.effective_chat.id}. "
        "Share it only with the system administrator if staff access is required."
    )


async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    message = (update.message.text or "").strip()
    role = caller_role(chat_id)
    # Role is derived from configured Telegram IDs, never from user-supplied text.
    thread_id = str(uuid.uuid4())
    log.info("request received; role=%s", role)
    try:
        result = await asyncio.to_thread(
            run_team, {"message": message, "done": [], "caller_role": role}, thread_id
        )
    except GraphRecursionError:
        await update.message.reply_text(
            "The request took too many processing steps. No operation was confirmed; try again."
        )
        return
    except Exception as exc:
        log.exception("Telegram request failed")
        await update.message.reply_text(
            f"Sorry, the request failed ({type(exc).__name__}). Please try again later."
        )
        return

    if "__interrupt__" in result:
        if not PHARMACIST_CHAT_ID:
            await update.message.reply_text(
                "Pharmacist approval is not configured. The order has not been saved."
            )
            return
        interrupt_value = result["__interrupt__"][0].value
        order = interrupt_value["order"]
        pending[thread_id] = chat_id
        details = (
            f"PHARMACIST REVIEW REQUIRED\nCustomer: {order['customer_name']}\n"
            f"Medicine: {order['medicine_name']} x {order['quantity']}\n"
            f"Demo total: Rs {order['total']:.2f}\n"
            f"Prescription required: {order['prescription_required']}\n"
            "Verify the prescription independently where required."
        )
        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("Approve", callback_data=f"yes|{thread_id}"),
                InlineKeyboardButton("Verify Rx + Approve", callback_data=f"verify|{thread_id}"),
            ],
            [InlineKeyboardButton("Decline", callback_data=f"no|{thread_id}")],
        ])
        await context.bot.send_message(
            int(PHARMACIST_CHAT_ID), details, reply_markup=keyboard
        )
        await update.message.reply_text(
            "Your order request was sent for pharmacist review. It is not yet approved or dispensed."
        )
        return

    await update.message.reply_text(
        result.get("reply", "Please contact pharmacy staff for further assistance.")
    )


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not PHARMACIST_CHAT_ID or str(query.from_user.id) != PHARMACIST_CHAT_ID:
        await query.answer("Only the configured pharmacist can review this request.", show_alert=True)
        return
    try:
        answer, thread_id = query.data.split("|", 1)
    except ValueError:
        await query.edit_message_text("Invalid approval request.")
        return

    customer = pending.pop(thread_id, None)
    if customer is None:
        await query.edit_message_text("This request was already handled or has expired.")
        return

    # The pharmacist must explicitly confirm prescription verification for Rx items.
    config = {"configurable": {"thread_id": thread_id}, "recursion_limit": 12}
    try:
        if answer in ("yes", "verify"):
            # The pharmacist explicitly chooses the prescription-verification action.
            # For prescription items, only "verify" allows the demo order to proceed.
            result = await asyncio.to_thread(
                graph.invoke,
                Command(resume={
                    "approved": True,
                    "prescription_verified": answer == "verify",
                }),
                config,
            )
        else:
            result = await asyncio.to_thread(graph.invoke, Command(resume="no"), config)

        await query.edit_message_text(
            query.message.text + (
                "\n\nDecision: Approved / prescription verification confirmed"
                if answer == "verify" else
                "\n\nDecision: Approved (prescription not verified)"
                if answer == "yes" else "\n\nDecision: Declined"
            )
        )
        await context.bot.send_message(
            customer, result.get("reply", "The request has been processed.")
        )
    except Exception as exc:
        log.exception("Approval resume failed")
        await context.bot.send_message(
            customer,
            f"The review could not be completed ({type(exc).__name__}). No success is being reported.",
        )


async def main_async():
    if not BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is missing from .env")
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CallbackQueryHandler(on_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    log.info("Pharmacy Management AI Telegram bot started")
    try:
        await asyncio.Event().wait()
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()


if __name__ == "__main__":
    asyncio.run(main_async())
