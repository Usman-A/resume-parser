FROM astral/uv:python3.12-alpine

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

RUN apk add --no-cache antiword

COPY pyproject.toml uv.lock README.md /app/
COPY src /app/src

RUN uv sync --frozen --no-dev
# NOTE: NameExtractor uses spaCy model `en_core_web_trf`.
# Install it in image/runtime when ready:
# uv add "https://github.com/explosion/spacy-models/releases/download/en_core_web_trf-3.7.3/en_core_web_trf-3.7.3-py3-none-any.whl"
EXPOSE 8000

CMD ["uv", "run", "python", "-m", "resume_parser.entrypoints.api"]
