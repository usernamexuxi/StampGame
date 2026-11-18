@echo off
rem 다른 PC 에 줄 실행 파일 하나를 만든다: dist\StampGame.exe (Python 이 없는 PC 에서도 이 파일 하나면 된다)
rem 처음 한 번: py -3.13 -m venv .venv  그리고  .venv\Scripts\python.exe -m pip install -r requirements-dev.txt
cd /d "%~dp0"
".venv\Scripts\python.exe" -m unittest discover -s tests -t . || goto :failed
".venv\Scripts\pyinstaller.exe" --noconfirm --clean --onefile --windowed --name StampGame main.py || goto :failed
echo.
echo 완료: dist\StampGame.exe  (이 파일 하나만 넘기면 됩니다)
exit /b 0
:failed
echo.
echo 실패했습니다. 위 메시지를 확인해 주세요.
exit /b 1
