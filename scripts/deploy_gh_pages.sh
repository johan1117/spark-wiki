#!/usr/bin/env bash
# 스파크 위키 배포 스크립트
#   1) 빌드 + 검증  2) main 푸시  3) docs/ 를 gh-pages 브랜치로 미러(자동 GitHub Pages 소스)
# 사전 준비: gh 로그인(또는 git 자격증명), origin = https://github.com/johan1117/spark-wiki.git
set -euo pipefail

cd "$(dirname "$0")/.."

echo "[1/4] 빌드"
python3 scripts/build.py

echo "[2/4] 검증"
python3 scripts/validate.py

echo "[3/4] main 커밋·푸시"
git add -A
if ! git diff --cached --quiet; then
  git commit -m "docs: 스파크 위키 콘텐츠·빌드 갱신 ($(date +%Y-%m-%d))"
fi
git push origin main

echo "[4/4] docs/ → gh-pages 브랜치 미러 (GitHub Pages 소스)"
REMOTE="$(git remote get-url origin)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
git clone --quiet --branch gh-pages --single-branch "$REMOTE" "$TMP/gh-pages"
# docs/ 내용을 gh-pages 루트와 동일하게 동기화 (.git 제외)
find "$TMP/gh-pages" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
cp -a docs/. "$TMP/gh-pages/"
(
  cd "$TMP/gh-pages"
  git config user.name "${GIT_AUTHOR_NAME:-johan1117}"
  git config user.email "${GIT_AUTHOR_EMAIL:-johan1117@users.noreply.github.com}"
  git add -A
  if ! git diff --cached --quiet; then
    git commit -m "docs: 빌드 갱신 ($(date +%Y-%m-%d))"
  fi
  git push origin gh-pages
)

echo "✅ 배포 완료 — https://johan1117.github.io/spark-wiki/ (GitHub Pages 빌드에 1~3분 소요)"
