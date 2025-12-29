"""
MSA Type Detection Module
Auto-detects the type of MSA document based on content analysis
"""

import re
from typing import Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MSAType(str):
    """MSA Type enumeration"""
    SAAS_SUBSCRIPTION = "SaaS Subscription"
    PROFESSIONAL_SERVICES = "Professional Services"
    HYBRID = "Hybrid"
    OTHER = "Other"


class MSATypeDetector:
    """Detect MSA type from document content"""
    
    # Keywords and patterns for each MSA type
    TYPE_INDICATORS = {
        MSAType.SAAS_SUBSCRIPTION: {
            'keywords': ['subscription', 'saas', 'software as a service', 'license', 
                        'credits', 'usage-based', 'per user', 'seat', 'annual commitment',
                        'recurring', 'monthly subscription', 'annual subscription'],
            'patterns': [r'subscription\s+period', r'\$\d+.*per\s+(user|month|year)',
                        r'annual\s+commitment', r'software\s+license']
        },
        MSAType.PROFESSIONAL_SERVICES: {
            'keywords': ['statement of work', 'sow', 'project', 'deliverable', 'milestone',
                        'consulting', 'professional services', 'implementation', 'hours',
                        'time and materials', 'fixed fee', 'not-to-exceed'],
            'patterns': [r'statement\s+of\s+work', r'project\s+overview', r'deliverable',
                       r'fixed\s+fee', r'time\s+and\s+materials']
        },
        MSAType.HYBRID: {
            'keywords': ['subscription', 'professional services', 'sow', 'deliverable',
                        'implementation', 'ongoing support'],
            'patterns': []
        }
    }
    
    def detect_type(self, text: str) -> Dict[str, any]:
        """
        Detect MSA type from document text
        
        Args:
            text: Full or filtered text from MSA document
            
        Returns:
            Dictionary with detected type, confidence, and reasoning
        """
        text_lower = text.lower()
        scores = {}
        
        # Calculate scores for each type
        for msa_type, indicators in self.TYPE_INDICATORS.items():
            score = 0.0
            
            # Check keywords
            for keyword in indicators['keywords']:
                count = len(re.findall(r'\b' + re.escape(keyword) + r'\b', text_lower))
                score += min(count * 0.2, 1.0)  # Cap contribution per keyword
            
            # Check patterns
            for pattern in indicators['patterns']:
                if re.search(pattern, text_lower, re.IGNORECASE):
                    score += 0.5
            
            scores[msa_type] = score
        
        # Special handling for Hybrid type
        # If both SaaS and Professional Services indicators are strong, it's likely Hybrid
        if (scores.get(MSAType.SAAS_SUBSCRIPTION, 0) > 2.0 and 
            scores.get(MSAType.PROFESSIONAL_SERVICES, 0) > 2.0):
            scores[MSAType.HYBRID] = max(scores.get(MSAType.HYBRID, 0), 3.0)
        
        # Find highest scoring type
        if not scores or max(scores.values()) == 0:
            detected_type = MSAType.OTHER
            confidence = 0.0
        else:
            detected_type = max(scores, key=scores.get)
            max_score = scores[detected_type]
            total_score = sum(scores.values())
            confidence = min(max_score / total_score if total_score > 0 else 0, 1.0)
        
        # Generate reasoning
        reasoning = self._generate_reasoning(detected_type, scores, text_lower)
        
        logger.info(f"Detected MSA type: {detected_type} (confidence: {confidence:.2f})")
        
        return {
            'type': detected_type,
            'confidence': confidence,
            'scores': scores,
            'reasoning': reasoning
        }
    
    def _generate_reasoning(self, detected_type: str, scores: Dict[str, float], 
                          text_lower: str) -> str:
        """Generate human-readable reasoning for type detection"""
        if detected_type == MSAType.OTHER:
            return "No clear indicators found. Document may be a standard MSA template."
        
        reasons = []
        
        if detected_type == MSAType.SAAS_SUBSCRIPTION:
            if 'subscription' in text_lower:
                reasons.append("Contains subscription-related terms")
            if 'credits' in text_lower or 'usage' in text_lower:
                reasons.append("Mentions usage-based pricing (credits/usage)")
            if 'annual commitment' in text_lower:
                reasons.append("Includes annual commitment structure")
        
        elif detected_type == MSAType.PROFESSIONAL_SERVICES:
            if 'statement of work' in text_lower or 'sow' in text_lower:
                reasons.append("References Statement of Work (SOW)")
            if 'deliverable' in text_lower:
                reasons.append("Mentions deliverables and milestones")
            if 'project' in text_lower:
                reasons.append("Contains project-based language")
        
        elif detected_type == MSAType.HYBRID:
            reasons.append("Contains both subscription and professional services elements")
            if 'subscription' in text_lower:
                reasons.append("- Subscription components detected")
            if 'sow' in text_lower or 'deliverable' in text_lower:
                reasons.append("- Professional services components detected")
        
        return "; ".join(reasons) if reasons else "Based on document structure and content analysis"



