# Placement Eligibility Auditor

Given a placement drive and student profile, report **Eligible**, **Ineligible**, or **Needs review**. Each rule shows its evidence, including the document name, page, and quoted clause. The synthetic demo has a confirmed amendment, unresolved disagreement, missing rule, and unsupported exception. The public dataset contains excerpts from five historical RGUKT Basar notices and synthetic student profiles. These are historical academic scenarios. Check the original notice for timing and conditions outside the profile.

## Two-minute demo

1. Open **Start Demo.cmd** and choose dataset **2**, then **Keeline**. Enter **ECE**, graduation year **2026**, CGPA **8.00**, and **0** active backlogs. The CGPA preference is unmet. Open the original notice URL shown below the preference.
2. Run the same profile at **8.01**. The preference changes to met. Both profiles still need review because the tool cannot verify all conditions. A rule parser that interpreted the preference as an inclusive mandatory cutoff would report the wrong policy.
3. Choose **VELTRIK.EV**. With the same branch, year, and backlogs, change CGPA from **7.49** to **7.50**. The academic verdict changes from Ineligible to Eligible because this notice specifies an inclusive mandatory minimum.
4. In the synthetic dataset, open **Orchid** at **7.20** to show an explicitly superseded rule. The original and amended thresholds are both displayed. The real 10000coders corrigendum is included as a separate example where the updated threshold is known and the previous threshold is outside the stored excerpt.

