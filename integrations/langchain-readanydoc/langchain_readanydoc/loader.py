from __future__ import annotations

from pathlib import Path
from typing import Any, Iterator, Sequence, Union

from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document

PathLike = Union[str, Path]


class ReadAnyDocLoader(BaseLoader):
    """Load PDFs, scans, photos and Office files as Markdown ``Document``s with ReadAnyDoc.

    ReadAnyDoc is open source (Apache-2.0) and runs on your machine: each page is read by a vision model on your own
    model account (Claude Haiku 5.5 by default, so set ``ANTHROPIC_API_KEY``), and code around it adds block types,
    positions and table checks.

    Args:
        file_path: one file, or a list of files.
        split: ``"page"`` (default) gives one Document per page; ``"block"`` one per title, paragraph, table and
            so on; ``"document"`` the whole file as one Document.
        **parse_kwargs: passed to ``readanydoc.parse``, for example ``mode="model-only"`` (faster and cheaper,
            no positions), ``model=...`` or ``pages=[1, 2]``.

    Metadata: ``source`` always; ``page`` (from 1) for the page and block splits; ``block_type``, ``bbox``
    (left, top, width, height as fractions of the page) and ``confidence`` for the block split; ``pages`` for the
    document split. The first Document of a file also carries ``warnings`` when ReadAnyDoc reported any, such as
    a page the model provider declined.

    Example:
        .. code-block:: python

            from langchain_readanydoc import ReadAnyDocLoader

            docs = ReadAnyDocLoader("report.pdf").load()
            docs[0].metadata  # {"source": "report.pdf", "page": 1}
    """

    def __init__(self, file_path: Union[PathLike, Sequence[PathLike]], split: str = "page", **parse_kwargs: Any):
        self.file_paths = [file_path] if isinstance(file_path, (str, Path)) else list(file_path)
        self.split = split
        self.parse_kwargs = parse_kwargs

    def lazy_load(self) -> Iterator[Document]:
        from readanydoc.integrations import chunks

        for path in self.file_paths:
            for text, metadata in chunks(path, self.split, **self.parse_kwargs):
                yield Document(page_content=text, metadata=metadata)
