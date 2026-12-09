# Retrieval and presentation notes

## Trace

The permitted source is `company_data.json`, an original fictional structured dataset made for this assignment. It contains inventory, sales, employee and target sections, rather than five independently sourced documents. Import reads the file, calculates aggregate passages, hashes and records its bytes and import date, generates vectors and stores both in `runtime/corpus.sqlite3`. Each reimport replaces the index. The assistant embeds each question, filters passages by the signed-in role, ranks allowed vectors by cosine similarity, and sends the retrieved text to Groq. The answer and expandable source passages are shown together; the company data dashboard displays underlying figures for visual checking.

## Vector compared with keyword search

The code retains a keyword-overlap baseline (`retrieve(question, role, method='keyword')`) for comparison. With the pinned local model, the question “Which product is most popular?” ranked the company-wide product sales summary (`company-000`) first with vector search, while the keyword baseline ranked a different passage first. The sales summary shows that Notebook sold 352 units. The automated test reproduces this comparison. Another question, “Which employee sold the most units?”, retrieves the CEO-only performance summary: Maya Chen, 240 units. The test verifies that staff retrieval excludes CEO passages.

Keyword search is simpler, faster to set up and useful for exact names; vector search helps match paraphrases, but is not proof an answer exists. For example, profit margin is not in the fictional source because costs are not recorded. A profit question can still retrieve revenue passages, so the assistant must say the records do not support an answer. A graph was considered for relationships between employees, products and months, but this small question set does not require graph traversal; vector search with scoped passages and a keyword baseline is simpler for this demo.

## Limits and outstanding class work

- This is one structured original source. The assignment describes about five short permitted documents or an agreed equivalent; ask the instructor whether this dataset counts as an equivalent or add sources if required.
- The included automated checks are developer tests, not a classmate review. Record actual peer supported and unsupported questions, the problem observed, the fix, and a retest for both projects.
- A public deployment is not included. Fixed demo credentials and HTTP sessions must be hardened before any internet deployment. The course requires a reachable RAG demo; arrange a safe deployment or get instructor approval for a local presentation.
- Compare answers against the dashboard; Groq outputs can vary and unsupported requests should not be presented as verified just because related passages were retrieved.
- The group project and actual Canvas submissions require the student's and teammates' participation.
