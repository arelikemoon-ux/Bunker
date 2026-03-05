@echo off
echo ========================================
echo   INSTALANDO DEPENDENCIAS (Solo 1 vez)
echo ========================================
pip install -r requirements.txt
echo.
echo ========================================
echo   INICIANDO BÚNKER v7.4...
echo ========================================
streamlit run app.py
pause