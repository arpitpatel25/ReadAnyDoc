"""Use ReadAnyDoc as the parser in RAG-Anything (https://github.com/HKUDS/RAG-Anything).

    pip install raganything "readanydoc[engine]"
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default

Save this file next to your code, then:

    import rag_anything                     # registers the parser under the name "readanydoc"
    from raganything import RAGAnything, RAGAnythingConfig

    rag = RAGAnything(config=RAGAnythingConfig(parser="readanydoc"), llm_model_func=..., embedding_func=...)
    await rag.process_document_complete(file_path="report.pdf")

Tables reach RAG-Anything as table items, so its table processing runs on them. Figures come as a short text note.
"""

import logging
import re

from raganything import Parser, register_parser

import readanydoc

log = logging.getLogger(__name__)
LEVELS = {"Title": 1, "Section Header": 2}
SKIP = {"Header", "Footer", "Page Number"}  # repeated on every page
ONE_TABLE = re.compile(r"\s*<table\b(?:(?!<table\b).)*</table>\s*", re.I | re.S)


class ReadAnyDocParser(Parser):
    def check_installation(self) -> bool:
        return True

    def parse_document(self, file_path, method="auto", output_dir=None, lang=None, **kwargs) -> list[dict]:
        result = readanydoc.parse(file_path)
        for warning in result.warnings:
            log.warning("%s: %s", file_path, warning)
        items = []
        for block in result.blocks:
            text = block.content.strip()
            if not text or block.type in SKIP:
                continue
            page = block.bbox.page - 1 if block.bbox else 0  # RAG-Anything counts pages from 0
            if block.type == "Table" and ONE_TABLE.fullmatch(text):
                items.append({"type": "table", "table_body": text, "page_idx": page})
            else:
                item = {"type": "text", "text": text.lstrip("# ") if block.type in LEVELS else text, "page_idx": page}
                if block.type in LEVELS:
                    item["text_level"] = LEVELS[block.type]
                items.append(item)
        if not items:  # for example a scan when no model key is set
            raise ValueError(f"ReadAnyDoc read no text in {file_path}. " + " ".join(result.warnings[-2:]))
        return items

    def parse_pdf(self, pdf_path, output_dir=None, method="auto", lang=None, **kwargs) -> list[dict]:
        return self.parse_document(pdf_path)

    def parse_image(self, image_path, output_dir=None, lang=None, **kwargs) -> list[dict]:
        return self.parse_document(image_path)

    def parse_office_doc(self, doc_path, output_dir=None, lang=None, **kwargs) -> list[dict]:
        return self.parse_document(doc_path)


register_parser("readanydoc", ReadAnyDocParser)
