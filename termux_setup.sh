#!/data/data/com.termux/files/usr/bin/bash
# ═══════════════════════════════════════════════════════════════
#  Resume Job Alert Bot — Termux (Android) Setup
#  Run this inside Termux on your Android phone
# ═══════════════════════════════════════════════════════════════
set -e

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Resume Job Alert Bot — Android / Termux"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# ── 1. System packages ──────────────────────────────────────────
echo "→ Updating packages..."
pkg update -y -q
pkg install -y python git cronie termux-api 2>/dev/null || true
echo "✔ System packages ready."

# ── 2. Clone / update repo ─────────────────────────────────────
APP_DIR="$HOME/job-alerts"
if [ -d "$APP_DIR/.git" ]; then
    echo "→ Updating existing repo..."
    cd "$APP_DIR"
    git pull origin claude/resume-job-alerts-s21zja
else
    echo "→ Cloning repo..."
    git clone -b claude/resume-job-alerts-s21zja \
        https://github.com/abhishekgoel2012-lgtm/Ai-data.git "$APP_DIR"
    cd "$APP_DIR"
fi
echo "✔ Repo ready at $APP_DIR"

# ── 3. Python dependencies ─────────────────────────────────────
echo "→ Installing Python dependencies..."
pip install --upgrade pip -q
# pdfplumber needs poppler; docx needs lxml
pkg install -y poppler libxml2 libxslt 2>/dev/null || true
pip install -r requirements.txt -q
echo "✔ Python dependencies installed."

# ── 4. .env setup ──────────────────────────────────────────────
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  ACTION REQUIRED: Edit your .env file"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  Run:  nano $APP_DIR/.env"
    echo "  Fill in your API keys, then run this"
    echo "  script again to complete setup."
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    exit 0
fi

# ── 5. Resume file ─────────────────────────────────────────────
mkdir -p resume
if [ ! -f resume/resume.pdf ] && [ ! -f resume/resume.docx ] && [ ! -f resume/resume.txt ]; then
    echo ""
    echo "⚠  No resume found in $APP_DIR/resume/"
    echo "   Copy your resume there, e.g.:"
    echo "   cp /sdcard/Download/MyResume.pdf $APP_DIR/resume/resume.pdf"
    echo ""
fi

# ── 6. Cron job (every 22 hours) ───────────────────────────────
echo "→ Setting up cron job (every 22 hours)..."

# cronie needs to be started
if ! pgrep crond > /dev/null 2>&1; then
    crond
fi

PYTHON_BIN=$(which python3 || which python)
CRON_LINE="0 */22 * * * cd $APP_DIR && $PYTHON_BIN main.py --run-once >> $APP_DIR/logs/cron.log 2>&1"
DIGEST_LINE="0 8 * * * cd $APP_DIR && $PYTHON_BIN main.py --digest >> $APP_DIR/logs/cron.log 2>&1"

# Remove old entries for this app, add fresh ones
(crontab -l 2>/dev/null | grep -v "job-alerts\|$APP_DIR" ; \
 echo "# Resume Job Alert Bot"; \
 echo "$CRON_LINE"; \
 echo "$DIGEST_LINE") | crontab -

echo "✔ Cron job installed:"
echo "   • Job search: every 22 hours"
echo "   • Daily digest: 8:00 AM daily"

# ── 7. Auto-start crond on Termux launch ───────────────────────
BASHRC="$HOME/.bashrc"
if ! grep -q "crond" "$BASHRC" 2>/dev/null; then
    echo "" >> "$BASHRC"
    echo "# Auto-start cron daemon for job alerts" >> "$BASHRC"
    echo "pgrep crond > /dev/null 2>&1 || crond" >> "$BASHRC"
    echo "✔ crond auto-start added to .bashrc"
fi

# ── 8. Termux notification permission ──────────────────────────
echo "→ Requesting notification permission..."
termux-notification-channel --id job-alerts --name "Job Alerts" 2>/dev/null || true

# ── 9. Test run ─────────────────────────────────────────────────
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Running first test (--run-once)..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
$PYTHON_BIN main.py --run-once

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ✅ Setup complete!"
echo ""
echo "  App dir : $APP_DIR"
echo "  Logs    : $APP_DIR/logs/cron.log"
echo "  DB      : $APP_DIR/data/jobs.db"
echo ""
echo "  Commands:"
echo "    python main.py --run-once   # run manually"
echo "    python main.py --stats      # view stats"
echo "    python main.py --digest     # send digest now"
echo "    crontab -l                  # view schedule"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
