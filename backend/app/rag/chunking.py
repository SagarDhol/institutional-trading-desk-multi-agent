"""
Financial-Aware Document Chunking

Implements specialized chunking strategies for financial documents:
- RecursiveCharacterTextSplitter with financial separators
- Overlapping windows for context preservation
- Metadata extraction during chunking
"""

from typing import Any

import structlog
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings

logger = structlog.get_logger(__name__)


# Financial document separators - prioritized for financial content
FINANCIAL_SEPARATORS = [
    # Section breaks common in financial documents
    "\n## ",  # Markdown H2
    "\n### ",  # Markdown H3
    "\n#### ",  # Markdown H4
    "\n\n\n",  # Triple newline (section break)
    "\n\n",  # Double newline (paragraph)
    "\n",  # Single newline
    ". ",  # Sentence
    ", ",  # Clause
    " ",  # Word
    "",  # Character
]


class FinancialChunker:
    """
    Chunker optimized for financial documents.
    
    Features:
    - Financial-aware separators
    - Configurable chunk size and overlap
    - Metadata preservation
    - Special handling for tables and lists
    """
    
    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> None:
        settings = get_settings()
        
        self.chunk_size = chunk_size or settings.rag.chunk_size
        self.chunk_overlap = chunk_overlap or settings.rag.chunk_overlap
        
        self._splitter = RecursiveCharacterTextSplitter(
            separators=FINANCIAL_SEPARATORS,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            is_separator_regex=False,
        )
    
    def chunk_text(
        self,
        text: str,
        metadata: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Split text into chunks with metadata.
        
        Args:
            text: Full document text
            metadata: Base metadata to attach to all chunks
            
        Returns:
            List of chunk dictionaries with text and metadata
        """
        if not text or not text.strip():
            return []
        
        # Clean the text
        text = self._clean_text(text)
        
        # Split into chunks
        chunks = self._splitter.split_text(text)
        
        logger.debug(
            "Chunked document",
            total_length=len(text),
            num_chunks=len(chunks),
            avg_chunk_size=sum(len(c) for c in chunks) / len(chunks) if chunks else 0,
        )
        
        # Create chunk records with metadata
        base_metadata = metadata or {}
        chunk_records = []
        
        for i, chunk_text in enumerate(chunks):
            chunk_metadata = {
                **base_metadata,
                "chunk_index": i,
                "chunk_count": len(chunks),
                "chunk_size": len(chunk_text),
            }
            
            # Extract any section headers present in chunk
            section = self._extract_section_header(chunk_text)
            if section:
                chunk_metadata["section"] = section
            
            chunk_records.append({
                "text": chunk_text,
                "metadata": chunk_metadata,
            })
        
        return chunk_records
    
    def _clean_text(self, text: str) -> str:
        """Clean text for better chunking."""
        # Remove excessive whitespace
        lines = text.split("\n")
        cleaned_lines = []
        
        prev_empty = False
        for line in lines:
            line = line.rstrip()
            is_empty = not line.strip()
            
            # Collapse multiple empty lines into max 2
            if is_empty:
                if not prev_empty:
                    cleaned_lines.append("")
                    prev_empty = True
                elif len(cleaned_lines) < 2 or cleaned_lines[-2]:
                    cleaned_lines.append("")
            else:
                cleaned_lines.append(line)
                prev_empty = False
        
        return "\n".join(cleaned_lines)
    
    def _extract_section_header(self, text: str) -> str | None:
        """Extract section header from chunk if present."""
        lines = text.strip().split("\n")
        if not lines:
            return None
        
        first_line = lines[0].strip()
        
        # Check for markdown headers
        if first_line.startswith("#"):
            return first_line.lstrip("#").strip()
        
        # Check for common financial section headers
        financial_headers = [
            "revenue", "income", "expenses", "assets", "liabilities",
            "cash flow", "balance sheet", "earnings", "guidance",
            "risk factors", "management discussion", "financial highlights",
        ]
        
        first_line_lower = first_line.lower()
        for header in financial_headers:
            if header in first_line_lower:
                return first_line
        
        return None


class EarningsCallChunker(FinancialChunker):
    """
    Specialized chunker for earnings call transcripts.
    
    Preserves speaker attribution and Q&A structure.
    """
    
    # Earnings call specific separators
    EARNINGS_SEPARATORS = [
        "\n\nOperator:",
        "\n\nQ:",
        "\n\nA:",
        "\n\n[Operator",
        "\n\nQuestion:",
        "\n\nAnswer:",
        *FINANCIAL_SEPARATORS,
    ]
    
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        
        self._splitter = RecursiveCharacterTextSplitter(
            separators=self.EARNINGS_SEPARATORS,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            is_separator_regex=False,
        )
    
    def chunk_text(
        self,
        text: str,
        metadata: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Chunk earnings call transcript with speaker detection."""
        chunks = super().chunk_text(text, metadata)
        
        # Add speaker detection
        for chunk in chunks:
            speaker = self._detect_speaker(chunk["text"])
            if speaker:
                chunk["metadata"]["speaker"] = speaker
            
            # Detect Q&A section
            if self._is_qa_section(chunk["text"]):
                chunk["metadata"]["section_type"] = "qa"
            else:
                chunk["metadata"]["section_type"] = "prepared_remarks"
        
        return chunks
    
    def _detect_speaker(self, text: str) -> str | None:
        """Detect speaker from chunk text."""
        lines = text.strip().split("\n")
        for line in lines[:3]:  # Check first few lines
            if ":" in line:
                speaker = line.split(":")[0].strip()
                # Filter out common non-speaker prefixes
                if speaker.lower() not in ["q", "a", "question", "answer"]:
                    return speaker
        return None
    
    def _is_qa_section(self, text: str) -> bool:
        """Check if chunk is from Q&A section."""
        qa_indicators = ["Q:", "A:", "Question:", "Answer:", "[Operator"]
        text_lower = text.lower()
        return any(ind.lower() in text_lower for ind in qa_indicators)


def get_chunker(document_type: str) -> FinancialChunker:
    """
    Get appropriate chunker for document type.
    
    Args:
        document_type: Type of document (earnings, 10k, 10q, news, etc.)
        
    Returns:
        Configured chunker instance
    """
    if document_type in ("earnings", "earnings_call", "transcript"):
        return EarningsCallChunker()
    
    return FinancialChunker()
