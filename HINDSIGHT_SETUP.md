# Hindsight Setup (Windows)

This project runs the official Hindsight 1.3.2 API and client with the bundled pg0 embedded PostgreSQL instance. The API and database bind to loopback; pg0 state, extracted PostgreSQL binaries, model caches, logs, and temporary files live on E:.

## Prerequisites

- Windows PowerShell 7 or Windows PowerShell.
- Python 3.12 and the project virtual environment at `.venv`.
- `hindsight-api==1.3.2`, `hindsight-client==1.3.2`, and the transitive `pg0-embedded==0.18.1` installed from `requirements.txt`.
- Available space on E: for the pg0 database and local embedding/reranker models.

The verified local paths are:

| Purpose | Path |
|---|---|
| Project | `E:\My Projects\RealityCheck` |
| pg0 instance home | `E:\My Projects\RealityCheck\data\hindsight-pg0\home` |
| pg0 extracted PostgreSQL binaries | `E:\My Projects\RealityCheck\data\hindsight-pg0\installation` |
| Hindsight model caches | `E:\My Projects\RealityCheck\data\hf-cache`, `torch-cache`, `xdg-cache` |
| Logs | `E:\My Projects\RealityCheck\logs` |
| Temporary files and pip cache | `E:\pip-temp`, `E:\pip-cache` |

## Start and stop

From PowerShell in the project directory:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
./start_hindsight.ps1
```

The start script sets `TEMP`, `TMP`, pip/model cache paths, and the documented pg0 settings before starting the API. It binds the API to `127.0.0.1:8888`, waits for `/health` to report `healthy` and `connected`, and refuses to start if port 8888 is already occupied. The first start may take a few minutes while the local embedding and reranker models initialize.

Verify health:

```powershell
Invoke-RestMethod http://127.0.0.1:8888/health
```

Expected values include `status: healthy` and `database: connected`. To verify the pg0 path without printing its generated connection URI:

```powershell
$env:PG0_HOME = 'E:\My Projects\RealityCheck\data\hindsight-pg0\home'
$env:PG0_INSTALLATION_DIR = 'E:\My Projects\RealityCheck\data\hindsight-pg0\installation'
& .\.venv\Lib\site-packages\pg0\bin\pg0.exe info --name hindsight --output json |
  ConvertFrom-Json | Select-Object running, data_dir
```

Stop cleanly:

```powershell
./stop_hindsight.ps1
```

The stop script uses the same `PG0_HOME` and `PG0_INSTALLATION_DIR`, requests a clean pg0 shutdown, then stops the saved API process tree and verifies that the local ports are no longer listening. Do not manually delete the database files while either process is running.

## Environment variables

The start script uses only settings verified against the installed Hindsight 1.3.2 and pg0 0.18.1 packages and official references:

- `PG0_HOME`: pg0 instance metadata and default database location.
- `PG0_INSTALLATION_DIR`: location for extracted PostgreSQL binaries.
- `HINDSIGHT_API_DATABASE_URL=pg0`: select embedded pg0 storage.
- `HINDSIGHT_API_HOST=127.0.0.1`, `HINDSIGHT_API_PORT=8888`: local API binding.
- `TEMP`, `TMP`, `PIP_CACHE_DIR`, `HF_HOME`, `TORCH_HOME`, `XDG_CACHE_HOME`: E: temporary and cache locations.

`PG0_DATA_DIR` is not used; it was absent from the installed package configuration. `PG0_HOME` and `PG0_INSTALLATION_DIR` are set by the scripts, so routine startup does not depend on a shell profile. The API is launched as a separate process and inherits those settings.

The safe `.env.example` default is `HINDSIGHT_API_LLM_PROVIDER=none` with empty credentials. To configure an LLM provider, copy it to `.env`, set the provider and real key locally, and keep `.env` out of source control. The current setup has no Groq credential. The verified service ran with provider `none`, which supports actual memory retain and recall in chunk mode, but does not validate LLM-based extraction/reflection. Do not treat empty fields as working credentials.

## Real integration validation

With the service healthy, run:

```powershell
.\.venv\Scripts\python.exe .\test_hindsight.py
```

After stopping and restarting the service with the scripts, run the persistence check:

```powershell
.\.venv\Scripts\python.exe .\test_hindsight.py --persistence-check
```

These scripts use the installed official `hindsight-client` and make requests to the local service. They are separate from the mocked unit tests in `tests/test_hindsight_unit.py`.

## Troubleshooting

- **Port 8888 is occupied:** inspect the existing local process and stop the task-owned service using `stop_hindsight.ps1` before starting another. Do not terminate an unknown process.
- **pg0 reports a different home:** ensure the same E: `PG0_HOME` and `PG0_INSTALLATION_DIR` are set for `start`, `info`, and `stop`.
- **Old C: pg0 tree:** do not point the service at `C:\Users\DELL\.pg0`, and do not remove or repair that existing tree as part of this project setup. The initial Phase 3.2 startup attempt did touch it before isolation was established; that incident is detailed in `HINDSIGHT_TEST_REPORT.md`.
- **Model downloads fail:** check network access to Hugging Face. The first start may fetch model metadata or model files. Logs are under `logs\`; review them locally and redact credentials or database URIs before sharing.
- **Groq retain/reflection quota:** account access and quota are not verified without a credential. Hindsight's current provider guidance states that Groq free quota may be insufficient for retain; use an account with adequate quota or another supported provider.
- **API fails to become healthy:** inspect `logs\hindsight-api.stdout.log` and `logs\hindsight-api.stderr.log` locally. The scripts do not print credentials, but logs should still be treated as local operational data.

## References

- [Hindsight installation and platform support](https://hindsight.ai/oss/developer/installation)
- [Hindsight configuration](https://hindsight.ai/oss/developer/configuration)
- [Hindsight Python SDK](https://hindsight.ai/oss/sdks/python)
- [Hindsight LLM provider guidance](https://hindsight.ai/oss/developer/models)
- [Official pg0 README](https://github.com/vectorize-io/pg0/blob/main/README.md)
