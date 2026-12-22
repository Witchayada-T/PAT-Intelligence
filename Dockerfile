FROM golang:1.25-alpine AS build
RUN --mount=type=bind,target=/src cd /src && CGO_ENABLED=0 go build -trimpath -o /pat ./cmd/pat

FROM python:3.12-slim-bookworm
WORKDIR /app
COPY requirements-import.txt .
RUN pip install --no-cache-dir -r requirements-import.txt
COPY --from=build /pat /usr/local/bin/pat
COPY . .
RUN python -m scripts.build_website --hosted && chmod -R a+rX /app && mkdir -p data && chown 10001:10001 data
ENV PYTHONDONTWRITEBYTECODE=1 PORT=3000
USER 10001:10001
EXPOSE 3000
CMD ["sh","-c","exec pat -website -listen 0.0.0.0:${PORT} -collect-interval ${PAT_COLLECT_INTERVAL:-5m}"]
