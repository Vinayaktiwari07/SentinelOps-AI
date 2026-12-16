FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m ops && mkdir data && chown ops data
COPY . .
ENV HOST=0.0.0.0
USER ops
EXPOSE 8000
CMD ["python","app.py"]
