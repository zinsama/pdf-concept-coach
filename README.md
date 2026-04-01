# PDF Concept Coach

`pdf-concept-coach` is a Codex skill for explaining a small set of pages from a professional or technical PDF.

It extracts only the requested pages, focuses on the strongest concepts on those pages, and explains them in both book-context language and plain language.

## What Is Included

- `SKILL.md`: the skill instructions and response format
- `agents/openai.yaml`: skill interface metadata
- `scripts/extract_page_pdf.py`: temporary PDF page extraction and cache management

## What The Skill Does

- accepts a single page, a comma-separated page list, or a page range
- extracts only the requested selection into a temporary working PDF
- identifies up to three core concepts from the selected pages
- explains each concept using the page itself first
- suggests three related concepts for follow-up learning

## Example Prompt

```text
Use $pdf-concept-coach to analyze pages 50-52 of this professional PDF and explain the three most important concepts.
```

## Extraction Script

The helper script depends on `pypdf`.

Install dependencies:

```bash
pip install -r requirements.txt
```

Extract one page:

```bash
python scripts/extract_page_pdf.py extract /path/to/book.pdf 42
```

Extract a page range:

```bash
python scripts/extract_page_pdf.py extract /path/to/book.pdf 42-44 --session reading-session
```

Inspect the current cache:

```bash
python scripts/extract_page_pdf.py status --session reading-session
```

Remove the current cache:

```bash
python scripts/extract_page_pdf.py cleanup --session reading-session
```

## Notes

- Page numbers are interpreted as 1-based PDF page numbers.
- The extracted PDF is treated as temporary cache, not permanent output.
- The skill is designed for narrow, page-level teaching rather than whole-book summarization.
