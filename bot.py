#!/usr/bin/env python3
"""
Claude Telegram Bridge - Access Claude Code from your phone via Telegram.

A Telegram bot that bridges your messages to the Claude Code CLI,
enabling mobile access to your development environment.
"""

from __future__ import annotations

import asyncio
import functools
import logging
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")

try:
    ALLOWED_USER_IDS = [
        int(uid.strip())
        for uid in os.getenv("ALLOWED_USER_IDS", "").split(",")
        if uid.strip()
    ]
except ValueError:
    print("ERROR: ALLOWED_USER_IDS must be comma-separated integers.")
    sys.exit(1)

DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "sonnet")
ALLOWED_MODELS = {"sonnet", "opus", "haiku"}
DEFAULT_WORK_DIR = str(Path(os.getenv("DEFAULT_WORK_DIR", "~")).expanduser().resolve())
MAX_MESSAGE_LENGTH = 4096  # Telegram limit
MAX_HISTORY = 50  # Per-user history cap

try:
    CLAUDE_TIMEOUT = int(os.getenv("CLAUDE_TIMEOUT", "300"))
except ValueError:
    print("ERROR: CLAUDE_TIMEOUT must be an integer.")
    sys.exit(1)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Per-user session state
# ---------------------------------------------------------------------------

user_sessions: dict[int, dict] = {}


def get_session(user_id: int) -> dict:
    """Return (or create) the session dict for a user."""
    if user_id not in user_sessions:
        user_sessions[user_id] = {
            "work_dir": DEFAULT_WORK_DIR,
            "model": DEFAULT_MODEL,
            "history": [],
        }
    return user_sessions[user_id]


# ---------------------------------------------------------------------------
# Auth guard
# ---------------------------------------------------------------------------

def is_authorized(user_id: int) -> bool:
    """Check if a user is allowed to use the bot."""
    if not ALLOWED_USER_IDS:
        logger.warning("ALLOWED_USER_IDS is empty — nobody is authorized!")
        return False
    return user_id in ALLOWED_USER_IDS


def auth_required(func):
    """Decorator that restricts a handler to authorized users."""
    @functools.wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        message = update.message or update.edited_message
        if not update.effective_user or not message:
            logger.debug("Ignoring update with no effective_user or message")
            return
        # Attach resolved message so handlers can use it uniformly
        update._resolved_message = message  # noqa: SLF001
        user_id = update.effective_user.id
        if not is_authorized(user_id):
            logger.warning(f"Unauthorized access attempt by user {user_id}")
            await message.reply_text("You are not authorized to use this bot.")
            return
        return await func(update, context)
    return wrapper


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_message(update: Update):
    """Return the message object, preferring update.message over edited_message."""
    return update.message or update.edited_message


async def send_long_message(update: Update, text: str):
    """Split and send a message that may exceed Telegram's 4096-char limit."""
    message = _get_message(update)
    if not text.strip():
        await message.reply_text("(empty response)")
        return

    chunks: list[str] = []
    while text:
        if len(text) <= MAX_MESSAGE_LENGTH:
            chunks.append(text)
            break
        # Try to split at a newline
        split_at = text.rfind("\n", 0, MAX_MESSAGE_LENGTH)
        if split_at == -1:
            split_at = MAX_MESSAGE_LENGTH
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip("\n")

    for chunk in chunks:
        await message.reply_text(chunk)


async def run_claude(prompt: str, session: dict, files: list[str] | None = None) -> str:
    """Run `claude` CLI and return the output."""
    claude_bin = os.getenv("CLAUDE_BIN", "claude")
    cmd = [claude_bin, "--print", "--model", session["model"]]

    # Append file references if any
    if files:
        for f in files:
            cmd.extend(["--file", f])

    cmd.append(prompt)

    logger.info(f"Running claude (model={session['model']}) in {session['work_dir']}")
    logger.debug(f"Full command: {cmd}")

    try:
        proc = await asyncio.get_running_loop().run_in_executor(
            None,
            lambda: subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=session["work_dir"],
                timeout=CLAUDE_TIMEOUT,
                env={k: v for k, v in os.environ.items() if k != "CLAUDECODE"},
            ),
        )
        output = proc.stdout.strip()
        if proc.returncode != 0 and proc.stderr.strip():
            output += f"\n\nstderr:\n{proc.stderr.strip()}"
        return output or "(no output)"
    except subprocess.TimeoutExpired:
        return f"Timed out after {CLAUDE_TIMEOUT}s. Increase CLAUDE_TIMEOUT if needed."
    except FileNotFoundError:
        return (
            "`claude` CLI not found. Make sure Claude Code is installed and "
            "available in PATH.\n\n"
            "Install: npm install -g @anthropic-ai/claude-code"
        )
    except Exception as e:
        logger.exception("Error running claude CLI")
        return f"Error: {e}"


# ---------------------------------------------------------------------------
# Command handlers
# ---------------------------------------------------------------------------

