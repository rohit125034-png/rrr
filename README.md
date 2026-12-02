# Telegram Quiz Importer Pro

Imports authorized Telegram channel history and new/edited messages into a Supabase staging table.

## Features

- Multiple configured channels
- Historical import and live monitoring
- Native Telegram Poll extraction (question/options/solution/correct flag when exposed by Telegram)
- Text MCQ extraction (four options; optional answer/explanation)
- Duplicate protection by `(source_channel_id, source_message_id)`
- Safe enrichment of missing answer/explanation on re-import
- No automatic voting in Telegram polls
- Listens for Telegram poll-result updates and enriches an existing row when Telegram explicitly marks the correct option
- Review status for imported questions

## Important Telegram Poll limitation

Telegram's API exposes the `correct` flag in poll results after a vote/update that reveals correctness. A historic poll message may not include the correct answer. This importer never casts votes automatically. If the API does not expose the answer to the logged-in account, `correct_answer` remains NULL and the row remains `pending`. If a later Telegram poll-result update contains a `correct` flag, the importer maps it back to the saved option and enriches that row. This still does not vote automatically.

Only import content you are authorized to access and reuse.

## 1. Create Supabase table

1. Open Supabase Dashboard -> SQL Editor.
2. Paste and run `sql/schema.sql`.
3. Keep this table as an import/review staging table initially.

## 2. Create Telegram API credentials

1. Open https://my.telegram.org
2. Sign in with the Telegram account that is a member of the source channels.
3. Open API development tools.
4. Copy `api_id` and `api_hash`.

Do not share these credentials or the generated session file.

## 3. Configure environment

```bash
cp .env.example .env
nano .env
```

Set:
- `TG_API_ID`
- `TG_API_HASH`
- `TG_PHONE`
- `TG_CHANNELS` as comma-separated channel usernames/IDs
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`

The service-role key is a server secret. Never place it in Flutter, a browser, GitHub, or a public repository.

`HISTORY_LIMIT=0` scans all available history. Use a positive number to limit the initial scan.

## 4. Install and first login on VPS

Recommended: Ubuntu 22.04/24.04, Python 3.11 or 3.12.

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git
mkdir -p ~/telegram_quiz_importer
cd ~/telegram_quiz_importer
```

Upload/extract the project here, then:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
nano .env
mkdir -p logs
python -m app.main
```

On first run, enter Telegram login code in the SSH terminal. If prompted, enter your Telegram 2-step verification password. This creates `telegram_quiz_session.session`.

After login, stop with Ctrl+C. Back up the session securely. Never upload it to GitHub.

## 5. Run as a systemd service

Replace `YOUR_LINUX_USER` with your VPS username.

Create:

```bash
sudo nano /etc/systemd/system/telegram-quiz-importer.service
```

Paste:

```ini
[Unit]
Description=Telegram Quiz Importer
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=YOUR_LINUX_USER
WorkingDirectory=/home/YOUR_LINUX_USER/telegram_quiz_importer
EnvironmentFile=/home/YOUR_LINUX_USER/telegram_quiz_importer/.env
ExecStart=/home/YOUR_LINUX_USER/telegram_quiz_importer/.venv/bin/python -m app.main
Restart=always
RestartSec=10
UMask=0077

[Install]
WantedBy=multi-user.target
```

Then:

```bash
sudo systemctl daemon-reload
sudo systemctl enable telegram-quiz-importer
sudo systemctl start telegram-quiz-importer
sudo systemctl status telegram-quiz-importer
```

Logs:

```bash
sudo journalctl -u telegram-quiz-importer -f
```

## 6. Verify in Supabase

Open Table Editor -> `telegram_imported_quizzes`.

Check:
- `question_type` is `text` or `native_poll`
- `correct_answer` is A/B/C/D or NULL
- `review_status` is `pending` or `needs_review`
- `source_channel_name` and `source_message_id` are populated

## 7. Add channels

Edit `.env`:

```env
TG_CHANNELS=@channel_one,@channel_two,@channel_three
```

Restart:

```bash
sudo systemctl restart telegram-quiz-importer
```

The Telegram account must be able to access each configured channel. Private channels require the account to be a member.

## Operational notes

- The first history scan can take time. Telegram may enforce FloodWait delays; do not try to bypass them.
- A restart repeats the history scan (unless HISTORY_LIMIT is used), but unique source keys prevent duplicate rows.
- The importer handles new messages and edits. It does not automatically vote in polls.
- Text parsing is intentionally conservative and currently expects exactly four options.
- Before publishing to your Haryana A+ app, review content rights, answer accuracy, formatting, and language.
- Keep `.env` and `telegram_quiz_session.session` private. Use a restricted Linux account and secure VPS backups.


## Deploy on Render (Background Worker)

This project includes `render.yaml` for Render Blueprint deployment. It runs as a **Background Worker**, not a Web Service, because it listens continuously for Telegram updates. The blueprint uses Render's `starter` worker plan; check current Render pricing before deploying.

### 1. Generate a Telegram session string on your own computer

Render workers do not provide a reliable interactive terminal for Telegram OTP/2FA login. Generate the session locally first:

```bash
# In the project folder, install dependencies
pip install -r requirements.txt
python generate_session.py
```

Enter your Telegram API ID, API Hash and phone number. Complete the Telegram login code and 2FA prompt. Copy the long session string printed at the end. **Treat it like your Telegram password. Never commit it to GitHub or share it.**

### 2. Push the project to GitHub

Upload the complete project folder, including `render.yaml` and `generate_session.py`. Do not upload `.env`, Telegram `.session` files, or secrets. The included `.gitignore` excludes these.

### 3. Create the Render worker

1. Sign in to Render and choose **New + -> Blueprint**.
2. Connect the GitHub repository containing this project.
3. Render detects `render.yaml`; review and create the Background Worker.
4. Open the worker's **Environment** page and set these values:

| Variable | Value |
|---|---|
| `TG_API_ID` | Telegram API ID (digits) |
| `TG_API_HASH` | Telegram API Hash |
| `TG_SESSION_STRING` | Session string generated in step 1 |
| `TG_CHANNELS` | Comma-separated channels, e.g. `@hssc_studygroup,@channel2` |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service-role key |
| `HISTORY_LIMIT` | `0` to scan all accessible history |
| `LOG_LEVEL` | `INFO` |

`TG_PHONE` is not needed when `TG_SESSION_STRING` is set. Keep the Supabase service-role key only in Render environment variables—never in Flutter, client-side code, or GitHub.

### 4. Deploy and verify

Click **Manual Deploy -> Deploy latest commit** if it did not deploy automatically. Open **Logs** and look for:

- `Telegram session connected`
- `Authorized channel resolved` for each channel
- `History scan complete`
- `Live monitoring is active`

Then verify imported rows in Supabase Table Editor -> `telegram_imported_quizzes`.

### Render operational notes

- A Background Worker is required; do not choose a Web Service.
- The blueprint uses the `starter` plan. Confirm Render's current worker availability and pricing in your account before creating it.
- Render workers may restart or redeploy. The importer reconnects and re-scans history; the unique channel/message key prevents duplicate rows.
- `HISTORY_LIMIT=0` means all history visible to the Telegram account. For a first test, set a small value such as `100`, confirm the results, then change it to `0`.
- Only configure channels that the logged-in Telegram account is authorized to access.
- If Telegram reports an expired/invalid session, run `python generate_session.py` again locally and replace `TG_SESSION_STRING` in Render.
- Do not enable multiple worker instances for the same Telegram session. Keep one worker instance to avoid session conflicts.

