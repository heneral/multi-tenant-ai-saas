"""
PDF and document processing for text extraction and chunking
"""
from typing import List, Dict
import os
from pathlib import Path
import pypdf
import pdfplumber
from docx import Document as DocxDocument
from loguru import logger

from config import settings


class DocumentProcessor:
    """Process various document types and extract text"""
    
    def __init__(self):
        self.supported_formats = settings.allowed_file_types_list
    
    def extract_text_from_pdf(self, file_path: str) -> str:
        """
        Extract text from PDF file
        Uses pypdf as primary method, falls back to pdfplumber if needed
        """
        try:
            # Try pypdf first
            text = ""
            with open(file_path, 'rb') as file:
                pdf_reader = pypdf.PdfReader(file)
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            # If pypdf didn't extract much text, try pdfplumber
            if len(text.strip()) < 100:
                logger.info("pypdf extracted minimal text, trying pdfplumber")
                text = ""
                with pdfplumber.open(file_path) as pdf:
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
            
            return text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting text from PDF {file_path}: {e}")
            raise
    
    def extract_text_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX file"""
        try:
            doc = DocxDocument(file_path)
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            return text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting text from DOCX {file_path}: {e}")
            raise
    
    def extract_text_from_txt(self, file_path: str) -> str:
        """Extract text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read().strip()
        
        except Exception as e:
            logger.error(f"Error reading TXT file {file_path}: {e}")
            raise
    
    def extract_text(self, file_path: str, file_type: str) -> str:
        """
        Extract text from document based on file type
        
        Args:
            file_path: Path to the document
            file_type: Type of file (pdf, docx, txt)
        
        Returns:
            Extracted text content
        """
        if file_type == "pdf":
            return self.extract_text_from_pdf(file_path)
        elif file_type == "docx":
            return self.extract_text_from_docx(file_path)
        elif file_type == "txt":
            return self.extract_text_from_txt(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
    
    def chunk_text(
        self,
        text: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> List[str]:
        """
        Split text into overlapping chunks
        
        Args:
            text: Text to chunk
            chunk_size: Maximum size of each chunk (in characters)
            chunk_overlap: Number of overlapping characters between chunks
        
        Returns:
            List of text chunks
        """
        if not text:
            return []
        
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            # Calculate end position
            end = start + chunk_size
            
            # If this is not the last chunk, try to break at sentence boundary
            if end < text_length:
                # Look for sentence endings (., !, ?) within the last 100 chars
                last_part = text[max(start, end - 100):end]
                sentence_endings = ['.', '!', '?', '\n']
                
                best_break = -1
                for ending in sentence_endings:
                    pos = last_part.rfind(ending)
                    if pos > best_break:
                        best_break = pos
                
                if best_break != -1:
                    end = max(start, end - 100) + best_break + 1
            
            # Extract chunk
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Move start position with overlap
            start = end - chunk_overlap
            if start <= chunks[-1][:chunk_overlap].__len__() if chunks else 0:
                start = end
        
        return chunks
    
    def process_document(
        self,
        file_path: str,
        file_type: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> Dict[str, any]:
        """
        Process document: extract text and create chunks
        
        Args:
            file_path: Path to document
            file_type: Type of file
            chunk_size: Size of text chunks
            chunk_overlap: Overlap between chunks
        
        Returns:
            Dictionary with text, chunks, and metadata
        """
        logger.info(f"Processing document: {file_path}")
        
        # Extract text
        text = self.extract_text(file_path, file_type)
        
        # Create chunks
        chunks = self.chunk_text(text, chunk_size, chunk_overlap)
        
        # Get file metadata
        file_stats = os.stat(file_path)
        
        result = {
            "text": text,
            "chunks": chunks,
            "chunk_count": len(chunks),
            "character_count": len(text),
            "word_count": len(text.split()),
            "file_size": file_stats.st_size,
            "file_name": os.path.basename(file_path)
        }
        
        logger.info(
            f"Document processed: {result['chunk_count']} chunks, "
            f"{result['word_count']} words, {result['character_count']} characters"
        )
        
        return result


# Create singleton instance
document_processor = DocumentProcessor()