@auth_required
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send a welcome message."""
    session = get_session(update.effective_user.id)
    await update.message.reply_text(
        "Claude Telegram Bridge\n\n"
        "Send any message and it will be forwarded to Claude Code on your server.\n\n"
        "Commands:\n"
        "/cd <path> - change working directory\n"
        "/model <name> - switch model (sonnet / opus / haiku)\n"
        "/status - show current session info\n"
        "/reset - reset session\n"
        "/help - show this message\n\n"
        f"Working dir: {session['work_dir']}\n"
        f"Model: {session['model']}",
    )


@auth_required
async def cmd_cd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Change working directory."""
    session = get_session(update.effective_user.id)

    if not context.args:
        await update.message.reply_text(
            f"Current: {session['work_dir']}\n\nUsage: /cd <path>",
        )
        return

    new_dir = " ".join(context.args)
    # Expand ~ and resolve relative paths
    resolved = Path(new_dir).expanduser().resolve()

    if not resolved.is_dir():
        await update.message.reply_text(f"Not a directory: {resolved}")
        return

    session["work_dir"] = str(resolved)
    await update.message.reply_text(f"Changed to: {resolved}")


@auth_required
async def cmd_model(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Switch Claude model."""
    session = get_session(update.effective_user.id)

    if not context.args:
        await update.message.reply_text(
            f"Current model: {session['model']}\n\n"
            "Usage: /model <name>\n"
            f"Options: {', '.join(sorted(ALLOWED_MODELS))}",
        )
        return

    model = context.args[0].lower()
    if model not in ALLOWED_MODELS:
        await update.message.reply_text(
            f"Unknown model: {model}\n"
            f"Options: {', '.join(sorted(ALLOWED_MODELS))}",
        )
        return

    session["model"] = model
    await update.message.reply_text(f"Model set to: {model}")


@auth_required
async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show current session status."""
    session = get_session(update.effective_user.id)
    await update.message.reply_text(
        f"Working dir: {session['work_dir']}\n"
        f"Model: {session['model']}\n"
        f"Messages in session: {len(session['history'])}",
    )


@auth_required
async def cmd_reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Reset the session."""
    user_id = update.effective_user.id
    user_sessions.pop(user_id, None)
    session = get_session(user_id)
    await update.message.reply_text(
        "Session reset.\n\n"
        f"Working dir: {session['work_dir']}\n"
        f"Model: {session['model']}",
    )


# ---------------------------------------------------------------------------
# Message handlers
# ---------------------------------------------------------------------------

@auth_required
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Forward a text message to Claude Code."""
    message = _get_message(update)
    session = get_session(update.effective_user.id)
    prompt = message.text

    await message.chat.send_action(ChatAction.TYPING)

    result = await run_claude(prompt, session)
    session["history"].append({"role": "user", "content": prompt})
    session["history"].append({"role": "assistant", "content": result[:500]})

    # Cap history to prevent unbounded growth
    if len(session["history"]) > MAX_HISTORY:
        session["history"] = session["history"][-MAX_HISTORY:]

    await send_long_message(update, result)


@auth_required
async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle file uploads — save to temp and pass to Claude."""
    message = _get_message(update)
    session = get_session(update.effective_user.id)
    doc = message.document

    # Download file to isolated temp directory
    file = await doc.get_file()
    with tempfile.TemporaryDirectory(prefix="claude_telegram_") as tmp_dir:
        # Sanitize filename to prevent path traversal
        safe_name = Path(doc.file_name).name
        local_path = Path(tmp_dir) / safe_name
        await file.download_to_drive(str(local_path))

        caption = message.caption or f"I've attached a file: {safe_name}. Please review it."

        await message.chat.send_action(ChatAction.TYPING)

        result = await run_claude(caption, session, files=[str(local_path)])

    await send_long_message(update, result)


@auth_required
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle photo uploads."""
    message = _get_message(update)
    session = get_session(update.effective_user.id)
    photo = message.photo[-1]  # highest resolution

    file = await photo.get_file()
    with tempfile.TemporaryDirectory(prefix="claude_telegram_") as tmp_dir:
        local_path = Path(tmp_dir) / f"{photo.file_id}.jpg"
        await file.download_to_drive(str(local_path))

        caption = message.caption or "What's in this image?"

        await message.chat.send_action(ChatAction.TYPING)

        result = await run_claude(caption, session, files=[str(local_path)])

    await send_long_message(update, result)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    """Start the bot."""
    if not TELEGRAM_BOT_TOKEN:
        print("ERROR: TELEGRAM_BOT_TOKEN is not set. Check your .env file.")
        return

    if not ALLOWED_USER_IDS:
        print("WARNING: ALLOWED_USER_IDS is empty. No one will be able to use the bot.")
        print("Set your Telegram user ID in .env to get started.")

    logger.info(f"Allowed user IDs: {ALLOWED_USER_IDS}")
    logger.info(f"Default model: {DEFAULT_MODEL}")
    logger.info(f"Default work dir: {DEFAULT_WORK_DIR}")
    logger.info(f"Claude timeout: {CLAUDE_TIMEOUT}s")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_start))
    app.add_handler(CommandHandler("cd", cmd_cd))
    app.add_handler(CommandHandler("model", cmd_model))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("reset", cmd_reset))

    # Messages (new messages)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))

    # Edited messages — also respond so the bot doesn't silently ignore edits
    app.add_handler(MessageHandler(
        filters.UpdateType.EDITED_MESSAGE & filters.TEXT & ~filters.COMMAND,
        handle_text,
    ))

    logger.info("Bot is starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
