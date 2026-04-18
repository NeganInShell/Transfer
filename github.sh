#!/bin/bash
# =====================================================
# 📤 Negan Transfer — Push All Code to GitHub
# =====================================================

set -e

GREEN='\033[1;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
CYAN='\033[1;36m'
GRAY='\033[0;90m'
RESET='\033[0m'

REPO_NAME="negan-transfer"
GITHUB_USER="NeganInShell"
BRANCH=$(git branch --show-current 2>/dev/null || echo "main")

echo -e "${CYAN}╔════════════════════════════════════════════╗${RESET}"
echo -e "${CYAN}║  📤 ${REPO_NAME} — Push All Code to GitHub  ║${RESET}"
echo -e "${CYAN}╚════════════════════════════════════════════╝${RESET}"
echo -e "${GRAY}📁 Directory: $(pwd)${RESET}"
echo -e "${GRAY}🌿 Branch: ${BRANCH}${RESET}"

# =====================================================
# ۱. ساخت .gitignore حرفه‌ای
# =====================================================
echo -e "${YELLOW}📝 Creating .gitignore...${RESET}"

cat > .gitignore << 'EOF'
# Python cache
__pycache__/
*.py[cod]
*.pyo
*.pyd
*.so

# Virtual environments
venv/
env/
.venv/
.env

# IDE
.vscode/
.idea/
*.swp
*.swo
*~
.DS_Store

# Logs and databases
*.log
*.db
*.sqlite
*.sqlite3
shared/log/
storage/
*.tar
*.zip

# Build files
*.apk
*.jpg
*.png
*.jpeg
*.gif
*.ico

# Temporary files
temp/
tmp/
*.tmp

# Environment files
.env
.env.local
.env.*.local

# Codex test files
shared/codex-phone-test/
EOF

echo -e "${GREEN}✅ .gitignore created${RESET}"

# =====================================================
# ۲. پاکسازی فایل‌های کش از گیت
# =====================================================
echo -e "${YELLOW}🧹 Cleaning cache files from Git...${RESET}"

