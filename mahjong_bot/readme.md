# 執行
```cmd
python main.py
```

# 執行API後端
```
uvicorn src.main:app --reload
```

# 建立/進入venv，並安裝套件
```cmd
py -m venv venv
.\venv\Scripts\Activate

pip install -r requirements.txt
```
## bash 進入venv
```bash
python3 -m venv venv
source venv/bin/activate
```

# 註解名詞解釋
- 玩家A: 表示當前玩家 (也可表示為第一輪莊家)
- 玩家B: 表示為下家
- 玩家C: 表示為對家
- 玩家D: 表示為上家
- 玩家F: 表示為玩家B~D

# requirements
```
pip freeze > requirements.txt

pip install -r requirements.txt
```

# test檔案
```
python test/test.py

pytest -s test/test_hand.py
```

# Docker
## 啟動
```bash
docker compose up

docker compose up -d
```

### 關閉
```bash
docker compose down
```

## 強制重新建置 image 並啟動
```bash
docker compose up --build
```