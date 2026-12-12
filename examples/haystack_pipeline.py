"""Index a PDF into a Haystack document store with ReadAnyDoc, then find the page that answers a question.

    pip install readanydoc-haystack
    export ANTHROPIC_API_KEY=...
    python examples/haystack_pipeline.py examples/showcase/loan_estimate.pdf "monthly principal and interest"

Each page becomes one Document with its page number, so a hit points back to where it came from.
"""
import sys

from haystack import Pipeline
from haystack.components.retrievers.in_memory import InMemoryBM25Retriever
from haystack.components.writers import DocumentWriter
from haystack.document_stores.in_memory import InMemoryDocumentStore
from haystack_integrations.components.converters.readanydoc import ReadAnyDocConverter

path = sys.argv[1] if len(sys.argv) > 1 else "examples/showcase/loan_estimate.pdf"
question = sys.argv[2] if len(sys.argv) > 2 else "monthly principal and interest"

store = InMemoryDocumentStore()
indexing = Pipeline()
indexing.add_component("converter", ReadAnyDocConverter())          # one Document per page
indexing.add_component("writer", DocumentWriter(document_store=store))
indexing.connect("converter.documents", "writer.documents")
written = indexing.run({"converter": {"sources": [path]}})["writer"]["documents_written"]
print(f"indexed {written} page(s) of {path}")
for doc in store.filter_documents():
    for warning in doc.meta.get("warnings", []):      # e.g. a page the model could not read
        print("warning:", warning[:200])

for doc in InMemoryBM25Retriever(document_store=store).run(query=question, top_k=2)["documents"]:
    print(f"\npage {doc.meta['page']} (score {doc.score:.2f}):\n{doc.content[:400]}")
