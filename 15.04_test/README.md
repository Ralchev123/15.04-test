# Fallback service (Python)

Сервизът извиква първичен backend (`jsonplaceholder`) и при грешка прави fallback към вторичен backend (`dummyjson`).

## Изисквания

- Python 3.10+

## Стартиране

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Сървърът тръгва на `http://localhost:8000`.

## Ендпоинти

- `GET /todos` - взима todos от primary backend
- `GET /todos?force_fail_primary=true` - симулира грешка в primary и задейства fallback
- `GET /metrics` - Prometheus метрики

## Prometheus метрика

- `fallback_triggered_total` (`Counter`) - брои колко пъти е използван fallback backend

## JSON лог при fallback

При всяко задействане на fallback се логва JSON запис, например:

```json
{"timestamp":"2026-04-15T09:25:10.123456+00:00","event":"fallback_triggered","primary_backend":"https://jsonplaceholder.typicode.com/todos","fallback_backend":"https://dummyjson.com/todos","error":"500 Server Error"}
```

## Prometheus в Docker и screenshot

Стартирайте приложението и Prometheus:

```bash
python app.py
docker compose up -d prometheus
```

За да задействате fallback и да увеличите Counter-а:

```bash
curl "http://localhost:8000/todos?force_fail_primary=true"
```

Prometheus UI е на `http://localhost:9090`, а целта е конфигурирана в `prometheus.yml` към `host.docker.internal:8000/metrics`.

Screenshot на визуализацията на `fallback_triggered_total` е запазен в:

- `prometheus-counter.png`
