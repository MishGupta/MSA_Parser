"""
NLP Filtering Module
Filters and extracts relevant sections from MSA documents using NLP
to reduce token usage and cost before sending to LLM
"""

import re
from typing import List, Dict, Set, Optional
import logging

try:
    import spacy
    from spacy.lang.en.stop_words import STOP_WORDS
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False
    logging.warning("spaCy not available. Install with: python -m spacy download en_core_web_sm")

try:
    import nltk
    from nltk.tokenize import sent_tokenize, word_tokenize
    from nltk.corpus import stopwords
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False
    logging.warning("NLTK not available. Using basic regex filtering.")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NLPFilter:
    """Filter and extract relevant sections from MSA documents"""
    
    # Keywords for relevant sections
    RELEVANT_KEYWORDS = {
        'pricing': ['price', 'pricing', 'cost', 'fee', 'payment', 'amount', 'currency', 
                   'subscription', 'annual', 'monthly', 'quarterly', 'commitment', 'tcv'],
        'terms': ['term', 'period', 'start date', 'end date', 'duration', 'months', 'years',
                 'effective date', 'expiration', 'renewal'],
        'products': ['product', 'service', 'sku', 'item', 'deliverable', 'capacity', 'unit',
                    'credits', 'storage', 'transfer', 'region'],
        'payment': ['payment terms', 'net 30', 'net 60', 'invoice', 'billing', 'schedule',
                   'quarterly', 'monthly', 'annual'],
        'parties': ['party', 'customer', 'client', 'vendor', 'supplier', 'signature', 'signatory',
                   'name', 'title', 'company', 'inc.', 'llc', 'corporation'],
        'special': ['special terms', 'conditions', 'exceptions', 'carve-out', 'liability cap',
                   'warranty', 'indemnification'],
        'renewal': ['renewal', 'auto-renewal', 'renew', 'extension', 'notice period', 
                   'termination notice'],
        'termination': ['termination', 'terminate', 'cancel', 'cancellation', 'expiration',
                       'end of term', 'early termination'],
        'sla': ['sla', 'service level', 'uptime', 'availability', 'performance', 'response time',
               'downtime', 'guarantee'],
        'compliance': ['compliance', 'soc2', 'gdpr', 'hipaa', 'iso', 'certification', 
                      'audit', 'security', 'data protection', 'privacy']
    }
    
    # Keywords for irrelevant sections (to filter out)
    IRRELEVANT_KEYWORDS = {
        'boilerplate': ['whereas', 'now therefore', 'in witness whereof', 'general provisions',
                       'miscellaneous', 'entire agreement', 'governing law'],
        'legal_jargon': ['herein', 'thereof', 'hereto', 'aforesaid', 'pursuant to'],
        'templates': ['template', 'example', 'sample', 'fill in', 'blank', '___']
    }
    
    def __init__(self, use_spacy: bool = True):
        """
        Initialize NLP filter
        
        Args:
            use_spacy: Use spaCy for advanced NLP (requires model download)
        """
        self.use_spacy = use_spacy and SPACY_AVAILABLE
        self.nlp = None
        
        if self.use_spacy:
            try:
                self.nlp = spacy.load("en_core_web_sm")
                logger.info("Loaded spaCy model: en_core_web_sm")
            except OSError:
                logger.warning("spaCy model not found. Install with: python -m spacy download en_core_web_sm")
                self.use_spacy = False
        
        if NLTK_AVAILABLE:
            try:
                nltk.data.find('tokenizers/punkt')
                nltk.data.find('corpora/stopwords')
            except LookupError:
                logger.warning("NLTK data not found. Downloading...")
                nltk.download('punkt', quiet=True)
                nltk.download('stopwords', quiet=True)
    
    def filter_relevant_sections(self, text: str, min_relevance_score: float = 0.25) -> Dict[str, any]:
        """
        Filter text to extract only relevant sections for MSA extraction
        
        Args:
            text: Full text from MSA document
            min_relevance_score: Minimum score (0-1) for section to be included
            
        Returns:
            Dictionary with filtered text, sections, and metadata
        """
        # Split into sections (by page markers or paragraphs)
        sections = self._split_into_sections(text)
        
        # Score each section for relevance
        scored_sections = []
        for section in sections:
            score = self._calculate_relevance_score(section)
            if score >= min_relevance_score:
                scored_sections.append({
                    'text': section,
                    'score': score,
                    'length': len(section)
                })
        
        # Sort by relevance score (highest first)
        scored_sections.sort(key=lambda x: x['score'], reverse=True)
        
        # Combine top relevant sections
        filtered_text = "\n\n".join([s['text'] for s in scored_sections])
        
        # Calculate reduction stats
        original_length = len(text)
        filtered_length = len(filtered_text)
        reduction_percent = ((original_length - filtered_length) / original_length * 100) if original_length > 0 else 0
        
        logger.info(f"Filtered text: {original_length} -> {filtered_length} chars "
                   f"({reduction_percent:.1f}% reduction)")
        
        return {
            'filtered_text': filtered_text,
            'sections': scored_sections,
            'original_length': original_length,
            'filtered_length': filtered_length,
            'reduction_percent': reduction_percent,
            'num_sections': len(scored_sections)
        }
    
    def _split_into_sections(self, text: str) -> List[str]:
        """Split text into logical sections"""
        sections = []
        
        # Split by page markers
        page_splits = re.split(r'---\s*Page\s+\d+\s*---', text, flags=re.IGNORECASE)
        
        for page_text in page_splits:
            # Further split by double newlines (paragraphs)
            paragraphs = re.split(r'\n\s*\n', page_text.strip())
            
            # Combine small paragraphs into larger sections
            current_section = ""
            for para in paragraphs:
                para = para.strip()
                if not para:
                    continue
                
                # If paragraph is substantial, add as separate section
                if len(para) > 200:
                    if current_section:
                        sections.append(current_section.strip())
                        current_section = ""
                    sections.append(para)
                else:
                    # Accumulate smaller paragraphs
                    current_section += "\n\n" + para if current_section else para
            
            if current_section:
                sections.append(current_section.strip())
        
        return [s for s in sections if s.strip()]
    
    def _calculate_relevance_score(self, text: str) -> float:
        """
        Calculate relevance score for a text section (0-1)
        Higher score = more relevant for MSA extraction
        """
        text_lower = text.lower()
        score = 0.0
        max_score = 0.0
        
        # Check for relevant keywords
        for category, keywords in self.RELEVANT_KEYWORDS.items():
            category_score = 0.0
            for keyword in keywords:
                # Count occurrences (case-insensitive)
                count = len(re.findall(r'\b' + re.escape(keyword) + r'\b', text_lower))
                if count > 0:
                    category_score += min(count * 0.1, 0.3)  # Cap per keyword
            
            score += min(category_score, 0.5)  # Cap per category
            max_score += 0.5
        
        # Penalize irrelevant sections
        for category, keywords in self.IRRELEVANT_KEYWORDS.items():
            for keyword in keywords:
                count = len(re.findall(r'\b' + re.escape(keyword) + r'\b', text_lower))
                if count > 0:
                    score -= min(count * 0.05, 0.2)  # Penalty
        
        # Normalize score
        if max_score > 0:
            score = max(0.0, min(1.0, score / max_score))
        
        # Boost score for sections with structured data (tables, forms)
        if self._has_structured_data(text):
            score = min(1.0, score + 0.2)
        
        return score
    
    def _has_structured_data(self, text: str) -> bool:
        """Check if text contains structured data (tables, forms, key-value pairs)"""
        # Look for patterns like "Field: Value", "Field Value", or table-like structures
        patterns = [
            r'\w+\s*:\s*\w+',  # Key: Value
            r'\$\s*\d+',  # Currency amounts
            r'\d+\s*(months?|years?|days?)',  # Time periods
            r'net\s+\d+',  # Payment terms
            r'[A-Z]{2,}\s+[A-Z]{2,}',  # Acronyms/company names
        ]
        
        for pattern in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        
        return False
    
    def extract_key_phrases(self, text: str, top_n: int = 20) -> List[str]:
        """Extract key phrases from text (for debugging/analysis)"""
        if self.use_spacy and self.nlp:
            doc = self.nlp(text)
            # Extract noun phrases
            phrases = [chunk.text for chunk in doc.noun_chunks]
            return phrases[:top_n]
        else:
            # Simple extraction using regex
            sentences = sent_tokenize(text) if NLTK_AVAILABLE else text.split('.')
            return sentences[:top_n]

