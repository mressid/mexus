FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock README.md ./
COPY src ./src
COPY main.py ./

RUN uv sync --frozen

EXPOSE 8000

CMD ["uv", "run", "python", "main.py"]
