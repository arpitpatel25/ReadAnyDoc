from __future__ import annotations

from pathlib import Path
from typing import Any, Optional, Union

from llama_index.core.readers.base import BaseReader
from llama_index.core.schema import Document


class ReadAnyDocReader(BaseReader):
    """Read PDFs, scans, photos and Office files into Markdown ``Document``s with ReadAnyDoc.

    ReadAnyDoc is open source (Apache-2.0) and runs on your machine: each page is read by a vision model on your own
    model account (Claude Haiku 5.5 by default, so set ``ANTHROPIC_API_KEY``), and code around it adds block types,
    positions and table checks.

    Args:
        split: ``"page"`` (default) gives one Document per page; ``"block"`` one per title, paragraph, table and
            so on; ``"document"`` the whole file as one Document.
        **parse_kwargs: passed to ``readanydoc.parse``, for example ``mode="model-only"`` (faster and cheaper,
            no positions), ``model=...`` or ``pages=[1, 2]``.

    Metadata: ``source`` always; ``page`` (from 1) for the page and block splits; ``block_type``, ``bbox``
    (left, top, width, height as fractions of the page) and ``confidence`` for the block split; ``pages`` for the
    document split. The first Document of a file also carries ``warnings`` when ReadAnyDoc reported any.

    Example:
        .. code-block:: python

            from llama_index.readers.readanydoc import ReadAnyDocReader

            docs = ReadAnyDocReader().load_data("report.pdf")
            docs[0].metadata  # {"source": "report.pdf", "page": 1}
    """

    def __init__(self, split: str = "page", **parse_kwargs: Any):
        super().__init__()
        if split not in ("page", "document", "block"):
            raise ValueError('split must be "page", "document" or "block"')
        self.split, self.parse_kwargs = split, parse_kwargs

    def load_data(self, file: Union[str, Path], extra_info: Optional[dict] = None, **kwargs: Any) -> list[Document]:
        from readanydoc.integrations import chunks

        return [Document(text=text, metadata={**metadata, **(extra_info or {})})
                for text, metadata in chunks(file, self.split, **self.parse_kwargs)]
