"""
PDF Text Extraction Module
Extracts text from MSA PDF documents
"""

import PyPDF2
import pdfplumber
from typing import List, Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PDFExtractor:
    """Extract text from PDF documents with multiple fallback methods"""
    
    def __init__(self, prefer_pdfplumber: bool = True):
        """
        Initialize PDF extractor
        
        Args:
            prefer_pdfplumber: Use pdfplumber first (better for tables), else PyPDF2
        """
        self.prefer_pdfplumber = prefer_pdfplumber
    
    def extract_text(self, pdf_path: str) -> Dict[str, any]:
        """
        Extract text from PDF with metadata
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dictionary with 'text', 'pages', 'metadata', and 'page_texts'
        """
        result = {
            'text': '',
            'pages': 0,
            'metadata': {},
            'page_texts': []
        }
        
        # Try pdfplumber first (better for structured content)
        if self.prefer_pdfplumber:
            try:
                result = self._extract_with_pdfplumber(pdf_path)
                if result['text'].strip():
                    logger.info(f"Successfully extracted text using pdfplumber from {pdf_path}")
                    return result
            except Exception as e:
                logger.warning(f"pdfplumber extraction failed: {e}, trying PyPDF2")
        
        # Fallback to PyPDF2
        try:
            result = self._extract_with_pypdf2(pdf_path)
            logger.info(f"Successfully extracted text using PyPDF2 from {pdf_path}")
        except Exception as e:
            logger.error(f"Both extraction methods failed: {e}")
            raise Exception(f"Failed to extract text from PDF: {e}")
        
        return result
    
    def _extract_with_pdfplumber(self, pdf_path: str) -> Dict[str, any]:
        """Extract using pdfplumber (better for tables and structured content)"""
        text = ""
        page_texts = []
        metadata = {}
        
        with pdfplumber.open(pdf_path) as pdf:
            metadata = pdf.metadata or {}
            
            for page_num, page in enumerate(pdf.pages):
                page_text = page.extract_text()
                if page_text:
                    text += f"\n--- Page {page_num + 1} ---\n{page_text}\n"
                    page_texts.append({
                        'page_number': page_num + 1,
                        'text': page_text
                    })
        
        return {
            'text': text,
            'pages': len(page_texts),
            'metadata': metadata,
            'page_texts': page_texts
        }
    
    def _extract_with_pypdf2(self, pdf_path: str) -> Dict[str, any]:
        """Extract using PyPDF2 (fallback method)"""
        text = ""
        page_texts = []
        metadata = {}
        
        with open(pdf_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            metadata = reader.metadata or {}
            
            for page_num, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text:
                    text += f"\n--- Page {page_num + 1} ---\n{page_text}\n"
                    page_texts.append({
                        'page_number': page_num + 1,
                        'text': page_text
                    })
        
        return {
            'text': text,
            'pages': len(page_texts),
            'metadata': metadata,
            'page_texts': page_texts
        }
    
    def extract_section(self, pdf_path: str, start_page: Optional[int] = None, 
                       end_page: Optional[int] = None) -> str:
        """
        Extract text from specific pages
        
        Args:
            pdf_path: Path to PDF file
            start_page: Starting page number (1-indexed)
            end_page: Ending page number (1-indexed)
            
        Returns:
            Extracted text from specified pages
        """
        result = self.extract_text(pdf_path)
        
        if start_page is None and end_page is None:
            return result['text']
        
        start_idx = (start_page - 1) if start_page else 0
        end_idx = end_page if end_page else len(result['page_texts'])
        
        selected_pages = result['page_texts'][start_idx:end_idx]
        return "\n\n".join([page['text'] for page in selected_pages])