# حذف __pycache__ از tracking
git rm -r --cached __pycache__ 2>/dev/null || true
git rm -r --cached server/__pycache__ 2>/dev/null || true
git rm -r --cached server/services/__pycache__ 2>/dev/null || true
git rm -r --cached shared/log 2>/dev/null || true
git rm -r --cached shared/codex-phone-test 2>/dev/null || true
git rm --cached shared/*.jpg 2>/dev/null || true
git rm --cached shared/*.png 2>/dev/null || true
git rm --cached shared/*.apk 2>/dev/null || true
git rm --cached shared/*.tar 2>/dev/null || true
git rm -r --cached storage 2>/dev/null || true

echo -e "${GREEN}✅ Cache files cleaned${RESET}"

# =====================================================
# ۳. Add کردن همه فایل‌های کد
# =====================================================
echo -e "${YELLOW}📦 Adding all code files...${RESET}"

git add -A

# خارج کردن فایل‌های ناخواسته از stage (محض اطمینان)
git reset -- __pycache__ 2>/dev/null || true
git reset -- "*.pyc" 2>/dev/null || true
git reset -- shared/log 2>/dev/null || true
git reset -- "shared/*.jpg" 2>/dev/null || true
git reset -- "shared/*.png" 2>/dev/null || true
git reset -- "shared/*.apk" 2>/dev/null || true
git reset -- storage 2>/dev/null || true

# نمایش فایل‌های staged
STAGED=$(git diff --cached --name-only | head -30)
if [ -n "$STAGED" ]; then
  echo -e "${CYAN}📄 Files to commit:${RESET}"
  echo "$STAGED" | while read -r file; do
    echo -e "${GRAY}   ➕ $file${RESET}"
  done
  
  TOTAL_FILES=$(git diff --cached --name-only | wc -l)
  if [ "$TOTAL_FILES" -gt 30 ]; then
    echo -e "${GRAY}   ... and $((TOTAL_FILES - 30)) more files${RESET}"
  fi
else
  echo -e "${YELLOW}⚠️  No files to commit.${RESET}"
fi

# =====================================================
# ۴. کامیت
# =====================================================
echo -e "${YELLOW}💾 Committing changes...${RESET}"

COMMIT_MSG="📦 Initial commit: Full codebase ($(date '+%Y-%m-%d %H:%M'))"

if git diff --cached --quiet; then
  echo -e "${GREEN}✅ Nothing to commit.${RESET}"
else
  git commit -m "$COMMIT_MSG" --quiet
  COMMIT_HASH=$(git rev-parse --short HEAD)
  echo -e "${GREEN}✅ Committed: ${GRAY}[${COMMIT_HASH}] ${COMMIT_MSG}${RESET}"
fi

# =====================================================
# ۵. تنظیم Remote (HTTPS)
# =====================================================
echo -e "${YELLOW}🔗 Setting up remote...${RESET}"

REMOTE_URL=$(git remote get-url origin 2>/dev/null || echo "")

if [[ "$REMOTE_URL" == git@* ]]; then
  echo -e "${YELLOW}🔄 Switching from SSH to HTTPS...${RESET}"
  git remote set-url origin "https://github.com/${GITHUB_USER}/${REPO_NAME}.git"
  echo -e "${GREEN}✅ Remote set to HTTPS${RESET}"
elif [ -z "$REMOTE_URL" ]; then
  echo -e "${YELLOW}➕ Adding remote...${RESET}"
  git remote add origin "https://github.com/${GITHUB_USER}/${REPO_NAME}.git"
  echo -e "${GREEN}✅ Remote added${RESET}"
else
  echo -e "${GREEN}✅ Remote OK: ${GRAY}${REMOTE_URL}${RESET}"
fi

# =====================================================
# ۶. Push به GitHub
# =====================================================
echo -e "${CYAN}🚀 Pushing to GitHub...${RESET}"
echo -e "${GRAY}   Repository: https://github.com/${GITHUB_USER}/${REPO_NAME}${RESET}"
echo -e "${GRAY}   Branch: ${BRANCH}${RESET}"
echo ""

# ذخیره credential برای دفعات بعد
git config --global credential.helper store

if git push -u origin "$BRANCH" 2>&1 | tee /tmp/push_output.log; then
  echo ""
  echo -e "${GREEN}╔════════════════════════════════════════════╗${RESET}"
  echo -e "${GREEN}║  ✅ SUCCESS — All code pushed to GitHub!   ║${RESET}"
  echo -e "${GREEN}╚════════════════════════════════════════════╝${RESET}"
  echo ""
  echo -e "${CYAN}📊 Summary:${RESET}"
  echo -e "${GRAY}   Repository: ${GREEN}https://github.com/${GITHUB_USER}/${REPO_NAME}${RESET}"
  echo -e "${GRAY}   Branch:     ${BRANCH}${RESET}"
  echo -e "${GRAY}   Commit:     ${COMMIT_HASH:-N/A}${RESET}"
  echo -e "${GRAY}   Files:      $(git ls-files | wc -l) tracked${RESET}"
  echo ""
  echo -e "${CYAN}🔗 View online: ${BLUE}https://github.com/${GITHUB_USER}/${REPO_NAME}${RESET}"
else
  echo ""
  echo -e "${RED}╔════════════════════════════════════════════╗${RESET}"
  echo -e "${RED}║  ❌ Push FAILED                            ║${RESET}"
  echo -e "${RED}╚════════════════════════════════════════════╝${RESET}"
  echo ""
  
  if grep -q "Authentication failed" /tmp/push_output.log; then
    echo -e "${YELLOW}🔐 Authentication failed. Try manual push:${RESET}"
    echo -e "${GRAY}   git push -u origin ${BRANCH}${RESET}"
    echo -e "${YELLOW}   Username: ${GITHUB_USER}${RESET}"
    echo -e "${YELLOW}   Password: [GitHub Token]${RESET}"
  elif grep -q "repository not found" /tmp/push_output.log; then
    echo -e "${YELLOW}📁 Repository doesn't exist. Create it first:${RESET}"
    echo -e "${GRAY}   https://github.com/new${RESET}"
    echo -e "${YELLOW}   Name: ${REPO_NAME}${RESET}"
  else
    echo -e "${YELLOW}🔧 Check connection and try again.${RESET}"
  fi
fi

rm -f /tmp/push_output.log

echo ""
echo -e "${GREEN}🎉 Script completed!${RESET}"
