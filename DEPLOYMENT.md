# Index-TTS Web应用部署指南

## 快速开始

### 1. 使用启动脚本（推荐）
```bash
# 克隆或下载项目后
cd index-tts-webapp
python startup.py
```

启动脚本会自动：
- 检查Python版本
- 安装依赖包
- 检查目录结构
- 启动Web服务

### 2. 手动安装

#### 环境要求
- Python 3.8+
- 建议使用虚拟环境

#### 步骤

```bash
# 1. 创建虚拟环境（推荐）
python -m venv venv

# 2. 激活虚拟环境
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\\Scripts\\activate

# 3. 安装依赖
cd backend
pip install -r requirements.txt

# 4. 启动服务
python app.py
```

## 配置Index-TTS

### 安装Index-TTS
```bash
# 安装Index-TTS包
pip install index-tts

# 或从源码安装
git clone https://github.com/index-tts/index-tts.git
cd index-tts
pip install -e .
```

### 下载模型文件
根据Index-TTS官方文档下载相应的模型文件到 `models/` 目录。

### 修改TTS服务配置
编辑 `backend/tts_service.py` 中的模型加载代码：

```python
def load_model(self):
    try:
        from index_tts import IndexTTS
        self.model = IndexTTS.load_model(
            model_path="path/to/your/model",
            device=self.device
        )
        self.model_loaded = True
    except Exception as e:
        print(f"Failed to load Index-TTS model: {e}")
```

## 生产环境部署

### 使用Gunicorn
```bash
pip install gunicorn
cd backend
gunicorn app:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
```

### 使用Docker

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY . .

RUN pip install -r backend/requirements.txt
EXPOSE 8000

CMD ["python", "backend/app.py"]
```

```bash
docker build -t index-tts-webapp .
docker run -p 8000:8000 index-tts-webapp
```

### 使用Nginx反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # 支持大文件上传
        client_max_body_size 100M;
        proxy_request_buffering off;
    }
}
```

## 配置选项

### 环境变量
创建 `.env` 文件：

```bash
# 服务配置
HOST=0.0.0.0
PORT=8000
DEBUG=False

# 文件存储
UPLOAD_MAX_SIZE=50MB
AUDIO_FORMATS=wav,mp3,flac
OUTPUT_RETENTION_HOURS=24

# TTS配置
MODEL_PATH=/path/to/model
DEVICE=cuda
BATCH_SIZE=1
SAMPLE_RATE=22050
```

### 修改配置
在 `backend/app.py` 中根据需要调整：

```python
# 文件大小限制
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

# 支持的音频格式
ALLOWED_AUDIO_FORMATS = {'.wav', '.mp3', '.flac'}

# 输出文件保留时间
OUTPUT_RETENTION_HOURS = 24
```

## 性能优化

### GPU加速
- 确保安装CUDA版本的PyTorch
- 在 `tts_service.py` 中启用GPU模式

### 缓存策略
- 实现音频文件缓存
- 使用Redis缓存合成结果

### 并发处理
- 使用多进程处理多个合成请求
- 实现队列系统处理高负载

## 监控和日志

### 健康检查
```bash
curl http://localhost:8000/api/health
```

### 日志配置
添加到 `backend/app.py`：

```python
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
```

## 故障排除

### 常见问题

1. **模型加载失败**
   - 检查模型文件路径
   - 确认模型格式正确
   - 检查内存是否充足

2. **音频上传失败**
   - 检查文件格式支持
   - 确认文件大小限制
   - 检查磁盘空间

3. **合成结果异常**
   - 检查输入文本编码
   - 确认参考音频质量
   - 查看服务器日志

### 调试模式
启动时添加调试参数：
```bash
DEBUG=True python backend/app.py
```

## 安全考虑

- 限制上传文件大小和格式
- 实现用户身份验证（生产环境）
- 定期清理临时文件
- 使用HTTPS（生产环境）
- 限制API访问频率