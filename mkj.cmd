@echo off
setlocal
where python >nul 2>nul
if %ERRORLEVEL% equ 0 (
    python "%~dp0mkj.py" %*
) else (
    where py >nul 2>nul
    if %ERRORLEVEL% equ 0 (
        py -3 "%~dp0mkj.py" %*
    ) else (
        echo Error: Neither 'python' nor 'py' Python launcher was found in your PATH.
        echo Please install Python 3 and add it to your system PATH.
        exit /b 1
    )
)
endlocal
