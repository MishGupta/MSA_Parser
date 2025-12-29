"""
Change Detection Module
Detects changes in MSA documents using text diff and section-aware parsing
"""

import os
import json
import hashlib
import difflib
import re
import logging
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime

from pdf_extractor import PDFExtractor
from nlp_filter import NLPFilter
from msa_type_detector import MSATypeDetector

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ChangeDetector:
    """Detects changes in MSA documents and determines if re-parsing is needed"""
    
    # Critical sections that always trigger full parse if changed
    CRITICAL_SECTIONS = [
        "term_and_pricing",
        "payment_terms",
        "products_services",
        "special_terms"
    ]
    
    def __init__(self, storage_dir: str = "storage"):
        """
        Initialize change detector
        
        Args:
            storage_dir: Directory for storing extracted data
        """
        self.storage_dir = storage_dir
        self.extracted_dir = os.path.join(storage_dir, "extracted")
        self.metadata_dir = os.path.join(storage_dir, "metadata")
        
        # Create directories
        os.makedirs(self.extracted_dir, exist_ok=True)
        os.makedirs(self.metadata_dir, exist_ok=True)
        
        # Initialize components
        self.pdf_extractor = PDFExtractor()
        self.nlp_filter = NLPFilter()
        self.type_detector = MSATypeDetector()
    
    def get_pdf_hash(self, pdf_path: str) -> str:
        """Calculate SHA256 hash of PDF file"""
        with open(pdf_path, 'rb') as f:
            return hashlib.sha256(f.read()).hexdigest()
    
    def normalize_text(self, text: str) -> str:
        """
        Normalize text for comparison (remove formatting differences)
        
        Steps:
        1. Remove extra whitespace
        2. Normalize line breaks
        3. Remove page markers
        4. Remove headers/footers (basic detection)
        """
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Normalize line breaks
        text = re.sub(r'\r\n|\r', '\n', text)
        
        # Remove page markers
        text = re.sub(r'---\s*Page\s+\d+\s*---', '', text, flags=re.IGNORECASE)
        text = re.sub(r'Page\s+\d+', '', text, flags=re.IGNORECASE)
        
        # Remove common headers/footers (basic detection)
        # This is a simple approach - can be enhanced
        lines = text.split('\n')
        filtered_lines = []
        for line in lines:
            # Skip very short lines that might be headers/footers
            if len(line.strip()) > 3:
                filtered_lines.append(line)
        
        return '\n'.join(filtered_lines).strip()
    
    def detect_sections(self, text: str) -> Dict[str, List[Tuple[int, int]]]:
        """
        Detect sections in text using NLP filter's section detection
        
        Returns:
            Dictionary mapping section names to (start, end) character positions
        """
        sections = {}
        
        # Use NLP filter to identify relevant sections
        filter_result = self.nlp_filter.filter_relevant_sections(text)
        filtered_text = filter_result.get('filtered_text', '')
        
        # Section keywords (based on NLP filter's keywords)
        section_keywords = {
            "term_and_pricing": [
                r'\bterm\b', r'\bpricing\b', r'\bsubscription\s+period\b',
                r'\bannual\s+commitment\b', r'\btotal\s+contract\s+value\b'
            ],
            "payment_terms": [
                r'\bpayment\s+terms\b', r'\bpayment\s+schedule\b',
                r'\bnet\s+\d+\b', r'\binvoice\b'
            ],
            "products_services": [
                r'\bproduct\b', r'\bservice\b', r'\bcredits\b',
                r'\bcapacity\b', r'\bstorage\b'
            ],
            "parties": [
                r'\bparties\b', r'\bcustomer\b', r'\bvendor\b',
                r'\bcontact\b', r'\bcompany\b'
            ],
            "special_terms": [
                r'\bspecial\s+terms\b', r'\bliability\b', r'\bdata\s+residency\b',
                r'\btermination\b', r'\bsla\b'
            ]
        }
        
        # Find section boundaries
        text_lower = text.lower()
        for section_name, patterns in section_keywords.items():
            positions = []
            for pattern in patterns:
                for match in re.finditer(pattern, text_lower, re.IGNORECASE):
                    # Get context around match (approximate section)
                    start = max(0, match.start() - 500)  # 500 chars before
                    end = min(len(text), match.end() + 2000)  # 2000 chars after
                    positions.append((start, end))
            
            if positions:
                # Merge overlapping positions
                positions.sort()
                merged = []
                for start, end in positions:
                    if merged and start <= merged[-1][1]:
                        merged[-1] = (merged[-1][0], max(merged[-1][1], end))
                    else:
                        merged.append((start, end))
                sections[section_name] = merged
        
        return sections
    
    def detect_table_structure_changes(self, old_text: str, new_text: str) -> bool:
        """
        Detect if table structure changed (columns, headers, layout)
        
        Returns:
            True if table structure changed, False otherwise
        """
        # Simple table detection using regex
        table_pattern = r'\|.*\|'  # Basic table pattern
        
        old_tables = re.findall(table_pattern, old_text)
        new_tables = re.findall(table_pattern, new_text)
        
        if not old_tables and not new_tables:
            return False  # No tables found
        
        if len(old_tables) != len(new_tables):
            return True  # Different number of tables
        
        # Compare table headers (first row of each table)
        for old_table, new_table in zip(old_tables[:5], new_tables[:5]):  # Check first 5 tables
            old_header = old_table.split('|')[1:3] if '|' in old_table else []
            new_header = new_table.split('|')[1:3] if '|' in new_table else []
            
            if old_header != new_header:
                return True  # Headers changed
        
        return False
    
    def compare_texts(self, old_text: str, new_text: str) -> Dict[str, Any]:
        """
        Compare two texts and identify changes
        
        Returns:
            Dictionary with change information
        """
        # Normalize both texts
        old_normalized = self.normalize_text(old_text)
        new_normalized = self.normalize_text(new_text)
        
        # Check if identical after normalization
        if old_normalized == new_normalized:
            return {
                "changed": False,
                "normalized_identical": True,
                "reason": "Text identical after normalization (formatting only)"
            }
        
        # Calculate similarity
        similarity = difflib.SequenceMatcher(None, old_normalized, new_normalized).ratio()
        
        # Find differences
        diff = list(difflib.unified_diff(
            old_normalized.splitlines(keepends=True),
            new_normalized.splitlines(keepends=True),
            lineterm=''
        ))
        
        # Count changed lines
        changed_lines = [line for line in diff if line.startswith(('+', '-')) and not line.startswith(('+++', '---'))]
        changed_count = len(changed_lines)
        
        # Detect sections in both texts
        old_sections = self.detect_sections(old_text)
        new_sections = self.detect_sections(new_text)
        
        # Map changes to sections
        changed_sections = set()
        for line in changed_lines:
            # Simple heuristic: check which section the change belongs to
            for section_name, positions in new_sections.items():
                # This is simplified - in practice, need to map line numbers to positions
                changed_sections.add(section_name)
        
        # Check for table structure changes
        table_structure_changed = self.detect_table_structure_changes(old_text, new_text)
        
        return {
            "changed": True,
            "normalized_identical": False,
            "similarity": similarity,
            "changed_lines_count": changed_count,
            "changed_sections": list(changed_sections),
            "table_structure_changed": table_structure_changed,
            "old_sections": old_sections,
            "new_sections": new_sections
        }
    
    def should_parse_full(self, comparison_result: Dict[str, Any]) -> bool:
        """
        Determine if full document parsing is needed
        
        Decision logic:
        - Table structure changed → Full parse
        - 3+ sections changed → Full parse
        - 10+ pages changed (approximate) → Full parse
        - Critical section changed → Full parse
        """
        if not comparison_result.get("changed", True):
            return False  # No changes, don't parse
        
        # Table structure changed
        if comparison_result.get("table_structure_changed", False):
            logger.info("Table structure changed → Full parse needed")
            return True
        
        # Too many sections changed
        changed_sections = comparison_result.get("changed_sections", [])
        if len(changed_sections) >= 3:
            logger.info(f"{len(changed_sections)} sections changed → Full parse needed")
            return True
        
        # Critical section changed (even if only 1)
        if any(section in changed_sections for section in self.CRITICAL_SECTIONS):
            logger.info("Critical section changed → Full parse needed")
            return True
        
        # Approximate page count (rough estimate: ~3000 chars per page)
        changed_lines = comparison_result.get("changed_lines_count", 0)
        estimated_pages = changed_lines / 50  # Rough estimate
        if estimated_pages >= 10:
            logger.info(f"~{estimated_pages:.1f} pages changed → Full parse needed")
            return True
        
        return False  # Partial parse sufficient
    
    def get_changed_sections_with_context(self, old_text: str, new_text: str, 
                                         comparison_result: Dict[str, Any],
                                         context_pages: int = 2) -> List[Dict[str, Any]]:
        """
        Extract changed sections with context for partial parsing
        
        Args:
            old_text: Old text
            new_text: New text
            comparison_result: Result from compare_texts
            context_pages: Number of pages context (before/after)
            
        Returns:
            List of changed sections with context
        """
        changed_sections_list = []
        changed_sections = comparison_result.get("changed_sections", [])
        new_sections = comparison_result.get("new_sections", {})
        
        # Approximate chars per page
        chars_per_page = 3000
        context_chars = context_pages * chars_per_page
        
        for section_name in changed_sections:
            if section_name not in new_sections:
                continue
            
            # Get section positions
            positions = new_sections[section_name]
            if not positions:
                continue
            
            # Get first and last position for this section
            section_start = min(pos[0] for pos in positions)
            section_end = max(pos[1] for pos in positions)
            
            # Add context
            context_start = max(0, section_start - context_chars)
            context_end = min(len(new_text), section_end + context_chars)
            
            # Extract section with context
            section_text = new_text[context_start:context_end]
            
            changed_sections_list.append({
                "section_name": section_name,
                "section_text": section_text,
                "start_pos": context_start,
                "end_pos": context_end,
                "context_before": context_start > 0,
                "context_after": context_end < len(new_text)
            })
        
        return changed_sections_list
    
    def load_stored_extraction(self, pdf_hash: str) -> Optional[Dict[str, Any]]:
        """Load stored extraction from JSON file"""
        json_path = os.path.join(self.extracted_dir, f"{pdf_hash}.json")
        if not os.path.exists(json_path):
            return None
        
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load stored extraction: {e}")
            return None
    
    def save_extraction(self, pdf_hash: str, extraction: Dict[str, Any]) -> bool:
        """Save extraction to JSON file"""
        json_path = os.path.join(self.extracted_dir, f"{pdf_hash}.json")
        
        try:
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(extraction, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved extraction to {json_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to save extraction: {e}")
            return False
    
    def save_metadata(self, pdf_hash: str, pdf_path: str, extraction: Dict[str, Any]) -> bool:
        """
        Save metadata about extraction
        
        IMPORTANT: We store the PDF path so we can extract old text later for comparison
        (We don't save .txt files, but we can extract from stored PDF when needed)
        """
        meta_path = os.path.join(self.metadata_dir, f"{pdf_hash}.meta")
        
        metadata = {
            "pdf_hash": pdf_hash,
            "pdf_path": pdf_path,  # Store path so we can extract old text later
            "pdf_name": os.path.basename(pdf_path),
            "extracted_at": datetime.now().isoformat(),
            "extraction_model": "Mistral-7B",
            "version": 1
        }
        
        try:
            with open(meta_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            logger.error(f"Failed to save metadata: {e}")
            return False
    
    def check_for_changes(self, pdf_path: str, new_text: Optional[str] = None) -> Dict[str, Any]:
        """
        Check if document has changed and determine parsing strategy
        
        Args:
            pdf_path: Path to PDF file
            new_text: Extracted text from new PDF (if already extracted, saves time)
            
        Returns:
            Dictionary with:
            - changed: bool
            - needs_full_parse: bool
            - stored_extraction: Dict (if found)
            - comparison_result: Dict (change details)
            - changed_sections: List (for partial parsing)
            - old_text: str (for comparison, extracted from stored PDF if available)
        """
        pdf_hash = self.get_pdf_hash(pdf_path)
        
        # Check if stored extraction exists
        stored_extraction = self.load_stored_extraction(pdf_hash)
        
        if not stored_extraction:
            # No stored version - need to parse
            return {
                "changed": True,
                "needs_full_parse": True,
                "stored_extraction": None,
                "reason": "No stored version found"
            }
        
        # Extract text from new PDF (in memory, not saved to .txt file)
        if new_text is None:
            logger.info("Extracting text from PDF for comparison...")
            pdf_result = self.pdf_extractor.extract_text(pdf_path)
            new_text = pdf_result['text']
        
        # Get old text from stored PDF path (if available in metadata)
        old_text = None
        metadata_path = os.path.join(self.metadata_dir, f"{pdf_hash}.meta")
        if os.path.exists(metadata_path):
            try:
                with open(metadata_path, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                    old_pdf_path = metadata.get("pdf_path")
                    if old_pdf_path and os.path.exists(old_pdf_path):
                        # Extract old text from stored PDF (in memory)
                        logger.info("Extracting text from stored PDF for comparison...")
                        old_pdf_result = self.pdf_extractor.extract_text(old_pdf_path)
                        old_text = old_pdf_result['text']
            except Exception as e:
                logger.warning(f"Could not load old text from metadata: {e}")
        
        if old_text is None:
            # Can't compare texts - assume changed and do full parse
            logger.warning("Cannot compare texts (old PDF not available). Doing full parse.")
            return {
                "changed": True,
                "needs_full_parse": True,
                "stored_extraction": stored_extraction,
                "reason": "Old text not available for comparison"
            }
        
        # Compare texts
        logger.info("Comparing texts to detect changes...")
        comparison_result = self.compare_texts(old_text, new_text)
        
        if not comparison_result.get("changed", True):
            # No changes detected - use stored extraction
            return {
                "changed": False,
                "needs_full_parse": False,
                "stored_extraction": stored_extraction,
                "comparison_result": comparison_result,
                "reason": "No changes detected (formatting only)"
            }
        
        # Changes detected - determine if full or partial parse needed
        needs_full_parse = self.should_parse_full(comparison_result)
        
        # Get changed sections with context (for partial parsing)
        changed_sections = []
        if not needs_full_parse:
            changed_sections = self.get_changed_sections_with_context(
                old_text, new_text, comparison_result
            )
        
        return {
            "changed": True,
            "needs_full_parse": needs_full_parse,
            "stored_extraction": stored_extraction,
            "comparison_result": comparison_result,
            "changed_sections": changed_sections,
            "reason": comparison_result.get("reason", "Changes detected")
        }

