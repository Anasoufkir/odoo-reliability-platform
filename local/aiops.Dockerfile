# AIOps CLI for the local demo (build context: aiops/).
FROM python:3.12-slim
WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir /app
ENTRYPOINT ["aiops"]
