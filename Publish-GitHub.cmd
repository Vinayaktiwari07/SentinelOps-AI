@echo off
setlocal
cd /d "%~dp0"
where gh || goto fail
gh auth status || gh auth login --web || goto fail
if exist .git goto fail
git init -b main || goto fail
git add -- .github .gitignore .dockerignore .env.example *.py *.cmd *.md Dockerfile compose.yaml docs frontend requirements.txt || goto fail
git -c user.name="SentinelOps" -c user.email="sentinelops@localhost" commit -m "SentinelOps incident sandbox" || goto fail
gh repo create SentinelOps-AI --private --source=. --remote=origin --push || goto fail
exit /b 0
:fail
echo Publish stopped. Check Git and GitHub CLI, authentication, and existing repositories.
pause
