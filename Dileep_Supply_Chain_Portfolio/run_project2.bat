@echo off
call .venv\Scripts\activate.bat
streamlit run app_operations.py --server.port 8502
