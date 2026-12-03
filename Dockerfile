FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
ARG PIP_INDEX_URL=https://pypi.org/simple
RUN pip install --no-cache-dir -i ${PIP_INDEX_URL} -r requirements.txt

COPY src ./src
COPY tools ./tools
COPY config ./config
COPY evidence ./evidence

ENV PYTHONPATH=/app/src \
    KERNELSWARM_WORKSPACE=/app/workspace \
    KERNELSWARM_EVIDENCE=/app/evidence/npu

EXPOSE 8765

CMD ["python", "-m", "kernelswarm", "--host", "0.0.0.0", "--port", "8765", "--workspace", "/app/workspace", "--evidence", "/app/evidence/npu"]
