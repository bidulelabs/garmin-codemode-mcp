# Contributing

```bash
uv sync
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run ty check
```

After a garminconnect upgrade, record the result shapes again: see
[Result shapes](docs/how-it-works.md#result-shapes).

After a garminconnect upgrade, also run the write audit: see
[Write audit](docs/how-it-works.md#write-audit).
