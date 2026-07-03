# LawPlain

Legal document plain-language explainer with entity extraction.

Paste any rental agreement, employment contract, or terms of service. LawPlain extracts key named entities (parties, dates, obligations, penalty clauses), highlights dangerous or unusual clauses, and rewrites each section in plain language.

## Features

- **Entity extraction** — spaCy NER + custom EntityRuler for parties, obligations, penalties, dates, and amounts
- **Risk scoring** — CUAD-inspired keyword heuristics + sentence-transformer similarity against risky clause templates
- **Plain language** — legal jargon dictionary + obligation simplification + per-section summaries
- **PDF support** — upload PDFs via pdfminer.six

## Setup

```bash
cd lawplain
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

## Run

```bash
streamlit run app.py
```

Open http://localhost:8501 in your browser.

## Usage

1. Paste contract text or upload a PDF
2. Click **Analyze**
3. Review extracted entities, risk scores, and plain-language rewrites per section

## Disclaimer

LawPlain is an educational tool, not legal advice. Always consult a qualified attorney for important contracts.

## Tech Stack

- spaCy (custom NER patterns)
- sentence-transformers (`all-MiniLM-L6-v2`)
- pdfminer.six
- Streamlit
