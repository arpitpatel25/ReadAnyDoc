from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Optional, Union

from haystack import Document, component, default_from_dict, default_to_dict

logger = logging.getLogger(__name__)


@component
class ReadAnyDocConverter:
    """Convert PDFs, scans, photos and Office files to Markdown ``Document``s with ReadAnyDoc.

    ReadAnyDoc is open source (Apache-2.0) and runs on your machine: each page is read by a vision model on your own
    model account (Claude Haiku 5.5 by default, so set ``ANTHROPIC_API_KEY``), and code around it adds block types,
    positions and table checks.

    Args:
        split: ``"page"`` (default) gives one Document per page; ``"block"`` one per title, paragraph, table and
            so on; ``"document"`` the whole file as one Document.
        parse_kwargs: passed to ``readanydoc.parse``, for example ``{"mode": "model-only"}`` (faster and cheaper,
            no positions), ``{"model": ...}`` or ``{"pages": [1, 2]}``.

    Document meta: ``source`` always; ``page`` (from 1) for the page and block splits; ``block_type``, ``bbox``
    (left, top, width, height as fractions of the page) and ``confidence`` for the block split; ``pages`` for the
    document split. The first Document of a file also carries ``warnings`` when ReadAnyDoc reported any.

    Example:
        .. code-block:: python

            from haystack_integrations.components.converters.readanydoc import ReadAnyDocConverter

            docs = ReadAnyDocConverter().run(sources=["report.pdf"])["documents"]
            docs[0].meta  # {"source": "report.pdf", "page": 1}
    """

    def __init__(self, split: str = "page", parse_kwargs: Optional[dict[str, Any]] = None):
        if split not in ("page", "document", "block"):
            raise ValueError('split must be "page", "document" or "block"')
        self.split = split
        self.parse_kwargs = dict(parse_kwargs or {})

    def to_dict(self) -> dict[str, Any]:
        return default_to_dict(self, split=self.split, parse_kwargs=self.parse_kwargs)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ReadAnyDocConverter":
        return default_from_dict(cls, data)

    @component.output_types(documents=list[Document])
    def run(self, sources: list[Union[str, Path]],
            meta: Optional[Union[dict[str, Any], list[dict[str, Any]]]] = None) -> dict[str, list[Document]]:
        """Parse each file in ``sources``.

        ``meta`` is one dict added to every Document, or a list with one dict per source. A file that cannot be
        read is logged and skipped, so one bad file does not stop the pipeline."""
        from readanydoc.integrations import chunks

        if isinstance(meta, list):
            if len(meta) != len(sources):
                raise ValueError("meta must be one dict, or a list with one dict per source")
            metas = meta
        else:
            metas = [meta or {}] * len(sources)

        documents: list[Document] = []
        for source, extra in zip(sources, metas):
            try:
                for text, metadata in chunks(source, self.split, **self.parse_kwargs):
                    documents.append(Document(content=text, meta={**metadata, **extra}))
            except Exception as e:  # noqa: BLE001  one bad file should not stop the others
                logger.warning("ReadAnyDocConverter could not read %s, skipping it: %s", source, e)
        return {"documents": documents}
