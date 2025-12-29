"""
Post-processing module to extract decision-ready signals from LLM output.

This implements Layer 2 (Structured Facts) extraction:
- Header metadata extraction
- Numeric value extraction from special terms
- Term normalization
- Payment mechanics extraction
"""

import re
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class PostProcessor:
    """Post-processes LLM extraction to add missing decision-ready signals"""
    
    def __init__(self):
        self.date_patterns = [
            (r'(\d{1,2})/(\d{1,2})/(\d{4})', '%m/%d/%Y'),
            (r'(\d{4})-(\d{1,2})-(\d{1,2})', '%Y-%m-%d'),
            (r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(\d{4})', '%B %d, %Y'),
        ]
    
    def process(self, extracted_data: Dict[str, Any], raw_text: str = "") -> Dict[str, Any]:
        """
        Post-process extracted data to add missing decision-ready signals
        
        Args:
            extracted_data: Raw LLM extraction output
            raw_text: Original filtered text (for header extraction)
            
        Returns:
            Enhanced extraction with populated fields
        """
        enhanced = extracted_data.copy()
        
        # Store raw text for use in other methods (CRITICAL FIX for auto_renewal detection)
        enhanced["_raw_text"] = raw_text
        
        # 1. Remove deprecated fields
        enhanced = self._remove_deprecated_fields(enhanced)
        
        # 2. Split capacity fields (CRITICAL FIX)
        enhanced = self._split_capacity_fields(enhanced)
        
        # 3. Extract header metadata from raw text (ENHANCED - do this early)
        if raw_text:
            enhanced = self._extract_header_metadata(enhanced, raw_text)
        
        # 4. Normalize term periods
        enhanced = self._normalize_term_periods(enhanced)
        
        # 5. Extract numeric values from special terms
        enhanced = self._extract_special_term_values(enhanced)
        
        # 6. Extract payment mechanics (ENHANCED - extract payment_schedule, payment_terms_days, currency)
        enhanced = self._extract_payment_mechanics(enhanced)
        
        # 7. Structure termination_clauses and service_level_agreements
        enhanced = self._structure_clauses(enhanced)
        
        # 8. Calculate derived values
        enhanced = self._calculate_derived_values(enhanced)
        
        # 9. Calculate risk levels (rule-based, not LLM)
        enhanced = self._calculate_risk_levels(enhanced)
        
        # 10. Standardize term types (map variations to enum)
        enhanced = self._standardize_term_types(enhanced)
        
        # 11. Final metadata extraction from raw text (if still missing)
        if raw_text:
            enhanced = self._final_metadata_pass(enhanced, raw_text)
        
        return enhanced
    
    def _extract_header_metadata(self, data: Dict[str, Any], text: str) -> Dict[str, Any]:
        """Extract metadata from document header/first page - ENHANCED"""
        metadata = data.get("metadata", {})
        
        # Get first 3000 chars (expanded to catch more header info)
        header_text = text[:3000] if text else ""
        # Also check first 5000 chars for governing law
        extended_text = text[:5000] if text else ""
        
        # Extract agreement number - ENHANCED patterns
        if not metadata.get("agreement_number"):
            patterns = [
                r'MSA[-\s]?(\d{4}[-\s]?\w*[-\s]?\d+)',
                r'Agreement\s+(?:No\.?|Number|#)\s*:?\s*([A-Z0-9-]+)',
                r'Contract\s+#\s*([A-Z0-9-]+)',
                r'Agreement\s+ID[:\s]+([A-Z0-9-]+)',
                r'Document\s+Number[:\s]+([A-Z0-9-]+)',
                r'Agreement[:\s]+([A-Z]{2,}-\d{4}-\d+)',  # Pattern like "MSA-2024-001"
            ]
            for pattern in patterns:
                match = re.search(pattern, header_text, re.IGNORECASE)
                if match:
                    metadata["agreement_number"] = match.group(1).strip()
                    break
        
        # Extract effective date - ENHANCED patterns
        if not metadata.get("effective_date"):
            patterns = [
                r'Effective\s+Date\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
                r'Effective\s+Date\s*:?\s*(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(\d{4})',
                r'Effective\s*:?\s*(\d{4}-\d{2}-\d{2})',
                r'Effective\s+as\s+of\s+(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
                r'Effective\s+as\s+of\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(\d{4})',
                r'Commencement\s+Date\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
            ]
            for pattern in patterns:
                match = re.search(pattern, header_text, re.IGNORECASE)
                if match:
                    date_str = self._normalize_date(match.group(0))
                    if date_str:
                        metadata["effective_date"] = date_str
                        break
        
        # Extract execution date - ENHANCED patterns
        if not metadata.get("execution_date"):
            patterns = [
                r'Executed\s+(?:on|date)\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
                r'Signed\s+(?:on|date)\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
                r'Execution\s+Date\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
                r'Date\s+of\s+Execution\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
                r'Executed\s+this\s+(\d{1,2})\w+\s+day\s+of\s+(January|February|March|April|May|June|July|August|September|October|November|December)[,\s]+(\d{4})',
            ]
            for pattern in patterns:
                match = re.search(pattern, header_text, re.IGNORECASE)
                if match:
                    if len(match.groups()) == 3:  # "Executed this 1st day of January, 2024"
                        date_str = self._normalize_date(f"{match.group(2)} {match.group(1)}, {match.group(3)}")
                    else:
                        date_str = self._normalize_date(match.group(1))
                    if date_str:
                        metadata["execution_date"] = date_str
                        break
        
        # Extract governing law - ENHANCED patterns
        if not metadata.get("governing_law"):
            patterns = [
                r'governed\s+by\s+the\s+laws\s+of\s+([A-Z][A-Za-z\s,]+?)(?:\.|,|\n|;)',
                r'jurisdiction\s+of\s+([A-Z][A-Za-z\s,]+?)(?:\.|,|\n|;)',
                r'governed\s+by\s+([A-Z][A-Za-z\s,]+?)(?:\.|,|\n|;)',
                r'laws\s+of\s+the\s+State\s+of\s+([A-Z][A-Za-z\s]+?)(?:\.|,|\n|;)',
                r'laws\s+of\s+([A-Z][A-Za-z\s,]+?)(?:\.|,|\n|;)',
                r'State\s+of\s+([A-Z][A-Za-z\s]+?)(?:\s+shall\s+govern|\.|,|\n|;)',
            ]
            for pattern in patterns:
                match = re.search(pattern, extended_text, re.IGNORECASE)
                if match:
                    law_text = match.group(1).strip()
                    # Clean up common patterns
                    law_text = re.sub(r'\s+', ' ', law_text)  # Normalize whitespace
                    # Remove trailing common words
                    law_text = re.sub(r'\s+(USA|United States|US)$', '', law_text, flags=re.IGNORECASE)
                    if len(law_text) > 2 and len(law_text) < 100:  # Reasonable length
                        metadata["governing_law"] = law_text
                        break
        
        # Extract document version if missing
        if not metadata.get("document_version"):
            patterns = [
                r'Version\s+(\d+\.?\d*)',
                r'v\.?\s*(\d+\.?\d*)',
                r'Document\s+Version\s*:?\s*(\d+\.?\d*)',
            ]
            for pattern in patterns:
                match = re.search(pattern, header_text, re.IGNORECASE)
                if match:
                    metadata["document_version"] = match.group(1).strip()
                    break
        
        # Extract initial_term_months from text if missing (CRITICAL FIX)
        term_pricing = data.get("term_and_pricing") or data.get("term_pricing") or data.get("TERM_AND_PRICING", {})
        if not term_pricing.get("initial_term_months"):
            # Look for "initial term of X years" or "initial term of X months"
            # Handle typos like "three (2) years" - use the number in parentheses
            patterns = [
                r'initial\s+term\s+of\s+(?:three|four|five|six|seven|eight|nine|ten)\s*\((\d+)\)\s+years?',  # "three (2) years" → 2
                r'initial\s+term\s+of\s+(\d+)\s+years?',  # "initial term of 2 years"
                r'initial\s+term\s+of\s+(?:one|two|three|four|five|six|seven|eight|nine|ten)\s+years?',  # "initial term of two years"
                r'initial\s+term\s+of\s+(\d+)\s+months?',  # "initial term of 24 months"
                r'term\s+of\s+(?:three|four|five|six|seven|eight|nine|ten)\s*\((\d+)\)\s+years?',  # "term of three (2) years"
                r'term\s+of\s+(\d+)\s+years?',  # "term of 2 years"
            ]
            
            # Also check extended text (first 10000 chars) for term mentions
            extended_text = text[:10000] if text else ""
            
            for pattern in patterns:
                match = re.search(pattern, extended_text, re.IGNORECASE)
                if match:
                    # If pattern has parentheses group, use that (handles typos)
                    if len(match.groups()) > 0 and match.group(1):
                        years = int(match.group(1))
                    else:
                        # Extract number from word or digit
                        full_match = match.group(0)
                        # Try to extract number from word
                        word_to_num = {
                            "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10
                        }
                        for word, num in word_to_num.items():
                            if word in full_match.lower():
                                years = num
                                break
                        else:
                            # Try to extract digit
                            digit_match = re.search(r'(\d+)', full_match)
                            if digit_match:
                                years = int(digit_match.group(1))
                            else:
                                continue
                    
                    # Convert years to months
                    term_pricing["initial_term_months"] = years * 12
                    logger.info(f"Extracted initial_term_months = {term_pricing['initial_term_months']} from text pattern: '{match.group(0)}'")
                    break
        
        data["metadata"] = metadata
        # Update term_pricing in data
        if "term_and_pricing" in data:
            data["term_and_pricing"] = term_pricing
        if "term_pricing" in data:
            data["term_pricing"] = term_pricing
        if "TERM_AND_PRICING" in data:
            data["TERM_AND_PRICING"] = term_pricing
        
        return data
    
    def _normalize_term_periods(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize term periods (years → months) - ENHANCED with auto-renewal logic fix"""
        term_pricing = data.get("term_and_pricing") or data.get("term_pricing") or data.get("TERM_AND_PRICING", {})
        renewal_terms = data.get("renewal_terms") or data.get("RENEWAL_TERMS", {})
        
        # Get raw text for auto-renewal detection (CRITICAL FIX)
        raw_text_lower = (data.get("_raw_text", "") or "").lower()
        
        # Normalize renewal terms (handle both structured and text)
        if isinstance(renewal_terms, dict):
            # Structured renewal terms
            if not term_pricing.get("renewal_notice_period_days") and renewal_terms.get("notice_period_days"):
                term_pricing["renewal_notice_period_days"] = renewal_terms["notice_period_days"]
            
            # AUTO-RENEWAL LOGIC FIX: Check raw text first for explicit "not automatically renew" (CRITICAL FIX)
            if term_pricing.get("auto_renewal") is None:
                # Check raw text for explicit "NOT automatically renew" (CRITICAL FIX)
                if any(phrase in raw_text_lower for phrase in ["not automatically renew", "does not automatically renew", "shall not automatically renew", "will not automatically renew", "no automatic renewal", "does not auto-renew", "agreement shall not automatically renew"]):
                    term_pricing["auto_renewal"] = False
                    logger.info("Auto-renewal set to false: document explicitly states 'not automatically renew'")
                # Check if renewal_terms has explicit auto_renewal
                elif renewal_terms.get("auto_renewal") is not None:
                    term_pricing["auto_renewal"] = renewal_terms["auto_renewal"]
                else:
                    # Default to false if not explicitly stated
                    term_pricing["auto_renewal"] = False
            elif term_pricing.get("auto_renewal") is True:
                # Validate: If renewal requires notice, renegotiation, or order form → auto_renewal = false
                renewal_text = str(renewal_terms).lower() if isinstance(renewal_terms, dict) else ""
                special_terms = data.get("special_terms") or data.get("SPECIAL_TERMS", [])
                
                # Check for indicators that renewal is NOT automatic
                for term in special_terms:
                    if isinstance(term, dict):
                        desc = term.get("description", "").lower()
                        if any(phrase in desc for phrase in ["notice required", "renegotiate", "order form", "mutual agreement", "written notice"]):
                            term_pricing["auto_renewal"] = False
                            logger.info("Auto-renewal set to false: renewal requires notice/agreement")
                            break
        
        elif isinstance(renewal_terms, str):
            # Text-based renewal terms (legacy format)
            renewal_text = renewal_terms.lower()
            
            # Extract renewal notice period
            if not term_pricing.get("renewal_notice_period_days"):
                match = re.search(r'(\d+)\s+days?\s+prior', renewal_text, re.IGNORECASE)
                if match:
                    term_pricing["renewal_notice_period_days"] = int(match.group(1))
            
            # AUTO-RENEWAL LOGIC FIX: Only set true if explicitly stated
            if term_pricing.get("auto_renewal") is None:
                # Check for explicit "NOT automatically renew" language (CRITICAL FIX)
                if any(phrase in renewal_text for phrase in ["not automatically renew", "does not automatically renew", "shall not automatically renew", "will not automatically renew", "no automatic renewal", "does not auto-renew"]):
                    term_pricing["auto_renewal"] = False
                    logger.info("Auto-renewal set to false: document explicitly states 'not automatically renew'")
                # Check for explicit auto-renewal language
                elif any(phrase in renewal_text for phrase in ["automatically renew", "auto-renew", "renews automatically", "automatic renewal"]):
                    # But also check if it requires notice/agreement
                    if any(phrase in renewal_text for phrase in ["notice required", "renegotiate", "order form", "mutual agreement"]):
                        term_pricing["auto_renewal"] = False
                    else:
                        term_pricing["auto_renewal"] = True
                else:
                    # Default to false if not explicitly stated
                    term_pricing["auto_renewal"] = False
        
        # RENEWAL TERM DURATION VALIDATION: Only set if explicitly stated
        if term_pricing.get("renewal_term_months") == 12:
            # Check if this was explicitly stated or inferred
            # If we can't verify it was explicit, set to null
            renewal_text = str(renewal_terms).lower() if isinstance(renewal_terms, (str, dict)) else ""
            if "twelve" not in renewal_text and "12 months" not in renewal_text and "one year" not in renewal_text:
                # Likely hallucinated, set to null
                term_pricing["renewal_term_months"] = None
                logger.info("Renewal term months set to null: not explicitly stated")
        
        # Update data
        if "term_and_pricing" in data:
            data["term_and_pricing"] = term_pricing
        if "term_pricing" in data:
            data["term_pricing"] = term_pricing
        if "TERM_AND_PRICING" in data:
            data["TERM_AND_PRICING"] = term_pricing
        
        return data
    
    def _extract_special_term_values(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract numeric values from special terms descriptions - ENHANCED with requires_approval rules"""
        special_terms = data.get("special_terms") or data.get("SPECIAL_TERMS", [])
        
        for term in special_terms:
            if not isinstance(term, dict):
                continue
            
            description = term.get("description", "")
            key_values = term.get("key_values", {})
            term_type = term.get("term_type", "").lower()
            
            if not isinstance(key_values, dict):
                key_values = {}
            
            # Extract interest rate
            if "interest" in description.lower() and "key_values" not in term or not key_values.get("interest_rate_percent"):
                match = re.search(r'(\d+\.?\d*)\s*%\s*per\s+month', description, re.IGNORECASE)
                if match:
                    key_values["interest_rate_percent"] = float(match.group(1))
            
            # Extract dispute notice period
            if "dispute" in description.lower() and not key_values.get("dispute_notice_period_days"):
                match = re.search(r'(\d+)\s+days?\s+(?:of|from)\s+invoice', description, re.IGNORECASE)
                if match:
                    key_values["dispute_notice_period_days"] = int(match.group(1))
            
            # Extract credit cap
            if "credit" in description.lower() and "cap" in description.lower():
                match = re.search(r'(\d+)\s*%\s*(?:of|cap)', description, re.IGNORECASE)
                if match:
                    key_values["credit_cap_percent"] = int(match.group(1))
            
            # Extract consecutive months for termination
            if "consecutive" in description.lower() and "month" in description.lower():
                match = re.search(r'(\d+)\s+consecutive\s+months?', description, re.IGNORECASE)
                if match:
                    key_values["consecutive_months_for_termination"] = int(match.group(1))
            
            # Extract data retrieval period
            if "data" in description.lower() and "retrieval" in description.lower():
                match = re.search(r'(\d+)\s+days?\s+(?:from|after)', description, re.IGNORECASE)
                if match:
                    key_values["data_retrieval_period_days"] = int(match.group(1))
            
            # Extract data deletion period
            if "delete" in description.lower() or "deletion" in description.lower():
                match = re.search(r'(\d+)\s+days?\s+(?:after|following)', description, re.IGNORECASE)
                if match:
                    key_values["data_deletion_period_days"] = int(match.group(1))
            
            # Extract max increase percentage
            if "increase" in description.lower() and "percent" in description.lower():
                match = re.search(r'(\d+)\s*%\s*(?:over|increase)', description, re.IGNORECASE)
                if match:
                    key_values["max_increase_percent"] = int(match.group(1))
            
            # Extract notice period
            if "notice" in description.lower() and "days" in description.lower():
                match = re.search(r'(\d+)\s+days?\s+prior', description, re.IGNORECASE)
                if match:
                    key_values["notice_period_days"] = int(match.group(1))
            
            # Extract CPI reference details (structured, not just number) - ENHANCED
            if "cpi" in description.lower() or "consumer price index" in description.lower():
                # Extract lookback period (usually 12 months)
                lookback_match = re.search(r'(\d+)\s+month\s+period', description, re.IGNORECASE)
                if lookback_match:
                    key_values["cpi_lookback_months"] = int(lookback_match.group(1))
                
                # Extract offset days (e.g., "ending 60 days before")
                offset_match = re.search(r'(\d+)\s+days?\s+before', description, re.IGNORECASE)
                if offset_match:
                    key_values["cpi_offset_days"] = int(offset_match.group(1))
                
                # Extract CPI type (CPI-U, CPI-W, etc.)
                cpi_type_match = re.search(r'CPI[-\s]?([UW])', description, re.IGNORECASE)
                if cpi_type_match:
                    key_values["cpi_type"] = f"CPI-{cpi_type_match.group(1).upper()}"
                elif "CPI-U" in description or "Consumer Price Index for All Urban Consumers" in description:
                    key_values["cpi_type"] = "CPI-U"
                
                # If we have structured data, prefer it over numeric cpi_reference
                if "cpi_lookback_months" in key_values or "cpi_offset_days" in key_values:
                    # Keep numeric cpi_reference only if structured data not available
                    if "cpi_reference" in key_values and isinstance(key_values["cpi_reference"], (int, float)):
                        # Prefer structured, but keep numeric as fallback
                        pass
            
            term["key_values"] = key_values
            
            # REQUIRES-APPROVAL FLAG RULES (deterministic, not LLM)
            if term.get("requires_approval") is None:
                desc_lower = description.lower()
                
                # Set requires_approval = true if:
                # - Prepayment required
                if "prepayment" in desc_lower or "advance payment" in desc_lower:
                    term["requires_approval"] = True
                # - Liability increased or unlimited
                elif "liability" in term_type and ("unlimited" in desc_lower or key_values.get("liability_cap_amount", float('inf')) < 1000000):
                    term["requires_approval"] = True
                # - Termination rights reduced
                elif "termination" in term_type and ("restrict" in desc_lower or "limit" in desc_lower):
                    term["requires_approval"] = True
                # - Non-standard SLA remedies
                elif "sla" in term_type and ("sole and exclusive remedy" in desc_lower or key_values.get("credit_cap_percent", 100) < 50):
                    term["requires_approval"] = True
                # - Payment deviations (interest, suspension)
                elif "payment" in term_type and (key_values.get("interest_rate_percent", 0) > 1.0 or "suspend" in desc_lower):
                    term["requires_approval"] = True
                # - Custom clauses (by definition need approval)
                elif "custom" in term_type:
                    term["requires_approval"] = True
                else:
                    # Standard terms don't require approval
                    term["requires_approval"] = False
        
        if "special_terms" in data:
            data["special_terms"] = special_terms
        if "SPECIAL_TERMS" in data:
            data["SPECIAL_TERMS"] = special_terms
        
        return data
    
    def _extract_payment_mechanics(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract payment mechanics from payment terms and special terms"""
        payment_terms = data.get("payment_terms") or data.get("PAYMENT_TERMS", {})
        
        # Get raw text for payment schedule extraction (ENHANCED)
        raw_text_lower = (data.get("_raw_text", "") or "").lower()
        
        # Extract payment_schedule if missing - NORMALIZE to enum
        if not payment_terms.get("payment_schedule"):
            # First, check raw text for explicit patterns (CRITICAL FIX)
            if raw_text_lower:
                # Check for "Subscription Fees shall be invoiced annually" or similar patterns
                if any(phrase in raw_text_lower for phrase in [
                    "subscription fees shall be invoiced annually",
                    "subscription fees shall be invoiced annually in advance",
                    "fees shall be invoiced annually",
                    "fees shall be invoiced annually in advance",
                    "invoiced annually in advance",
                    "invoiced annually",
                    "billed annually in advance",
                    "billed annually"
                ]):
                    payment_terms["payment_schedule"] = "Annual"
                    payment_terms["_payment_schedule_inferred"] = True
                    logger.info("Inferred payment_schedule = Annual from 'Subscription Fees invoiced annually' pattern")
                elif any(phrase in raw_text_lower for phrase in [
                    "subscription fees shall be invoiced quarterly",
                    "fees shall be invoiced quarterly",
                    "invoiced quarterly",
                    "billed quarterly"
                ]):
                    payment_terms["payment_schedule"] = "Quarterly"
                    payment_terms["_payment_schedule_inferred"] = True
                    logger.info("Inferred payment_schedule = Quarterly from text pattern")
                elif any(phrase in raw_text_lower for phrase in [
                    "subscription fees shall be invoiced monthly",
                    "fees shall be invoiced monthly",
                    "invoiced monthly",
                    "billed monthly"
                ]):
                    payment_terms["payment_schedule"] = "Monthly"
                    payment_terms["_payment_schedule_inferred"] = True
                    logger.info("Inferred payment_schedule = Monthly from text pattern")
            
            # Also check special terms for payment schedule
            if not payment_terms.get("payment_schedule"):
                special_terms = data.get("special_terms") or data.get("SPECIAL_TERMS", [])
                for term in special_terms:
                    if isinstance(term, dict):
                        desc = term.get("description", "").lower()
                        if "annually" in desc or ("annual" in desc and "payment" in desc) or "yearly" in desc:
                            payment_terms["payment_schedule"] = "Annual"
                            break
                        elif "quarterly" in desc or ("quarter" in desc and "payment" in desc):
                            payment_terms["payment_schedule"] = "Quarterly"
                            break
                        elif "monthly" in desc and "payment" in desc:
                            payment_terms["payment_schedule"] = "Monthly"
                            break
        
        # NORMALIZE payment_schedule to enum (reject free-text variants)
        if payment_terms.get("payment_schedule"):
            schedule = payment_terms["payment_schedule"].strip()
            schedule_lower = schedule.lower()
            
            # Normalize to enum values
            if schedule_lower in ["annual", "annually", "yearly", "year"]:
                payment_terms["payment_schedule"] = "Annual"
            elif schedule_lower in ["quarterly", "quarter"]:
                payment_terms["payment_schedule"] = "Quarterly"
            elif schedule_lower in ["monthly", "month"]:
                payment_terms["payment_schedule"] = "Monthly"
            elif schedule_lower in ["one-time", "one time", "single"]:
                payment_terms["payment_schedule"] = "One-time"
            else:
                # Unknown variant, set to null (reject free-text)
                logger.warning(f"Unknown payment_schedule value: {schedule}, setting to null")
                payment_terms["payment_schedule"] = None
        
        # Extract payment_terms_days (Net 30, Net 60, etc.) - CONSERVATIVE: Only if explicitly found
        if not payment_terms.get("payment_terms_days"):
            special_terms = data.get("special_terms") or data.get("SPECIAL_TERMS", [])
            found_explicit = False
            
            for term in special_terms:
                if isinstance(term, dict):
                    desc = term.get("description", "")
                    # Look for "Net 30", "Net 60", etc. (explicit pattern)
                    net_match = re.search(r'net\s+(\d+)', desc, re.IGNORECASE)
                    if net_match:
                        payment_terms["payment_terms_days"] = int(net_match.group(1))
                        found_explicit = True
                        logger.info(f"Extracted payment_terms_days = {payment_terms['payment_terms_days']} from explicit 'Net X' pattern")
                        break
                    # Look for "due within X days" (explicit pattern)
                    due_match = re.search(r'due\s+(?:within|in)\s+(\d+)\s+days?', desc, re.IGNORECASE)
                    if due_match:
                        payment_terms["payment_terms_days"] = int(due_match.group(1))
                        found_explicit = True
                        logger.info(f"Extracted payment_terms_days = {payment_terms['payment_terms_days']} from explicit 'due within X days' pattern")
                        break
            
            # CONSERVATIVE INFERENCE: Only infer if strong pattern AND not explicitly found
            if not found_explicit and not payment_terms.get("payment_terms_days"):
                dispute_days = payment_terms.get("dispute_notice_period_days")
                has_interest = payment_terms.get("late_payment_interest_rate_percent") is not None
                if dispute_days == 15 and has_interest:
                    # Common pattern: Net 30 with 15-day dispute window
                    payment_terms["payment_terms_days"] = 30
                    logger.info("Inferred payment_terms_days = 30 from dispute_notice_period_days = 15 pattern (low confidence)")
                    # Mark as inferred for confidence tracking
                    payment_terms["_payment_terms_days_inferred"] = True
        
        # Extract currency if missing
        if not payment_terms.get("currency"):
            # Check for currency mentions in payment terms, pricing, or special terms
            special_terms = data.get("special_terms") or data.get("SPECIAL_TERMS", [])
            term_pricing = data.get("term_and_pricing") or data.get("TERM_AND_PRICING", {})
            
            # Common currency patterns
            currency_patterns = [
                (r'\b(USD|US\s*Dollar)\b', 'USD'),
                (r'\b(EUR|Euro)\b', 'EUR'),
                (r'\b(GBP|British\s*Pound)\b', 'GBP'),
                (r'\b(JPY|Japanese\s*Yen)\b', 'JPY'),
                (r'\b(CAD|Canadian\s*Dollar)\b', 'CAD'),
                (r'\b(AUD|Australian\s*Dollar)\b', 'AUD'),
            ]
            
            # Check special terms
            for term in special_terms:
                if isinstance(term, dict):
                    desc = term.get("description", "")
                    for pattern, currency_code in currency_patterns:
                        if re.search(pattern, desc, re.IGNORECASE):
                            payment_terms["currency"] = currency_code
                            break
                    if payment_terms.get("currency"):
                        break
            
            # Check term_and_pricing
            if not payment_terms.get("currency") and isinstance(term_pricing, dict):
                term_pricing_str = str(term_pricing)
                for pattern, currency_code in currency_patterns:
                    if re.search(pattern, term_pricing_str, re.IGNORECASE):
                        payment_terms["currency"] = currency_code
                        # Also set in term_and_pricing
                        term_pricing["currency"] = currency_code
                        break
        
        # Extract suspension right from special terms
        special_terms = data.get("special_terms") or data.get("SPECIAL_TERMS", [])
        for term in special_terms:
            if isinstance(term, dict):
                desc = term.get("description", "").lower()
                if "suspend" in desc and "service" in desc:
                    payment_terms["suspension_right"] = True
                    break
        
        # Extract prepayment requirement
        for term in special_terms:
            if isinstance(term, dict):
                desc = term.get("description", "").lower()
                if "prepayment" in desc or "advance payment" in desc:
                    payment_terms["prepayment_required"] = True
                    break
        
        if "payment_terms" in data:
            data["payment_terms"] = payment_terms
        if "PAYMENT_TERMS" in data:
            data["PAYMENT_TERMS"] = payment_terms
        
        return data
    
    def _calculate_derived_values(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate derived values (TCV, end_date)"""
        term_pricing = data.get("term_and_pricing") or data.get("term_pricing") or data.get("TERM_AND_PRICING", {})
        
        # Calculate TCV using initial_term_months (not subscription_period_months)
        if not term_pricing.get("total_contract_value"):
            annual = term_pricing.get("annual_commitment")
            months = term_pricing.get("initial_term_months")
            if annual and months:
                term_pricing["total_contract_value"] = annual * (months / 12)
        
        # Calculate end_date using initial_term_months
        if not term_pricing.get("end_date") and term_pricing.get("start_date") and term_pricing.get("initial_term_months"):
            start = self._parse_date(term_pricing["start_date"])
            if start:
                months = term_pricing["initial_term_months"]
                # Add months to start date
                end = start + timedelta(days=months * 30)  # Approximate
                term_pricing["end_date"] = end.strftime("%Y-%m-%d")
        
        # Update all possible keys
        if "term_and_pricing" in data:
            data["term_and_pricing"] = term_pricing
        if "term_pricing" in data:
            data["term_pricing"] = term_pricing
        if "TERM_AND_PRICING" in data:
            data["TERM_AND_PRICING"] = term_pricing
        
        return data
    
    def _remove_deprecated_fields(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Remove deprecated fields (subscription_period_months)"""
        # Remove from term_and_pricing
        for key in ["term_and_pricing", "TERM_AND_PRICING", "term_pricing"]:
            if key in data and isinstance(data[key], dict):
                if "subscription_period_months" in data[key]:
                    # Copy to initial_term_months if not already set
                    if not data[key].get("initial_term_months") and data[key].get("subscription_period_months"):
                        data[key]["initial_term_months"] = data[key]["subscription_period_months"]
                    del data[key]["subscription_period_months"]
        
        return data
    
    def _split_capacity_fields(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Split capacity string into capacity_value and capacity_unit (CRITICAL FIX)"""
        products = data.get("products_services") or data.get("PRODUCTS_SERVICES") or data.get("products", [])
        
        for product in products:
            if not isinstance(product, dict):
                continue
            
            # Check if capacity is a string that needs splitting
            capacity = product.get("capacity")
            if isinstance(capacity, str):
                # Try to extract number and unit
                # Patterns: "2 Credits", "2 TB", "2TB", "TB", "2 Credits/month"
                import re
                match = re.match(r'^(\d+(?:\.\d+)?)\s*(.+)$', capacity.strip())
                if match:
                    product["capacity_value"] = float(match.group(1))
                    product["capacity_unit"] = match.group(2).strip()
                else:
                    # No number found, might be unit only
                    # Check if it's a known unit
                    known_units = ["Credits", "TB", "GB", "MB", "TB/m", "GB/m", "Credits/month"]
                    if capacity.strip() in known_units:
                        product["capacity_value"] = None
                        product["capacity_unit"] = capacity.strip()
                    else:
                        # Unknown format, try to extract unit
                        product["capacity_value"] = None
                        product["capacity_unit"] = capacity.strip()
                
                # Remove old capacity field
                if "capacity" in product:
                    del product["capacity"]
            elif capacity is None:
                # Ensure both fields exist even if null
                if "capacity_value" not in product:
                    product["capacity_value"] = None
                if "capacity_unit" not in product:
                    product["capacity_unit"] = None
        
        # Update data
        if "products_services" in data:
            data["products_services"] = products
        if "PRODUCTS_SERVICES" in data:
            data["PRODUCTS_SERVICES"] = products
        if "products" in data:
            data["products"] = products
        
        return data
    
    def _structure_clauses(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Convert termination_clauses and service_level_agreements from text to structured objects"""
        # Structure termination_clauses
        term_clauses = data.get("termination_clauses") or data.get("TERMINATION_CLAUSES")
        if isinstance(term_clauses, str):
            # Extract structured data from text
            structured = {
                "termination_for_convenience": None,
                "termination_for_cause": None,
                "data_retrieval_period_days": None,
                "data_deletion_period_days": None
            }
            
            # Extract from text
            text_lower = term_clauses.lower()
            if "convenience" in text_lower or "without cause" in text_lower:
                structured["termination_for_convenience"] = True
            
            if "for cause" in text_lower or "material breach" in text_lower:
                structured["termination_for_cause"] = True
            
            # Extract data periods
            import re
            retrieval_match = re.search(r'(\d+)\s+days?\s+(?:for|to|within).*?retriev', text_lower)
            if retrieval_match:
                structured["data_retrieval_period_days"] = int(retrieval_match.group(1))
            
            deletion_match = re.search(r'(\d+)\s+days?\s+(?:for|to|within).*?delet', text_lower)
            if deletion_match:
                structured["data_deletion_period_days"] = int(deletion_match.group(1))
            
            # Also check special_terms for these values
            special_terms = data.get("special_terms") or data.get("SPECIAL_TERMS", [])
            for term in special_terms:
                if isinstance(term, dict) and "termination" in term.get("term_type", "").lower():
                    key_values = term.get("key_values", {})
                    if key_values.get("data_retrieval_period_days"):
                        structured["data_retrieval_period_days"] = key_values["data_retrieval_period_days"]
                    if key_values.get("data_deletion_period_days"):
                        structured["data_deletion_period_days"] = key_values["data_deletion_period_days"]
            
            data["termination_clauses"] = structured
            if "TERMINATION_CLAUSES" in data:
                data["TERMINATION_CLAUSES"] = structured
        
        # Structure service_level_agreements - ENHANCED with SLA threshold structuring
        sla = data.get("service_level_agreements") or data.get("SERVICE_LEVEL_AGREEMENTS")
        if isinstance(sla, str):
            structured = {
                "availability_commitments": {},
                "credit_cap_percent": None,
                "measurement_period": None,
                "remedy_exclusive": None
            }
            
            # Extract credit cap
            import re
            credit_match = re.search(r'(\d+)\s*%\s*(?:of|cap|maximum)', sla, re.IGNORECASE)
            if credit_match:
                structured["credit_cap_percent"] = int(credit_match.group(1))
            
            # ENHANCED: Extract availability thresholds as structured objects
            # Pattern: "99.0% - 99.4% (Standard) 10%"
            threshold_pattern = r'(\d+\.?\d*)\s*%?\s*[-–]\s*(\d+\.?\d*)\s*%\s*(?:\(([^)]+)\))?\s*(\d+)\s*%'
            threshold_matches = re.finditer(threshold_pattern, sla, re.IGNORECASE)
            
            availability_ranges = []
            for match in threshold_matches:
                range_obj = {
                    "availability_range": f"{match.group(1)}% - {match.group(2)}%",
                    "tier": match.group(3).strip() if match.group(3) else None,
                    "credit_percent": int(match.group(4))
                }
                availability_ranges.append(range_obj)
            
            if availability_ranges:
                structured["availability_commitments"] = {
                    "ranges": availability_ranges
                }
            else:
                # Fallback: Extract percentages
                availability_matches = re.findall(r'(\d+\.?\d*)\s*%', sla)
                if availability_matches:
                    structured["availability_commitments"] = {
                        "thresholds": [float(m) for m in availability_matches]
                    }
            
            # Extract measurement period
            if "monthly" in sla.lower():
                structured["measurement_period"] = "Monthly"
            elif "quarterly" in sla.lower():
                structured["measurement_period"] = "Quarterly"
            
            # SLA REMEDY EXCLUSIVITY DETECTION
            if "sole and exclusive remedy" in sla.lower() or "exclusive remedy" in sla.lower():
                structured["remedy_exclusive"] = True
            
            # Also check special_terms for SLA values
            special_terms = data.get("special_terms") or data.get("SPECIAL_TERMS", [])
            for term in special_terms:
                if isinstance(term, dict) and "sla" in term.get("term_type", "").lower():
                    key_values = term.get("key_values", {})
                    if key_values.get("credit_cap_percent"):
                        structured["credit_cap_percent"] = key_values["credit_cap_percent"]
                    # Check for remedy exclusivity in description
                    if "sole and exclusive remedy" in term.get("description", "").lower():
                        structured["remedy_exclusive"] = True
            
            data["service_level_agreements"] = structured
            if "SERVICE_LEVEL_AGREEMENTS" in data:
                data["SERVICE_LEVEL_AGREEMENTS"] = structured
        elif isinstance(sla, dict):
            # Already structured, but enhance if needed
            if "remedy_exclusive" not in sla:
                # Check for remedy exclusivity
                sla_str = str(sla).lower()
                if "sole and exclusive remedy" in sla_str:
                    sla["remedy_exclusive"] = True
        
        return data
    
    def _calculate_risk_levels(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate risk levels using rule engine (NOT LLM hallucination) - ENHANCED calibration"""
        special_terms = data.get("special_terms") or data.get("SPECIAL_TERMS", [])
        
        for term in special_terms:
            if not isinstance(term, dict):
                continue
            
            key_values = term.get("key_values", {})
            term_type = term.get("term_type", "").lower()
            description = term.get("description", "").lower()
            
            # Rule-based risk calculation with calibrated thresholds
            risk_score = 0
            
            # Payment deviations → Medium risk (calibrated)
            if "payment" in term_type:
                if key_values.get("interest_rate_percent", 0) > 1.0:
                    risk_score += 2  # Medium risk
                if key_values.get("dispute_notice_period_days", 999) < 30:
                    risk_score += 1  # Low risk
                # Prepayment requirement increases risk
                if "prepayment" in description or "advance payment" in description:
                    risk_score += 1  # Low risk
            
            # SLA deviations → Medium risk (calibrated)
            if "sla" in term_type:
                if key_values.get("credit_cap_percent", 100) < 100:
                    risk_score += 2  # Medium risk
                if key_values.get("consecutive_months_for_termination", 999) < 3:
                    risk_score += 3  # High risk
                # Remedy exclusivity increases risk
                if "sole and exclusive remedy" in description:
                    risk_score += 1  # Low risk
            
            # Liability caps → High risk (calibrated)
            if "liability" in term_type:
                cap_amount = key_values.get("liability_cap_amount", float('inf'))
                if cap_amount < 1000000:
                    risk_score += 3  # High risk
                elif "unlimited" in description:
                    risk_score += 3  # High risk
            
            # Termination rights → Low/Medium risk (calibrated)
            if "termination" in term_type:
                if key_values.get("data_retrieval_period_days", 999) < 30:
                    risk_score += 2  # Medium risk
                if key_values.get("data_deletion_period_days", 999) < 30:
                    risk_score += 1  # Low risk
                # Termination restrictions increase risk
                if "restrict" in description or "limit" in description:
                    risk_score += 2  # Medium risk
            
            # Renewal/pricing → Low/Medium risk (calibrated)
            if "renewal" in term_type or "pricing" in term_type:
                if key_values.get("max_increase_percent", 0) > 5:
                    risk_score += 2  # Medium risk
                else:
                    risk_score += 1  # Low risk (standard pricing adjustments)
            
            # Data handling → Low risk (calibrated)
            if "data" in term_type and ("residency" in term_type or "handling" in term_type):
                risk_score += 1  # Low risk
            
            # Compliance → Low risk (calibrated)
            if "compliance" in term_type:
                risk_score += 1  # Low risk
            
            # Assign risk level based on calibrated score
            if risk_score >= 3:
                term["risk_level"] = "High"
            elif risk_score >= 1:
                term["risk_level"] = "Medium"
            else:
                term["risk_level"] = "Low"
        
        if "special_terms" in data:
            data["special_terms"] = special_terms
        if "SPECIAL_TERMS" in data:
            data["SPECIAL_TERMS"] = special_terms
        
        return data
    
    def _normalize_date(self, date_str: str) -> Optional[str]:
        """Normalize date string to YYYY-MM-DD format"""
        if not date_str:
            return None
        
        # Try various patterns
        for pattern, fmt in self.date_patterns:
            match = re.search(pattern, date_str)
            if match:
                try:
                    dt = datetime.strptime(match.group(0), fmt)
                    return dt.strftime("%Y-%m-%d")
                except:
                    continue
        
        return None
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse date string to datetime object"""
        if not date_str:
            return None
        
        try:
            return datetime.strptime(date_str, "%Y-%m-%d")
        except:
            return None
    
    def _final_metadata_pass(self, data: Dict[str, Any], raw_text: str) -> Dict[str, Any]:
        """Final pass to extract missing metadata from full text"""
        metadata = data.get("metadata", {})
        
        # If currency still missing, check full text
        payment_terms = data.get("payment_terms") or data.get("PAYMENT_TERMS", {})
        if not payment_terms.get("currency"):
            # Look for $ symbol (indicates USD)
            if "$" in raw_text[:10000] and "USD" not in raw_text[:10000].upper():
                payment_terms["currency"] = "USD"
                if "payment_terms" in data:
                    data["payment_terms"] = payment_terms
                if "PAYMENT_TERMS" in data:
                    data["PAYMENT_TERMS"] = payment_terms
        
        # If payment_schedule still missing, check full text more aggressively (ENHANCED)
        if not payment_terms.get("payment_schedule"):
            text_lower = raw_text[:15000].lower()  # Expanded search window even more
            # Check for "Subscription Fees shall be invoiced annually" or similar patterns (CRITICAL FIX)
            if any(phrase in text_lower for phrase in [
                "subscription fees shall be invoiced annually",
                "subscription fees shall be invoiced annually in advance",
                "fees shall be invoiced annually",
                "fees shall be invoiced annually in advance",
                "invoiced annually in advance",
                "invoiced annually",
                "billed annually in advance",
                "billed annually",
                "annual invoicing",
                "annually in advance",
                "annual payment",
                "annual billing"
            ]):
                payment_terms["payment_schedule"] = "Annual"
                payment_terms["_payment_schedule_inferred"] = True
                logger.info("Inferred payment_schedule = Annual from 'invoiced annually' pattern")
            elif any(phrase in text_lower for phrase in ["invoiced quarterly", "billed quarterly", "quarterly invoicing", "quarterly payment", "quarterly billing"]):
                payment_terms["payment_schedule"] = "Quarterly"
                payment_terms["_payment_schedule_inferred"] = True
                logger.info("Inferred payment_schedule = Quarterly from text pattern")
            elif any(phrase in text_lower for phrase in ["invoiced monthly", "billed monthly", "monthly invoicing", "monthly payment", "monthly billing"]):
                payment_terms["payment_schedule"] = "Monthly"
                payment_terms["_payment_schedule_inferred"] = True
                logger.info("Inferred payment_schedule = Monthly from text pattern")
            elif "annually" in text_lower or ("annual" in text_lower and "payment" in text_lower):
                payment_terms["payment_schedule"] = "Annual"
                payment_terms["_payment_schedule_inferred"] = True
            elif "quarterly" in text_lower or ("quarter" in text_lower and "payment" in text_lower):
                payment_terms["payment_schedule"] = "Quarterly"
                payment_terms["_payment_schedule_inferred"] = True
            elif "monthly" in text_lower and "payment" in text_lower:
                payment_terms["payment_schedule"] = "Monthly"
                payment_terms["_payment_schedule_inferred"] = True
            
            if "payment_terms" in data:
                data["payment_terms"] = payment_terms
            if "PAYMENT_TERMS" in data:
                data["PAYMENT_TERMS"] = payment_terms
        
        # If payment_terms_days still missing, check full text
        if not payment_terms.get("payment_terms_days"):
            # Look for "Net 30", "Net 60", etc. in full text
            net_match = re.search(r'net\s+(\d+)', raw_text[:5000], re.IGNORECASE)
            if net_match:
                payment_terms["payment_terms_days"] = int(net_match.group(1))
                if "payment_terms" in data:
                    data["payment_terms"] = payment_terms
                if "PAYMENT_TERMS" in data:
                    data["PAYMENT_TERMS"] = payment_terms
        
        # Final check for governing law if still missing
        if not metadata.get("governing_law"):
            # More aggressive patterns
            patterns = [
                r'State\s+of\s+([A-Z][A-Za-z]+)',
                r'([A-Z][A-Za-z]+)\s+law',
                r'jurisdiction[,\s]+([A-Z][A-Za-z]+)',
            ]
            for pattern in patterns:
                match = re.search(pattern, raw_text[:10000], re.IGNORECASE)
                if match:
                    state = match.group(1).strip()
                    if state not in ["This", "The", "Any", "Each"] and len(state) > 2:
                        metadata["governing_law"] = state
                        break
        
        data["metadata"] = metadata
        return data
    
    def _standardize_term_types(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Standardize term types to controlled vocabulary - reduce 'Custom Clause' usage"""
        special_terms = data.get("special_terms") or data.get("SPECIAL_TERMS", [])
        
        # Standardized term type mapping
        type_mapping = {
            "payment deviation": "Payment Deviation",
            "payment": "Payment Deviation",
            "renewal terms": "Renewal / Pricing",
            "renewal": "Renewal / Pricing",
            "pricing": "Renewal / Pricing",
            "fee adjustment": "Renewal / Pricing",
            "sla deviation": "SLA Deviation",
            "sla": "SLA Deviation",
            "service level": "SLA Deviation",
            "termination right": "Termination Right",
            "termination": "Termination Right",
            "liability cap": "Liability Cap",
            "liability": "Liability Cap",
            "indemnification": "Indemnification",
            "ip ownership": "IP Ownership",
            "intellectual property": "IP Ownership",
            "data residency": "Data Residency",
            "data handling": "Data Residency",
            "compliance": "Compliance",
            "dispute resolution": "Payment Deviation",  # Dispute resolution is payment-related
        }
        
        for term in special_terms:
            if not isinstance(term, dict):
                continue
            
            current_type = term.get("term_type", "")
            if not current_type:
                continue
            
            current_lower = current_type.lower()
            
            # Map to standardized type
            standardized = type_mapping.get(current_lower)
            if standardized and standardized != current_type:
                term["term_type"] = standardized
                logger.info(f"Standardized term_type: '{current_type}' → '{standardized}'")
            
            # If still "Custom Clause", try to infer from description
            if term.get("term_type", "").lower() == "custom clause" or term.get("term_type", "").lower() == "custom":
                desc_lower = term.get("description", "").lower()
                
                # Try to infer from description keywords
                if any(kw in desc_lower for kw in ["payment", "invoice", "due", "net"]):
                    term["term_type"] = "Payment Deviation"
                elif any(kw in desc_lower for kw in ["renewal", "renew", "increase", "fee"]):
                    term["term_type"] = "Renewal / Pricing"
                elif any(kw in desc_lower for kw in ["sla", "availability", "uptime", "credit"]):
                    term["term_type"] = "SLA Deviation"
                elif any(kw in desc_lower for kw in ["terminate", "termination", "expire"]):
                    term["term_type"] = "Termination Right"
                elif any(kw in desc_lower for kw in ["liability", "damage", "cap"]):
                    term["term_type"] = "Liability Cap"
                elif any(kw in desc_lower for kw in ["data", "residency", "location"]):
                    term["term_type"] = "Data Residency"
                elif any(kw in desc_lower for kw in ["compliance", "soc", "gdpr", "hipaa"]):
                    term["term_type"] = "Compliance"
        
        if "special_terms" in data:
            data["special_terms"] = special_terms
        if "SPECIAL_TERMS" in data:
            data["SPECIAL_TERMS"] = special_terms
        
        return data

