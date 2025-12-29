"""
Output Formatter Module
Formats extracted structured data into human-readable text reports
"""

from typing import Dict, List, Any, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ResultFormatter:
    """Format extracted data into human-readable text output"""
    
    def format_summary(self, extracted_data: Dict[str, Any], 
                      model_name: Optional[str] = None) -> str:
        """
        Format extracted data into a comprehensive text summary
        
        Args:
            extracted_data: Structured data from LLM extraction
            model_name: Name of model used (for comparison display)
            
        Returns:
            Formatted text summary
        """
        lines = []
        
        # Header
        if model_name:
            lines.append("=" * 80)
            lines.append(f"EXTRACTION RESULTS - {model_name.upper()}")
            lines.append("=" * 80)
            lines.append("")
        
        # Metadata Section
        if any([extracted_data.get('agreement_number'), 
                extracted_data.get('effective_date'),
                extracted_data.get('msa_type')]):
            lines.append("METADATA")
            lines.append("-" * 80)
            if extracted_data.get('agreement_number'):
                lines.append(f"Agreement Number: {extracted_data['agreement_number']}")
            if extracted_data.get('effective_date'):
                lines.append(f"Effective Date: {extracted_data['effective_date']}")
            if extracted_data.get('document_version'):
                lines.append(f"Document Version: {extracted_data['document_version']}")
            if extracted_data.get('msa_type'):
                lines.append(f"MSA Type: {extracted_data['msa_type']}")
            lines.append("")
        
        # Term and Pricing Section
        if any([extracted_data.get('subscription_period_months'),
                extracted_data.get('start_date'),
                extracted_data.get('end_date'),
                extracted_data.get('annual_commitment'),
                extracted_data.get('total_contract_value')]):
            lines.append("TERM & PRICING")
            lines.append("-" * 80)
            if extracted_data.get('subscription_period_months'):
                lines.append(f"Subscription Period: {extracted_data['subscription_period_months']} months")
            if extracted_data.get('start_date'):
                lines.append(f"Start Date: {extracted_data['start_date']}")
            if extracted_data.get('end_date'):
                lines.append(f"End Date: {extracted_data['end_date']}")
            if extracted_data.get('annual_commitment'):
                lines.append(f"Annual Commitment: ${extracted_data['annual_commitment']:,.2f}")
            if extracted_data.get('total_contract_value'):
                lines.append(f"Total Contract Value: ${extracted_data['total_contract_value']:,.2f}")
            lines.append("")
        
        # Payment Terms Section
        if any([extracted_data.get('payment_schedule'),
                extracted_data.get('payment_terms'),
                extracted_data.get('currency')]):
            lines.append("PAYMENT TERMS")
            lines.append("-" * 80)
            if extracted_data.get('payment_schedule'):
                lines.append(f"Payment Schedule: {extracted_data['payment_schedule']}")
            if extracted_data.get('payment_terms'):
                lines.append(f"Payment Terms: {extracted_data['payment_terms']}")
            if extracted_data.get('currency'):
                lines.append(f"Currency: {extracted_data['currency']}")
            lines.append("")
        
        # Products/Services Section
        if extracted_data.get('products') and len(extracted_data['products']) > 0:
            lines.append("PRODUCTS & SERVICES")
            lines.append("-" * 80)
            for idx, product in enumerate(extracted_data['products'], 1):
                lines.append(f"\nProduct/Service #{idx}:")
                for key, value in product.items():
                    if value is not None and value != "":
                        formatted_key = key.replace('_', ' ').title()
                        lines.append(f"  {formatted_key}: {value}")
            lines.append("")
        
        # Parties Section
        if extracted_data.get('parties') and len(extracted_data['parties']) > 0:
            lines.append("PARTIES")
            lines.append("-" * 80)
            for idx, party in enumerate(extracted_data['parties'], 1):
                lines.append(f"\nParty #{idx}:")
                for key, value in party.items():
                    if value is not None and value != "":
                        formatted_key = key.replace('_', ' ').title()
                        lines.append(f"  {formatted_key}: {value}")
            lines.append("")
        
        # Special Terms Section
        if extracted_data.get('special_terms') and len(extracted_data['special_terms']) > 0:
            lines.append("SPECIAL TERMS")
            lines.append("-" * 80)
            for idx, term in enumerate(extracted_data['special_terms'], 1):
                lines.append(f"\nSpecial Term #{idx}:")
                if term.get('term_type'):
                    lines.append(f"  Type: {term['term_type']}")
                if term.get('description'):
                    lines.append(f"  Description: {term['description']}")
                if term.get('key_values'):
                    lines.append("  Key Values:")
                    for k, v in term['key_values'].items():
                        lines.append(f"    {k}: {v}")
                if term.get('requires_approval'):
                    lines.append("  ⚠️  REQUIRES APPROVAL (Non-standard term)")
            lines.append("")
        
        # Renewal Terms Section
        if extracted_data.get('renewal_terms'):
            lines.append("RENEWAL TERMS")
            lines.append("-" * 80)
            lines.append(extracted_data['renewal_terms'])
            lines.append("")
        
        # Termination Clauses Section
        if extracted_data.get('termination_clauses'):
            lines.append("TERMINATION CLAUSES")
            lines.append("-" * 80)
            lines.append(extracted_data['termination_clauses'])
            lines.append("")
        
        # SLA Section
        if extracted_data.get('service_level_agreements'):
            lines.append("SERVICE LEVEL AGREEMENTS (SLAs)")
            lines.append("-" * 80)
            lines.append(extracted_data['service_level_agreements'])
            lines.append("")
        
        # Compliance Section
        if extracted_data.get('compliance_requirements'):
            lines.append("COMPLIANCE REQUIREMENTS")
            lines.append("-" * 80)
            lines.append(extracted_data['compliance_requirements'])
            lines.append("")
        
        # Data Residency Section
        if extracted_data.get('data_residency_requirements'):
            lines.append("DATA RESIDENCY REQUIREMENTS")
            lines.append("-" * 80)
            lines.append(extracted_data['data_residency_requirements'])
            lines.append("")
        
        # Footer
        lines.append("=" * 80)
        
        return "\n".join(lines)
    
    def format_comparison(self, results: Dict[str, Dict[str, Any]]) -> str:
        """
        Format comparison results from multiple models
        
        Args:
            results: Dictionary with model names as keys and their extraction results
            
        Returns:
            Formatted comparison text
        """
        lines = []
        lines.append("=" * 80)
        lines.append("MODEL COMPARISON RESULTS")
        lines.append("=" * 80)
        lines.append("")
        
        for model_name, result in results.items():
            if result.get('success'):
                lines.append(f"\n{'=' * 80}")
                lines.append(f"MODEL: {model_name}")
                lines.append(f"{'=' * 80}")
                lines.append("")
                summary = self.format_summary(result.get('data', {}), model_name=None)
                lines.append(summary)
            else:
                lines.append(f"\n{'=' * 80}")
                lines.append(f"MODEL: {model_name}")
                lines.append(f"{'=' * 80}")
                lines.append("")
                lines.append(f"❌ EXTRACTION FAILED")
                lines.append(f"Error: {result.get('error', 'Unknown error')}")
                lines.append("")
        
        lines.append("=" * 80)
        lines.append("END OF COMPARISON")
        lines.append("=" * 80)
        
        return "\n".join(lines)
    
    def format_structured_data(self, extracted_data: Dict[str, Any]) -> str:
        """
        Format structured data in a clean, readable format
        
        Args:
            extracted_data: Structured data dictionary
            
        Returns:
            Formatted structured data text
        """
        import json
        return json.dumps(extracted_data, indent=2, ensure_ascii=False)



