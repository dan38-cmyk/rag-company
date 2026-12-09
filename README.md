# Northline Supply: company RAG demo

Northline is a fictional small retail company for IS373. Its internal assistant answers questions about inventory, sales, targets, and employee performance. The signed-in data dashboard lets you check the figures behind the answers. The public storefront and the private workspace are separate.

## Run locally

Use Python 3.10 or later. From this folder, install the dependencies and download the pinned, free embedding model once:

```powershell
python -m pip install -r requirements.txt
python -m rag_app.setup_model
.\start-with-groq.ps1
```

Enter your Groq API key when prompted. Open <http://127.0.0.1:8023> and choose Team sign in. Use the demo CEO account `daniel` / `abc123` or staff account `bob` / `123abc`. The key stays in the server process; do not commit it. The embedding model is downloaded locally (about 90 MB); embeddings are generated on your machine. The Groq model generates the answer and may be subject to Groq's current limits or charges, depending on your account. The app itself caps attempted model calls at 30 per UTC day. Stop with Ctrl+C.

The launcher imports the current data each time it starts. To run without it, set `GROQ_API_KEY` in your server environment and run `python -m rag_app.run import` followed by `python -m rag_app.run serve --port 8023`.

## How retrieval works

`company_data.json` is an original fictional dataset covering inventory, six months of monthly sales, targets and employee records. Import creates scoped text passages, records the file hash and import date, and saves normalized 384-dimensional sentence embeddings in SQLite. The pinned `sentence-transformers/all-MiniLM-L6-v2` ONNX model generates embeddings locally. A question is embedded with the same model; cosine similarity ranks the permitted passages, and Groq answers using the retrieved text. Source passages are visible beneath the answer. Source identifiers are retained internally for traceability.

The index is rebuilt from the current file on import, replacing previous passages rather than accumulating duplicates. The data dashboard computes figures from the same file. Employee rows and performance are only available to the CEO; the server filters passages by account role before ranking or sending them to Groq. Staff see inventory and aggregate sales. All sales rows are monthly aggregates, not individual customer transactions.

To reproduce the offline tests, run `python -m unittest discover -s tests -v`. See [the evaluation and assignment notes](docs/evaluation.md) for the keyword comparison, limitations, and remaining class requirements.

## Classroom-only security

This is a local demo with publicly documented fixed passwords and fictional data. Do not expose this version to the internet or use real confidential data: it needs production authentication, secure HTTPS cookies, session limits and deployment hardening first. Model answers can be wrong; check the source passages and dashboard. The account persists across browser restarts until sign-out or cookie removal.
