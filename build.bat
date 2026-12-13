@echo off
REM Dong goi ung dung thanh dist\QuanLyCongViec.exe (chay tren Windows)
chcp 65001 >nul
python -m pip install -r requirements.txt || goto :err
python -m PyInstaller --noconfirm --onefile --windowed --name QuanLyCongViec --hidden-import babel.numbers main.py || goto :err
REM Chep du lieu mau canh file .exe (du lieu phai ghi duoc nen khong dong cung ben trong .exe)
xcopy /E /I /Y data dist\data >nul
echo.
echo Xong! File chay: dist\QuanLyCongViec.exe  (thu muc dist\data chua du lieu mau)
pause
exit /b 0
:err
echo Dong goi that bai.
pause
exit /b 1
