FROM golang:1.27.2-bookworm AS build
WORKDIR /src
COPY go.mod ./
COPY cmd ./cmd
RUN CGO_ENABLED=0 go build -trimpath -o /pat ./cmd/pat

FROM python:3.12-slim-bookworm
RUN groupadd --gid 10001 pat && useradd --uid 10001 --gid pat --create-home pat
WORKDIR /app
COPY --from=build /pat /usr/local/bin/pat
COPY collector ./collector
COPY web ./web
COPY config ./config
COPY downloads/data/collected-news.jsonl ./seed/news.jsonl
COPY deploy/entrypoint.sh /usr/local/bin/start-pat
RUN mkdir /app/data && chown -R pat:pat /app && chmod 755 /usr/local/bin/start-pat
USER pat
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/api/articles',timeout=4)"
ENTRYPOINT ["/usr/local/bin/start-pat"]
