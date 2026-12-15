# Evidence-bound research assistant

LangGraph runs planner → retrieval → quantitative analysis → interpretation → verification → final response. Invalid scope, insufficient evidence, missing dates and failed tools take short paths to a structured answer. There are zero automatic retries and a nine-step recursion bound.

The 17 typed choices cover observations, replay, model comparison, metadata, metrics, feature ablations, paired intervals, regimes, errors, classification, coverage, scheduling, limitations, report search, chart generation, frozen costs and pinball loss. They use bounded Parquet slices, fixed CSV views and catalogued reports. A question cannot supply a file path or an executable query.

The planner recognizes supported phrases. A configured provider may suggest an allowlisted tool for unmatched text. Set ENERGY_PROVIDER to ollama with OLLAMA_MODEL and optional OLLAMA_URL, or groq with GROQ_MODEL and GROQ_API_KEY. Only enable a hosted route if sending unmatched question text is acceptable. Model prose never supplies measured numbers. Missing configuration or invalid labels yield abstention. The default is offline.

The verifier repeats deterministic retrieval and compares every structured fact, rendered response and chart. It catches altered output but cannot correct a mistaken route or a shared source error. The assistant handles one question at a time. Chat history is for display. Use specific questions such as “What was the 90% interval coverage?” or “Chart forecasts” with a delivery date.

## Fixed offline benchmark

[Recorded answers](benchmark.json) and [reference cases](../scripts/benchmark.py) document the 23 prompts. Tool selection matched 23/23. Direct checks covered 21 routed cases including unavailable data. All 15 designated first numerical references matched within 0.005. All 19 substantive responses included a source marker. Zero of 23 responses failed the expected phrase and status check. The missing-date, unavailable-date and two unsupported requests followed their expected paths. Median graph latency was 7.14 ms in process, excluding transport and application startup.

This is a regression benchmark with known wording. The unsupported-claim proxy checks specific phrases and statuses. It cannot establish an unrestricted hallucination rate. Neither Groq nor Ollama was evaluated.
