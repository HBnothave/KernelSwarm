FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY tools ./tools
COPY config ./config
COPY evidence ./evidence

ENV PYTHONPATH=/app/src \
    KERNELSWARM_WORKSPACE=/app/workspace \
    KERNELSWARM_EVIDENCE=/app/evidence/npu

EXPOSE 8765

CMD ["python", "-m", "kernelswarm", "--port", "8765", "--workspace", "/app/workspace", "--evidence", "/app/evidence/npu"]
