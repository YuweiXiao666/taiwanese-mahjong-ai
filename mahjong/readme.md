# 建立/進入venv，並安裝套件
```cmd
py -m venv venv
.\venv\Scripts\Activate

pip install -r requirements.txt
```

# requirements
```
pip freeze > requirements.txt

pip install -r requirements.txt
```


cmd /c ".\venv\Scripts\activate && cd mahjong && uvicorn src.main:app --reload"
cmd /c ".\venv\Scripts\activate && python python_gui/start_window.py"