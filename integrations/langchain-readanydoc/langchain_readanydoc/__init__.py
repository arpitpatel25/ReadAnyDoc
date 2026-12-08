"""LangChain document loader for ReadAnyDoc (https://readanydoc.com/).

    from langchain_readanydoc import ReadAnyDocLoader

    docs = ReadAnyDocLoader("report.pdf").load()     # one Document per page, Markdown, tables as HTML
"""

from .loader import ReadAnyDocLoader

__all__ = ["ReadAnyDocLoader"]
__version__ = "0.1.0"
