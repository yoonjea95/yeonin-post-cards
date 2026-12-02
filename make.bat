@echo off
rem posts\*.json 파일을 이 파일 위로 끌어다 놓으면 카드 PNG(또는 릴스 mp4)를 만들어요.
if "%~1"=="" (echo posts 폴더의 .json 파일을 make.bat 위로 끌어다 놓으세요 & pause & exit /b 1)
python "%~dp0render.py" "%~1" || (pause & exit /b 1)
start "" "%~dp0out\%~n1"
