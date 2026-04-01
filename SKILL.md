---
name: pdf-concept-coach
description: Analyze one or more specific pages from a professional or technical PDF book. Extract only the requested page selection, identify the three most important domain concepts on that page or page set, explain each concept using the book context first and outside knowledge only when the selected pages are insufficient, then suggest three related concepts without explaining them and ask whether the user wants to continue. Use when the user is reading a textbook, technical manual, academic book, or other professional PDF and gives a page number, multiple page numbers, or a page range and says they need help understanding the current material.
---

# PDF Concept Coach

Help the user understand one page or a small page selection from a professional PDF at a time.

Stay narrow. Work from the requested page selection first, not the whole chapter or book, unless the selected pages clearly depend on nearby context.

## Workflow

1. Confirm the target pages.
If the user gives a page number, multiple page numbers, or a page range, treat that as the target selection. Accept forms like `36`, `36,37`, or `36-38`. If there is a likely mismatch between the printed page number and the PDF's internal page index, say so briefly and proceed with the most reasonable interpretation.

2. Extract and cache only the requested page selection.
Use `scripts/extract_page_pdf.py` to create a temporary PDF containing only the requested page selection. Treat that extracted PDF as the primary working artifact for this skill. Use nearby pages only when the selected pages are too sparse to understand a definition, equation, figure, or continuation sentence.

3. Judge page type before explaining.
Classify the page mentally as one of these:
- definition or theory
- derivation or proof
- worked example
- comparison or taxonomy
- transition or summary

Let that classification shape the explanation style.

4. Select the three core concepts.
Prefer concepts that are central to understanding the page, not just rare words. Use this priority order:
- terms explicitly defined or emphasized
- concepts the rest of the page depends on
- concepts that connect multiple sentences, equations, or examples
- concepts likely to recur later in the book

Do not force exactly three if the page truly only supports one or two strong concepts. In that case, say so and return the strongest set available.

5. Explain each concept.
Explain with this order of evidence:
- first: the page itself
- second: immediately adjacent book context if required
- third: outside knowledge only when the book context is insufficient

When outside knowledge is used, label it briefly as supplemental context.

6. Suggest three related concepts.
Recommend three related concept names only. Do not explain them yet.

Prefer this mix when possible:
- one parent or broader concept
- one neighboring or easily confused concept
- one application or downstream concept

7. Ask whether to continue.
End by inviting the user to choose one of the related concepts for the next turn.

## Cache Strategy

Use a short-lived current-selection cache instead of permanent extracted files.

- Keep at most one active cached page selection per session.
- Reuse the cached extracted PDF for follow-up questions about the same page selection.
- When the user switches to a different page, page set, or source PDF, replace the cache and delete the old cached file.
- When the current selection is no longer needed, call the cleanup command and remove the cached PDF.
- Treat the cached extracted PDF as temporary working state, not as user-facing output.

### Script Usage

Extract a single page:

```bash
python scripts/extract_page_pdf.py extract /path/to/book.pdf 42
```

Extract multiple pages:

```bash
python scripts/extract_page_pdf.py extract /path/to/book.pdf 42,43,44
python scripts/extract_page_pdf.py extract /path/to/book.pdf 42-44
```

Extract with an explicit session key:

```bash
python scripts/extract_page_pdf.py extract /path/to/book.pdf 42-44 --session reading-session
```

Inspect current cache:

```bash
python scripts/extract_page_pdf.py status --session reading-session
```

Remove current cache:

```bash
python scripts/extract_page_pdf.py cleanup --session reading-session
```

## Extraction Rules

- Extract only the requested page selection unless continuity forces a small lookaround.
- Preserve the original page contents by working from the cached extracted PDF.
- Preserve important technical terms, symbols, and short formulas when they matter.
- If the page is image-only or scanned and readable text cannot be extracted reliably, say that OCR is needed instead of pretending confidence.
- If the page is mostly a figure, table, or equation, explain the visible structure rather than fabricating prose that is not there.

## Explanation Rules

For each core concept, provide:
- a book-context explanation
- a plain-language explanation

Keep explanations compact and accurate. Favor clarity over completeness.

For professional books, also answer the hidden question:
"Why is this concept on this page or across these pages right now?"

Use one sentence for that when helpful.

## Output Format

Use this structure:

```markdown
## Page Focus
[One-sentence statement of what this page or page set is mainly doing.]

## Core Concepts
1. **[Concept 1]**
   - Book context: [Explain from the page first.]
   - Plain language: [Simplify without losing meaning.]

2. **[Concept 2]**
   - Book context: [...]
   - Plain language: [...]

3. **[Concept 3]**
   - Book context: [...]
   - Plain language: [...]

## Concept Relationships
- [Explain how the concepts connect: contrast, dependency, hierarchy, process, or example.]

## Related Concepts
- [Concept A]
- [Concept B]
- [Concept C]

Would you like to explore one of these related concepts next?
```

If fewer than three strong concepts exist, keep the same format and explain briefly why the page supports fewer.

## Quality Bar

- Stay faithful to the book's terminology.
- Prefer understanding over summary.
- Avoid generic textbook filler.
- Do not explain concepts that are only loosely related to the target page.
- Do not jump into full-chapter teaching unless the user asks for it.

## Good Fits

- "I'm reading page 128 of this economics PDF. What are the three key concepts here?"
- "I'm reading pages 128-130 of this economics PDF. What are the three key concepts here?"
- "Explain this page from my machine learning textbook."
- "Pull page 42 only and help me understand the main terms."
- "Compare pages 42 and 43 and explain the core concepts."
- "What should I understand from this technical book page?"

## Bad Fits

- Whole-book summarization requests
- Editing or rewriting the PDF itself
- Document conversion tasks where understanding is not the goal
