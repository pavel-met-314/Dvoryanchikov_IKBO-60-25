@echo off
py -3 -B -X utf8 "%~dp0src\main.py" %*
exit /b %errorlevel%
