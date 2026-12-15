# Local deployment

Use Docker Compose v2 with Linux containers. Run docker compose up --build --wait from the repository root. Default demo ports are 8000 and 8501 on loopback. API_PORT and UI_PORT override host ports. Use docker compose ps and docker compose down to inspect and stop the stack.

For replay, supply the original data/gold/v3 directory and set ENERGY_MODE=replay before startup. The mount is read-only. The local artifacts/phase4 mount is also read-only. The images exclude training data, binary estimators and .env files. The API checks readiness. Streamlit checks process health. Restart both when changing snapshots. Use the full local Python environment for estimator inference.

The manual command python scripts/shadow.py retrieves a public DE-LU Energy-Charts daily price response and stores bytes and retrieval metadata in a unique data/shadow directory. The local probe returned 96 prices. Publication and forecast issue fields remain null unless independently supplied. No background collection runs. Unknown availability prevents forecast issuance. No prospective track record exists.

Both containers passed local startup and HTTP checks in demo and replay. Public hosting would require authentication, TLS, rate limits, a review of source redistribution terms, restricted logs, monitoring and managed secrets. CI is included. External deployment and remote CI execution have not been performed.