The Keeline preference is a separate output field with strictly greater-than semantics. It does not participate in the verdict calculation. Unit tests pin the behavior at 7.99, 8.00, and 8.01. [Keeline notice, page 1](https://hub.rgukt.ac.in/hub/default/download/notice.upload_attach.ad06b3f4e1fba252.4b65656c696e652d4a444e2d31302e30342e323032362e706466.pdf#page=1)

## Start on Windows

Double-click **Start Demo.cmd** for the interactive offline demo. It can use the Python runtime bundled with MySQL Workbench on this computer. For the full stack, use a standard Python installation and a virtual environment.

Use Python 3.11 or 3.12. From PowerShell in this folder:

```powershell
python cli.py drives
python cli.py check Orchid CSE 2026 7.2 0
python -m unittest -v
python evaluate.py
```

Those commands use only the Python standard library with the demo manifest. For the local interface:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The local demo takes no name, email, or student ID. Student inputs stay local in the interface. Try Orchid with 7.20 and 7.50, Cedar with 8.0, Maple with 7.0, then Juniper. Use branch CSE, graduation year 2026, and zero backlogs for those examples.

## Add real placement notices

1. Copy `data/demo.json` to a new manifest. Replace synthetic sources with approved public PDFs. A source entry can be `{"pdf": "notices/drive.pdf"}`, relative to the manifest. A text-page array is also supported. Scanned pages need prior OCR and review.
2. Restrict each drive’s sources to relevant policies. Create manually reviewed branch, year, CGPA, and backlog rules, quoting the page exactly. For equal-priority rules with different values the engine requests review. A field-scoped precedence entry such as `["cgpa", "Orchid amendment", "General 2026 booklet"]` belongs under `supersedes`. Add an entry only when the notices establish that precedence.
3. Use `manual_review` for conditions the simple schema cannot represent, such as conditional exemptions, strict inequalities, alternative grade scales, or pending sponsorship approval. Include the relevant source and page in that note. A definite failure takes precedence over an unresolved ordinary field because the reviewed rules are cumulative, while a manual-review override suspends the whole verdict.
4. Run `python cli.py --manifest data/real.json check DRIVE CSE 2026 7.2 0` with your drive name.

## LangChain, RAG and LLM

Set `OPENAI_API_KEY` in the shell for the following commands. Optional `AUDITOR_CHAT_MODEL` and `AUDITOR_EMBEDDING_MODEL` override the defaults in `rag.py`.

```powershell
.\.venv\Scripts\python.exe cli.py draft Orchid
.\.venv\Scripts\python.exe evaluate.py --llm
```

Drafting embeds only the selected drive’s pages, ranks them with FAISS, and asks an LLM for structured evidence candidates per field. Quotes are checked against retrieved pages and numeric limits and data types are validated. An exact quote is only a provenance check. A human must verify the extracted meaning, qualifiers, conflicts, and precedence before copying anything into the approved manifest. The draft command leaves approved rules untouched.

The LLM benchmark sends **synthetic** student profiles and notices to the LLM API and incurs API usage. Drafting a custom manifest sends its notice text to the embedding and chat APIs. Use content you have permission to send and avoid personal data. There is no persistent vector index for this small demo.

## TensorFlow experiment

```powershell
python classifier.py --keywords-only
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
.\.venv\Scripts\python.exe classifier.py --save clause-screen.keras
```

The keyword model and the TensorFlow/Keras text model use the same separate set of synthetic test clauses. The report shows precision, recall, and missed eligibility clauses. The classifier is experimental and does not suppress evidence in the audit engine. Before enabling ranking or pruning, collect human-labeled text from more notices, split by notice family, and test retrieval and verdict impact. A missed eligibility clause can change the verdict, so prefer conservative ranking and measure recall.

## Evaluation and project discussion

| Run | Result |
|---|---|
| Reviewed rules on public-notice scenarios | 25/25 agreed with authored labels. 3 Eligible, 4 Ineligible, 18 Needs review. Zero false eligible and zero false ineligible. |
| Keyword clause screen | 12 synthetic test clauses. Precision 50%, recall 33.3%, F1 0.40. Missed 4 of 6 eligibility clauses. |
| Live direct RAG and TensorFlow | Pending. This machine lacked the libraries and an OpenAI API key, and the bundled Python could not reach PyPI using TLS. |

The 25 labels are authored expectations for the supported academic scope. They are not employer selection outcomes or an independent accuracy estimate. Four notices have conditions the four-field profile cannot fully adjudicate, so 18 profiles were escalated. Agreement alone should be read alongside that review rate.

```powershell
python evaluate.py --manifest data/public_notices.json --cases data/public_cases.json
python evaluate.py --manifest data/public_notices.json --cases data/public_cases.json --llm
```

The second command sends the stored excerpts and synthetic profiles to the configured API. The public manifest stores short excerpts and original page links. Its benchmark does not test raw PDF ingestion or extraction over full notices.

- `evaluate.py` reports exact verdict agreement, false eligible and false ineligible counts, review rate, and individual errors. `--llm` compares direct RAG on the same scenarios. Its citation metric checks verbatim presence and does not measure whether the model interpreted a rule correctly.
- The default benchmark tests reviewed rules against synthetic scenario labels. It is a regression suite, not evidence of real-world accuracy. The direct RAG baseline uses raw pages while the deterministic mode uses human-reviewed rules. This compares two workflows, not the isolated effect of replacing a model with code.
- For a portfolio evaluation, build a separate labeled set from real public notices, include exceptions and revisions, and record extraction errors separately from verdict errors.
- Demo story: a student with 7.2 CGPA passes the general 7.0 minimum but fails Orchid’s explicit 7.5 amendment. Open both source pages. Switch to Cedar to show why the tool declines to resolve a conflict without evidence.
- Explain how you would add rules for scaled grades, multiple qualification paths, or explicit exceptions before expanding the supported schema.

## Project layout

| File | Purpose |
|---|---|
| `auditor.py` | Profile validation, manifest loading, source verification, and verdicts |
| `app.py`, `cli.py` | Local UI and command-line entry points |
| `rag.py` | LangChain retrieval, LLM drafting, and plain RAG baseline |
| `classifier.py` | TensorFlow and keyword clause experiment |
| `evaluate.py`, `test_auditor.py` | Benchmarks and regression tests |
| `data/` | Synthetic notices, scenario labels, and clause fixtures |

