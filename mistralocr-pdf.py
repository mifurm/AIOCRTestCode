#!/usr/bin/env python3

import argparse
import base64
import html
import json
import os
import sys
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

from azure.identity import DefaultAzureCredential


# Provide the Foundry resource endpoint followed by /providers/mistral/azure/ocr.
DEFAULT_ENDPOINT = "https://aifoundry-wp-gps-dev-001.services.ai.azure.com/providers/mistral/azure/ocr"
# Provide the deployment name chosen when deploying Mistral OCR in Foundry.
DEFAULT_MODEL = "mistral-ocr-4-0"
# Keep this standard Azure AI OAuth scope unless your Foundry configuration requires another scope.
DEFAULT_SCOPE = "https://cognitiveservices.azure.com/.default"


def create_viewer(payload: dict, pdf_path: Path, viewer_path: Path) -> None:
    pages = payload.get("pages", [])
    page_sections = []

    for position, page in enumerate(pages, start=1):
        page_number = page.get("index", position - 1) + 1
        content = page.get("markdown") or page.get("text") or "No text detected."
        page_sections.append(
            f'<article class="page"><h2>Page {page_number}</h2>'
            f'<pre>{html.escape(content)}</pre></article>'
        )

    if not page_sections:
        raw_response = html.escape(json.dumps(payload, indent=2, ensure_ascii=False))
        page_sections.append(
            f'<article class="page"><h2>OCR response</h2><pre>{raw_response}</pre></article>'
        )

    document_name = html.escape(pdf_path.name)
    pdf_url = html.escape(pdf_path.resolve().as_uri(), quote=True)
    viewer = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>OCR preview - {document_name}</title>
  <style>
    :root {{ color-scheme: light; --ink: #172126; --muted: #667278; --paper: #fff; --line: #d8dfe1; --accent: #bd3d2a; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; background: #edf0ee; color: var(--ink); font-family: Georgia, 'Times New Roman', serif; }}
    header {{ min-height: 72px; padding: 14px 24px; border-bottom: 3px solid var(--accent); background: #f8f7f2; display: flex; align-items: center; justify-content: space-between; gap: 24px; }}
    h1 {{ margin: 0; font-size: 22px; overflow-wrap: anywhere; }}
    .meta {{ color: var(--muted); font: 13px ui-monospace, SFMono-Regular, Menlo, monospace; white-space: nowrap; }}
    main {{ height: calc(100vh - 72px); display: grid; grid-template-columns: minmax(320px, 1fr) minmax(360px, 1fr); }}
    iframe {{ width: 100%; height: 100%; border: 0; border-right: 1px solid var(--line); background: #525659; }}
    .results {{ overflow: auto; padding: 24px; }}
    .page {{ width: min(100%, 850px); margin: 0 auto 20px; padding: 28px 32px; border: 1px solid var(--line); border-radius: 4px; background: var(--paper); box-shadow: 0 4px 18px rgba(23, 33, 38, .08); }}
    h2 {{ margin: 0 0 18px; color: var(--accent); font-size: 14px; text-transform: uppercase; }}
    pre {{ margin: 0; color: #263338; font: 14px/1.65 ui-monospace, SFMono-Regular, Menlo, monospace; white-space: pre-wrap; overflow-wrap: anywhere; }}
    @media (max-width: 800px) {{
      header {{ min-height: 92px; align-items: flex-start; flex-direction: column; gap: 6px; }}
      main {{ height: auto; grid-template-columns: 1fr; }}
      iframe {{ height: 55vh; border-right: 0; border-bottom: 1px solid var(--line); }}
      .results {{ padding: 14px; }}
      .page {{ padding: 22px 18px; }}
    }}
  </style>
</head>
<body>
  <header><h1>{document_name}</h1><div class="meta">{len(pages)} pages OCR'd</div></header>
  <main>
    <iframe src="{pdf_url}" title="Original PDF"></iframe>
    <section class="results">{"".join(page_sections)}</section>
  </main>
</body>
</html>
"""
    viewer_path.write_text(viewer, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="OCR a PDF with Mistral on Microsoft Foundry.")
    parser.add_argument("pdf", type=Path, help="path to a PDF document")
    args = parser.parse_args()

    pdf_path = args.pdf.expanduser().resolve()
    if not pdf_path.is_file() or pdf_path.suffix.lower() != ".pdf":
        parser.error(f"PDF not found: {pdf_path}")

    endpoint = os.getenv("AZURE_MISTRAL_OCR_ENDPOINT", DEFAULT_ENDPOINT)
    model = os.getenv("MISTRAL_OCR_MODEL", DEFAULT_MODEL)
    scope = os.getenv("AZURE_TOKEN_SCOPE", DEFAULT_SCOPE)
    output_stem = pdf_path.with_suffix("")
    response_path = output_stem.with_suffix(".ocr.json")
    viewer_path = output_stem.with_suffix(".ocr.html")

    document_data = base64.b64encode(pdf_path.read_bytes()).decode("ascii")
    request_body = json.dumps(
        {
            "model": model,
            "document": {
                "type": "document_url",
                "document_url": f"data:application/pdf;base64,{document_data}",
            },
            "include_image_base64": False,
        }
    ).encode("utf-8")

    with DefaultAzureCredential() as credential:
        access_token = credential.get_token(scope).token

    request = urllib.request.Request(
        endpoint,
        data=request_body,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        print(f"OCR request failed ({error.code}): {details}", file=sys.stderr)
        return 1

    response_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    create_viewer(payload, pdf_path, viewer_path)

    print(f"OCR response: {response_path}")
    print(f"Viewer: {viewer_path}")
    webbrowser.open(viewer_path.as_uri())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())