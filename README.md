# AccessLens

Finds unusual user–permission assignments and records a human decision on each one.

- Peer-based risk ranking over two access datasets
- Review workflow (LangGraph) that waits for human approval and survives a restart
- Decision log stored in SQLite
- React and TypeScript dashboard, FastAPI backend
- Read-only MCP server with `top_risks` and `user_access`

## Run

Requires Python 3.12.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn accesslens.api:create_app --factory
```

Open http://127.0.0.1:8000.

To rebuild the dashboard (Node 22): `cd web && npm ci && npm run build`

## MCP server

Stdio transport. Start it from the project folder:

```bash
python -m accesslens.mcp_server
```

## Test and evaluate

```bash
python -m pytest
python -m accesslens.evaluate
```

## Results

The data has no anomaly labels. Random extra permissions (2% of grants, at least 20) are injected, and each method tries to rank them first. Mean of 5 seeds; n is the number injected.

| Dataset | Method | Precision@n | Recall@2n |
|---|---|---|---|
| Domino | Peer share | 0.120 | 0.190 |
| Domino | Isolation Forest | 0.010 | 0.020 |
| Domino | Random | 0.027 | 0.055 |
| Firewall | Peer share | 0.813 | 0.972 |
| Firewall | Isolation Forest | 0.106 | 0.421 |
| Firewall | Random | 0.020 | 0.039 |

The dashboard ranks by peer share.

## Limitations

- Anonymised benchmark data with no job titles or departments.
- Injected random permissions are not real misuse.
- Detection on the Domino data is weak.
- No authentication. Run it locally only.

## Data

`data/domino.txt` and `data/firewall.txt` are the `D` and `F` user–permission matrices from [bancaditalia/sacmat2018](https://github.com/bancaditalia/sacmat2018), licensed CC BY 4.0, renamed and otherwise unchanged.
