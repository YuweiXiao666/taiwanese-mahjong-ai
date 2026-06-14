# 啟動專案
## 環境需求
- Python Version: 3.13以上
- 本專案需建立並啟用 Python 虛擬環境(venv)

## 初始化環境
### 1. 開啟專案資料夾
```cmd
cd code
```

### 2. 建立venv
```cmd
py -m venv venv
```

### 3. 啟動venv
```cmd
.\venv\Scripts\Activate
```

### 4. 安裝套件
```cmd
pip install -r requirements.txt
```

## 執行專案
### 一般專案 (展示用)
```cmd
python run.py -1
```

### 含有bot的專案 (GUI介面可執行動作)
```cmd
python run.py -2
```