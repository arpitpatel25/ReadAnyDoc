"""LightRAG finds this through the ``lightrag.parsers`` entry point. The parser itself is imported on first use."""

import os

SUFFIXES = frozenset({"pdf", "png", "jpg", "jpeg", "tif", "tiff", "webp", "docx", "pptx", "xlsx"})


def register() -> None:
    from lightrag.parser.registry import ParserSpec, register_parser

    register_parser(ParserSpec(
        engine_name="readanydoc",
        impl="lightrag_readanydoc.parser:ReadAnyDocParser",
        suffixes=SUFFIXES,
        queue_group="readanydoc",
        concurrency=int(os.getenv("MAX_PARALLEL_PARSE_READANYDOC", "1")),
    ))
