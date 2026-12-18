@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "name=%~1"
set "first=%~2"
set "last=%~3"
if not defined name (
    set "name=specification"
    set "first=559"
    set "last=559"
)
if not defined first goto usage
if not defined last goto usage
if not "%~4"=="" goto usage
py -B src\assembler.py "tests\%name%.csv" "%name%.bin" --test
if errorlevel 1 goto failed
py -B src\interpreter.py "%name%.bin" "%name%_dump.csv" "%first%" "%last%"
if errorlevel 1 goto failed
type "%name%_dump.csv"
popd
exit /b 0

:usage
echo Usage: run.bat [test_name first_address last_address] 1>&2
:failed
popd
exit /b 1
