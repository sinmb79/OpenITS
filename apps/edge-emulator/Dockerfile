FROM python:3.12-slim

WORKDIR /workspace

COPY pyproject.toml ./
COPY src ./src

RUN pip install --no-cache-dir -e .

CMD ["python", "-m", "openits_edge_emulator.main"]
