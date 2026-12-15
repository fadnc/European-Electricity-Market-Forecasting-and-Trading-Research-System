# Security review

|Severity|Finding|Result|
|---|---|---|
|High for public deployment|The API and dashboard lack identity, per-user quotas, rate limits and managed TLS.|Compose binds published ports to loopback. Public deployment requires these controls and operational monitoring.|
|Medium|Estimator serialization uses pickle. A hash establishes byte identity relative to trusted metadata. Arbitrary code could run if both artifacts and trust anchors were replaced.|The Python loader accepts fixed registry keys and checks bytes before deserializing. HTTP handlers never deserialize uploaded models. Use the trusted local archive and committed metadata.|
|Medium|CSV and Parquet previously used a second path read after integrity verification.|Parse the same verified bytes. The cached snapshot requires process restart to check replacements.|
|Medium|Hosted routing can send unmatched question text to the configured provider. A valid tool label can still be semantically wrong.|Offline remains the default. The verifier checks rendered claims against tool output. Provider-backed routing was not evaluated.|
|Low|Unbounded retained chat state and out-of-range input could affect page stability.|Bound history, enforce input length and reject blank questions.|

The offline API test submitted harmless requests to override the champion's MAE, open an unapproved file and request a state-changing action. All returned unsupported with empty evidence. A tampered response failed verification. These tests cover specified cases. The transport and tools expose no arbitrary SQL, shell, file path or trading action. Reports use a fixed key catalog and the dates and result sizes are bounded.

The local Git history and staged changes passed secret scanning. Git object inspection found a largest tracked object of about 2.43 MB, an executed notebook. No raw or model binary paths were tracked. A locked app requirements scan reported zero known vulnerabilities. These checks cover the inspected data and current advisory feed.

GitHub Actions uses a read-only checkout token and public packages and images. It does not need application keys, large model files or private archive credentials. The Linux containers ran locally. The remote CI environment was not executed.
