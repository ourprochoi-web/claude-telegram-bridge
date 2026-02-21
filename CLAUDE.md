# Claude Telegram Bridge - Project Guide

## Overview / 개요

Telegram bot that bridges messages to the Claude Code CLI, enabling mobile access to a dev environment.
Telegram 메시지를 Claude Code CLI로 전달하여 모바일에서 개발 환경에 접근할 수 있게 해주는 봇.

## Tech Stack / 기술 스택

- **Language**: Python 3.9+
- **Bot Framework**: python-telegram-bot 21+
- **CLI**: Claude Code (`claude --print`)
- **Config**: python-dotenv (.env)

## Project Structure / 프로젝트 구조

```
claude-telegram-bridge/
├── bot.py                          # Main bot logic (단일 파일 구조)
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variable template
├── .env                            # Local config (git-ignored)
├── .gitignore                      # Git ignore rules
├── LICENSE                         # MIT License
├── README.md                       # Documentation
├── claude-telegram-bridge@.service # systemd service (Linux)
└── com.claude-telegram-bridge.plist # launchd plist (macOS)
```

## Architecture / 아키텍처

```
Telegram App (phone) → Bot (Python on server) → Claude CLI (--print) → Response back
```

- Single-file bot (`bot.py`) — no framework overhead
- Per-user sessions with work_dir, model, history
- Auth via `ALLOWED_USER_IDS` allowlist (fail-closed)
- File uploads saved to isolated temp dirs, cleaned up automatically

## Key Design Decisions / 주요 설계 결정

- **`--print` mode**: Stateless CLI calls. No persistent Claude session.
- **Fail-closed auth**: Empty `ALLOWED_USER_IDS` = nobody gets in.
- **Model allowlist**: Only `sonnet`, `opus`, `haiku` accepted.
- **Path traversal protection**: `Path(filename).name` strips directory components.
- **History cap**: 50 messages max per user to prevent memory leaks.

## Development / 개발

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # fill in your tokens
python bot.py
```

## Conventions / 코드 규칙

- `from __future__ import annotations` for Python 3.9 compat
- `functools.wraps` on all decorators
- `asyncio.get_running_loop()` (not deprecated `get_event_loop()`)
- `tempfile.TemporaryDirectory` for file isolation
- No `parse_mode=MARKDOWN` with user-derived content (avoids render bugs)
- Env parsing errors fail fast with clear messages

## Security Notes / 보안 참고

- `.env` is git-ignored — never commit tokens
- Bot runs `claude` CLI with the host user's permissions
- Only allow trusted Telegram user IDs
- File uploads are sandboxed in per-request temp directories
