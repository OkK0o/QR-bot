# 量化研究 Agent
FROM python:3.11-slim

WORKDIR /app

# 安装依赖
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

# 复制代码
COPY . .

# 环境变量
ENV PYTHONPATH=/app
ENV DEEPSEEK_API_KEY=""

# 入口
CMD ["python", "run_agent.py"]
