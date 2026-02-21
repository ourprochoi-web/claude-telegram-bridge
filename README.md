# Claude Telegram Bridge

Access [Claude Code](https://docs.anthropic.com/en/docs/claude-code) from your phone via Telegram.

Telegram을 통해 모바일에서 [Claude Code](https://docs.anthropic.com/en/docs/claude-code)를 사용할 수 있는 브릿지 봇입니다.

```
Telegram (phone) → Bot (Python) → Claude CLI (--print) → Response
텔레그램 (폰)    → 봇 (Python)  → Claude CLI (--print) → 응답
```

---

## Features / 기능

- **Text messages** → forwarded to Claude Code CLI / 텍스트 메시지를 Claude Code로 전달
- **File uploads** → passed to Claude via `--file` / 파일 업로드 후 Claude에 전달
- **Photo uploads** → image analysis via Claude / 사진 분석
- `/cd` — change working directory / 작업 디렉토리 변경
- `/model` — switch models (sonnet / opus / haiku) / 모델 전환
- **User allowlist** — only authorized users can access / 허용된 사용자만 접근 가능
- **Configurable timeout** — for long-running tasks / 타임아웃 설정 가능
- **Auto-split** — long responses split across messages / 긴 응답 자동 분할

## Setup Guide / 설정 가이드

Follow these steps to connect Claude Code and Telegram.
아래 단계를 따라 Claude Code와 Telegram을 연결하세요.

---

### Step 1: Install Claude Code / Claude Code 설치

Claude Code is an AI-powered CLI tool by Anthropic. You need Node.js 18+ to install it.
Claude Code는 Anthropic의 AI CLI 도구입니다. 설치하려면 Node.js 18+가 필요합니다.

```bash
# Install Claude Code globally / Claude Code 전역 설치
npm install -g @anthropic-ai/claude-code
```

After installation, run `claude` once to authenticate:
설치 후 `claude`를 한번 실행해서 인증하세요:

```bash
claude
```

This opens a browser for Anthropic login. Once authenticated, Claude Code is ready.
브라우저가 열리고 Anthropic 로그인을 진행합니다. 인증이 완료되면 Claude Code를 사용할 수 있습니다.

**Verify it works / 동작 확인:**

```bash
claude --print "Hello, world!"
# Should print a response from Claude / Claude의 응답이 출력되어야 합니다
```

> If you see a response, Claude Code is working. This is the exact command the bot uses internally.
> 응답이 보이면 Claude Code가 정상 동작하는 것입니다. 봇은 내부적으로 이 명령어를 사용합니다.

---

### Step 2: Create a Telegram Bot / 텔레그램 봇 생성

1. Open Telegram and search for **@BotFather** (or visit [t.me/BotFather](https://t.me/BotFather)).
   텔레그램에서 **@BotFather**를 검색하세요.

2. Send `/newbot` to BotFather.
   BotFather에게 `/newbot`을 보내세요.

3. Choose a **display name** (e.g., "My Claude Bridge").
   **표시 이름**을 정하세요 (예: "My Claude Bridge").

4. Choose a **username** ending in `bot` (e.g., `my_claude_bridge_bot`).
   `bot`으로 끝나는 **유저네임**을 정하세요 (예: `my_claude_bridge_bot`).

5. BotFather will reply with a **token** like `123456:ABC-DEF...`. **Copy this token** — you'll need it.
   BotFather가 `123456:ABC-DEF...` 형태의 **토큰**을 보내줍니다. **이 토큰을 복사**하세요.

> **Optional / 선택사항:** Send `/setdescription` to BotFather to add a description.
> BotFather에게 `/setdescription`을 보내 봇 설명을 추가할 수 있습니다.

---

### Step 3: Get Your Telegram User ID / 텔레그램 유저 ID 확인

The bot only responds to authorized user IDs. You need to find yours.
봇은 허가된 유저 ID에만 응답합니다. 본인의 ID를 확인해야 합니다.

1. Open Telegram and search for **@userinfobot** (or visit [t.me/userinfobot](https://t.me/userinfobot)).
   텔레그램에서 **@userinfobot**을 검색하세요.

2. Send any message to it.
   아무 메시지나 보내세요.

3. It will reply with your **user ID** (a number like `123456789`). **Copy this number.**
   **유저 ID** (숫자)를 알려줍니다. **이 숫자를 복사**하세요.

> To allow multiple users, separate IDs with commas: `123456789,987654321`
> 여러 사용자를 허용하려면 쉼표로 구분하세요: `123456789,987654321`

---

### Step 4: Clone & Install / 클론 및 설치

```bash
git clone https://github.com/YOUR_USERNAME/claude-telegram-bridge.git
cd claude-telegram-bridge

# Create virtual environment / 가상 환경 생성
python3 -m venv .venv
source .venv/bin/activate    # macOS/Linux
# .venv\Scripts\activate     # Windows

# Install dependencies / 의존성 설치
pip install -r requirements.txt
```

---

### Step 5: Configure .env / 환경 변수 설정

```bash
cp .env.example .env
```

Open `.env` in your editor and fill in the values:
`.env` 파일을 열어 값을 입력하세요:

```env
# Paste your BotFather token here / BotFather 토큰을 여기에 붙여넣기
TELEGRAM_BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11

# Paste your user ID here / 유저 ID를 여기에 붙여넣기
ALLOWED_USER_IDS=123456789

# Model: sonnet (default), opus, haiku
DEFAULT_MODEL=sonnet

# Working directory for Claude Code / Claude Code 작업 디렉토리
# This directory MUST exist! / 이 디렉토리는 반드시 존재해야 합니다!
DEFAULT_WORK_DIR=~

# Timeout in seconds / 타임아웃 (초)
CLAUDE_TIMEOUT=300

# Path to claude CLI binary / claude CLI 경로
# Run "which claude" to find the path / "which claude"로 경로 확인
CLAUDE_BIN=claude
```

| Variable | Required | Description / 설명 |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | **Yes** | Bot token from @BotFather / @BotFather에서 받은 봇 토큰 |
| `ALLOWED_USER_IDS` | **Yes** | Comma-separated Telegram user IDs / 쉼표로 구분된 텔레그램 유저 ID |
| `DEFAULT_MODEL` | No | `sonnet` (default), `opus`, or `haiku` / 기본 모델 |
| `DEFAULT_WORK_DIR` | No | Default directory for Claude. **Must exist!** / 기본 작업 디렉토리. **존재해야 함!** (default: `~`) |
| `CLAUDE_TIMEOUT` | No | Max wait seconds / 최대 응답 대기 시간 (default: `300`) |
| `CLAUDE_BIN` | No | Full path to `claude` binary if not in PATH / `claude` 전체 경로 (default: `claude`). Find with `which claude` |

> **Important / 중요:**
> - `DEFAULT_WORK_DIR` must point to an existing directory. If the directory doesn't exist, you'll get a misleading "claude CLI not found" error.
> - `DEFAULT_WORK_DIR`은 실제 존재하는 디렉토리여야 합니다. 없으면 "claude CLI not found" 에러가 발생합니다.
> - If `claude` is installed but the bot can't find it, run `which claude` in your terminal and set `CLAUDE_BIN` to the full path.
> - `claude`가 설치되어 있는데도 봇이 못 찾으면 터미널에서 `which claude`를 실행해 `CLAUDE_BIN`에 전체 경로를 설정하세요.

---

### Step 6: Run the Bot / 봇 실행

```bash
python bot.py
```

You should see:
다음과 같이 표시되면 성공입니다:

```
2024-01-01 12:00:00 - bot - INFO - Bot is starting...
```

Now open Telegram, find your bot by its username, and send `/start`.
텔레그램에서 봇 유저네임으로 검색한 후 `/start`를 보내세요.

**Test it / 테스트:**

```
You:  What is 2 + 2?
Bot:  2 + 2 = 4
```

If you get a response, everything is connected!
응답이 오면 모든 연결이 완료된 것입니다!

---

### Troubleshooting / 문제 해결

| Problem / 문제 | Solution / 해결 |
|---|---|
| `TELEGRAM_BOT_TOKEN is not set` | Check your `.env` file has the token / `.env`에 토큰이 있는지 확인 |
| `ALLOWED_USER_IDS is empty` | Add your user ID to `.env` / `.env`에 유저 ID 추가 |
| `You are not authorized` | Your Telegram ID is not in `ALLOWED_USER_IDS` / 유저 ID가 허용 목록에 없음 |
| `claude CLI not found` | **Three possible causes / 세 가지 원인:** |
| | 1. Claude Code not installed → `npm install -g @anthropic-ai/claude-code` / Claude Code 미설치 |
| | 2. `claude` not in PATH → Run `which claude`, set `CLAUDE_BIN` in `.env` / PATH에 없음 → `which claude`로 경로 확인 후 `CLAUDE_BIN` 설정 |
| | 3. `DEFAULT_WORK_DIR` doesn't exist → Create the directory or change to `~` / 작업 디렉토리 미존재 → 디렉토리 생성 또는 `~`로 변경 |
| `Nested sessions` error | Running inside Claude Code session → Run `bot.py` in a separate terminal / Claude Code 세션 안에서 실행 중 → 별도 터미널에서 실행 |
| `Timed out after 300s` | Increase `CLAUDE_TIMEOUT` in `.env` or simplify your prompt / 타임아웃 늘리거나 프롬프트 간소화 |
| Bot doesn't respond at all / 봇 무응답 | Check bot is running (`python bot.py`) and token is correct / 봇 실행 중인지, 토큰이 맞는지 확인 |

## Bot Commands / 봇 명령어

| Command / 명령어 | Description / 설명 |
|---|---|
| `/start`, `/help` | Show help / 도움말 표시 |
| `/cd <path>` | Change working directory / 작업 디렉토리 변경 |
| `/model <name>` | Switch model (sonnet/opus/haiku) / 모델 전환 |
| `/status` | Show current session info / 현재 세션 정보 |
| `/reset` | Reset session state / 세션 초기화 |

## Run as a Service / 서비스로 실행

### Linux (systemd)

```bash
sudo cp claude-telegram-bridge@.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now claude-telegram-bridge@$USER
```

> Edit the service file if your install path differs from `/opt/claude-telegram-bridge`.
> 설치 경로가 다르면 서비스 파일을 수정하세요.

### macOS (launchd)

```bash
# Edit the plist to set your paths / 경로를 수정하세요
cp com.claude-telegram-bridge.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.claude-telegram-bridge.plist
```

## Security / 보안

- **Always set `ALLOWED_USER_IDS`** — without it, nobody can use the bot (fail-closed).
  `ALLOWED_USER_IDS`를 반드시 설정하세요. 비어있으면 아무도 접근할 수 없습니다.
- The bot executes Claude Code with your user's permissions. Only share access with people you trust.
  봇은 서버 사용자 권한으로 Claude Code를 실행합니다. 신뢰할 수 있는 사람에게만 접근을 허용하세요.
- Bot tokens should be kept secret. If compromised, revoke via @BotFather.
  봇 토큰은 비밀로 유지하세요. 유출 시 @BotFather에서 폐기하세요.
- `.env` is git-ignored and never committed.
  `.env` 파일은 git에 포함되지 않습니다.

## Roadmap / 로드맵

- [ ] Conversation mode (maintain context) / 대화 모드 (컨텍스트 유지)
- [ ] Streaming responses / 스트리밍 응답
- [ ] Docker support / Docker 지원
- [ ] Webhook mode / 웹훅 모드
- [ ] Voice message transcription / 음성 메시지 변환
- [ ] Inline keyboard for quick actions / 인라인 키보드

## Contributing / 기여

Contributions are welcome! Please open an issue first to discuss changes.
기여를 환영합니다! 변경 사항은 먼저 이슈를 열어 논의해주세요.

## License / 라이선스

[MIT](LICENSE)
