"""
Merge Manager - Smart merging of partial extractions with stored data
Handles auto-calculation of dependencies and validation
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

from schema import SchemaValidator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MergeManager:
    """Manages merging of partial extractions with stored data"""
    
    # Dependency rules: if field X changes, recalculate/validate field Y
    DEPENDENCIES = {
        "term_and_pricing.annual_commitment": [
            "term_and_pricing.total_contract_value"  # Re-calculate
        ],
        "term_and_pricing.initial_term_months": [
            "term_and_pricing.end_date"  # Re-calculate
        ],
        "term_and_pricing.start_date": [
            "term_and_pricing.end_date"  # Re-calculate
        ],
        "payment_terms.payment_terms_days": [
            "payment_terms.payment_schedule"  # Re-validate
        ]
    }
    
    def __init__(self):
        """Initialize merge manager"""
        pass  # SchemaValidator uses static methods
    
    def merge_extractions(self, stored_extraction: Dict[str, Any], 
                         partial_extraction: Dict[str, Any],
                         changed_sections: list) -> Dict[str, Any]:
        """
        Merge partial extraction with stored full extraction
        
        Args:
            stored_extraction: Full stored extraction
            partial_extraction: Partial extraction from changed sections only
            changed_sections: List of section names that changed
            
        Returns:
            Merged extraction with auto-calculated dependencies
        """
        # Start with stored extraction (base)
        merged = stored_extraction.copy()
        
        # Replace changed fields from partial extraction
        for section_name in changed_sections:
            if section_name in partial_extraction:
                # Replace entire section if it exists in partial
                merged[section_name] = partial_extraction[section_name]
            else:
                # Replace individual fields if section is dict
                if isinstance(merged.get(section_name), dict) and isinstance(partial_extraction.get(section_name), dict):
                    merged[section_name].update(partial_extraction[section_name])
        
        # Auto-calculate dependencies
        merged = self._auto_calculate_dependencies(merged, changed_sections)
        
        return merged
    
    def _auto_calculate_dependencies(self, data: Dict[str, Any], 
                                    changed_sections: list) -> Dict[str, Any]:
        """
        Auto-calculate dependent fields based on changed sections
        
        Examples:
        - If annual_commitment changed → Re-calculate total_contract_value
        - If initial_term_months changed → Re-calculate end_date
        - If start_date changed → Re-calculate end_date
        """
        # Check term_and_pricing dependencies
        if "term_and_pricing" in changed_sections:
            term_pricing = data.get("term_and_pricing", {})
            
            # Re-calculate TCV if annual_commitment or initial_term_months changed
            annual_commitment = term_pricing.get("annual_commitment")
            initial_term_months = term_pricing.get("initial_term_months")
            
            if annual_commitment is not None and initial_term_months is not None:
                # TCV = annual_commitment × (initial_term_months / 12)
                calculated_tcv = annual_commitment * (initial_term_months / 12)
                term_pricing["total_contract_value"] = calculated_tcv
                logger.info(f"Auto-calculated TCV: {calculated_tcv:,.2f}")
            
            # Re-calculate end_date if start_date or initial_term_months changed
            start_date = term_pricing.get("start_date")
            initial_term_months = term_pricing.get("initial_term_months")
            
            if start_date and initial_term_months:
                try:
                    # Parse start_date (YYYY-MM-DD)
                    start = datetime.strptime(start_date, "%Y-%m-%d")
                    # Calculate end_date
                    end = start + timedelta(days=initial_term_months * 30)  # Approximate
                    end_date = end.strftime("%Y-%m-%d")
                    term_pricing["end_date"] = end_date
                    logger.info(f"Auto-calculated end_date: {end_date}")
                except Exception as e:
                    logger.warning(f"Could not calculate end_date: {e}")
        
        # Check payment_terms dependencies
        if "payment_terms" in changed_sections:
            payment_terms = data.get("payment_terms", {})
            
            # Re-validate payment_schedule based on payment_terms_days
            payment_terms_days = payment_terms.get("payment_terms_days")
            if payment_terms_days:
                # Infer payment schedule if not set
                if not payment_terms.get("payment_schedule"):
                    if payment_terms_days <= 15:
                        payment_terms["payment_schedule"] = "Monthly"
                    elif payment_terms_days <= 45:
                        payment_terms["payment_schedule"] = "Quarterly"
                    else:
                        payment_terms["payment_schedule"] = "Annual"
                    logger.info(f"Inferred payment_schedule: {payment_terms['payment_schedule']}")
        
        return data
    
    def validate_merged_extraction(self, merged_extraction: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate merged extraction
        
        Checks:
        1. Schema compliance
        2. Field relationships (TCV = annual_commitment × months/12)
        3. Date logic (start < end)
        4. Completeness (critical fields not null)
        
        Returns:
            Dictionary with validation results and warnings
        """
        warnings = []
        errors = []
        
        # Schema validation
        try:
            validated = SchemaValidator.validate_and_normalize(merged_extraction)
        except Exception as e:
            errors.append(f"Schema validation failed: {e}")
            validated = merged_extraction
        
        # Field relationship validation
        term_pricing = validated.get("term_and_pricing", {})
        
        # Check TCV calculation
        annual_commitment = term_pricing.get("annual_commitment")
        initial_term_months = term_pricing.get("initial_term_months")
        tcv = term_pricing.get("total_contract_value")
        
        if annual_commitment and initial_term_months and tcv:
            expected_tcv = annual_commitment * (initial_term_months / 12)
            if abs(tcv - expected_tcv) > 100:  # Allow small rounding differences
                warnings.append(
                    f"TCV mismatch: Expected {expected_tcv:,.2f}, got {tcv:,.2f}. "
                    f"Auto-calculated value may be incorrect."
                )
        
        # Check date logic
        start_date = term_pricing.get("start_date")
        end_date = term_pricing.get("end_date")
        
        if start_date and end_date:
            try:
                start = datetime.strptime(start_date, "%Y-%m-%d")
                end = datetime.strptime(end_date, "%Y-%m-%d")
                if start >= end:
                    errors.append(f"Invalid dates: start_date ({start_date}) >= end_date ({end_date})")
            except Exception as e:
                warnings.append(f"Could not validate dates: {e}")
        
        # Completeness check
        critical_fields = [
            "term_and_pricing.initial_term_months",
            "payment_terms.currency"
        ]
        
        for field_path in critical_fields:
            section, field = field_path.split(".")
            if not validated.get(section, {}).get(field):
                warnings.append(f"Critical field missing: {field_path}")
        
        return {
            "validated_data": validated,
            "warnings": warnings,
            "errors": errors,
            "is_valid": len(errors) == 0
        }

