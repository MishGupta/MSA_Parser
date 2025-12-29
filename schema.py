"""
LOCKED FINAL SCHEMA for MSA Parser

This schema is FROZEN and must not be changed without explicit approval.
All models must conform to this schema - models adapt to schema, not vice versa.

Last Updated: 2024-12-24
Status: LOCKED
"""

from typing import Dict, List, Optional, Any, Literal
from pydantic import BaseModel, Field, validator
from datetime import datetime


# ============================================================================
# ENUMS (LOCKED)
# ============================================================================

MSAType = Literal["SaaS", "Professional Services", "Hybrid", "Other"]
PartyRole = Literal["Vendor", "Client", "Partner", "Other"]
ProductType = Literal["Credits", "Storage", "Data Transfer", "Professional Services", "Other"]
SpecialTermType = Literal[
    "Payment Deviation",
    "Renewal / Pricing",
    "SLA Deviation",
    "Termination Right",
    "Liability Cap",
    "Indemnification",
    "IP Ownership",
    "Data Residency",
    "Compliance",
    "Custom"
]
RiskLevel = Literal["Low", "Medium", "High"]
PaymentSchedule = Literal["Monthly", "Quarterly", "Annual", "One-time", "Other"]


# ============================================================================
# SUB-SCHEMAS (LOCKED)
# ============================================================================

class TermAndPricing(BaseModel):
    """Term and pricing information - LOCKED"""
    start_date: Optional[str] = Field(None, description="Start date in YYYY-MM-DD format")
    end_date: Optional[str] = Field(None, description="End date in YYYY-MM-DD format")
    initial_term_months: Optional[int] = Field(None, description="Initial term duration in months (DO NOT use subscription_period_months)")
    renewal_term_months: Optional[int] = Field(None, description="Renewal term duration in months")
    auto_renewal: Optional[bool] = Field(None, description="Whether contract auto-renews")
    renewal_notice_period_days: Optional[int] = Field(None, description="Days of notice required for renewal")
    annual_commitment: Optional[float] = Field(None, description="Annual commitment amount")
    total_contract_value: Optional[float] = Field(None, description="Total contract value (TCV)")
    currency: Optional[str] = Field(None, description="ISO-4217 currency code (e.g., USD, EUR)")
    
    class Config:
        # Ignore subscription_period_months if present (deprecated field)
        extra = "ignore"
    
    @validator('start_date', 'end_date')
    def validate_date_format(cls, v):
        if v is None:
            return v
        try:
            datetime.strptime(v, "%Y-%m-%d")
            return v
        except ValueError:
            return None  # Invalid date format, set to null


class PaymentTerms(BaseModel):
    """Payment terms - LOCKED"""
    payment_terms_days: Optional[int] = Field(None, description="Payment terms in days (e.g., 30 for Net 30)")
    payment_schedule: Optional[PaymentSchedule] = Field(None, description="Payment schedule frequency")
    currency: Optional[str] = Field(None, description="ISO-4217 currency code")
    late_payment_interest_rate_percent: Optional[float] = Field(None, description="Late payment interest rate as percentage")
    dispute_notice_period_days: Optional[int] = Field(None, description="Days to dispute invoice")
    suspension_right: Optional[bool] = Field(None, description="Whether vendor can suspend services for non-payment")
    prepayment_required: Optional[bool] = Field(None, description="Whether prepayment is required")


class ProductService(BaseModel):
    """Product or service - LOCKED"""
    product_name: str = Field(..., description="Name of the product or service")
    product_type: ProductType = Field(..., description="Type of product/service")
    region: Optional[str] = Field(None, description="Region where product/service is deployed")
    capacity_value: Optional[float] = Field(None, description="Capacity value (numeric only - MUST be split from capacity_unit)")
    capacity_unit: Optional[str] = Field(None, description="Capacity unit (e.g., Credits, TB, GB, TB/m) - MUST be separate from capacity_value")
    price_per_unit: Optional[float] = Field(None, description="Price per unit")
    annual_amount: Optional[float] = Field(None, description="Annual amount for this product/service")
    
    @validator('capacity_value', 'capacity_unit', pre=True)
    def split_capacity(cls, v, values):
        """Split capacity string into value and unit if needed"""
        # This will be handled by post-processor, but validate here
        return v


class Party(BaseModel):
    """Party to the agreement - LOCKED"""
    name: str = Field(..., description="Name of the party")
    role: PartyRole = Field(..., description="Role of the party")
    contact_name: Optional[str] = Field(None, description="Contact person name")
    contact_title: Optional[str] = Field(None, description="Contact person title")


class SpecialTerm(BaseModel):
    """Special term or clause - LOCKED"""
    term_type: SpecialTermType = Field(..., description="Type of special term - MUST use standardized enum")
    description: str = Field(..., description="Description of the special term")
    key_values: Dict[str, Any] = Field(default_factory=dict, description="Key-value pairs of extracted numeric/structured values")
    requires_approval: Optional[bool] = Field(None, description="Whether this term requires approval - null = not found, false = explicitly denied, true = requires approval")
    risk_level: Optional[RiskLevel] = Field(None, description="Risk level - CALCULATED by rule engine, not extracted by LLM")
    deviation_reason: Optional[str] = Field(None, description="Reason for deviation from standard")
    standard_reference: Optional[str] = Field(None, description="Section/article reference (e.g., 'Section 4.5')")
    
    @validator('term_type')
    def validate_term_type(cls, v):
        """Ensure term_type uses standardized vocabulary"""
        # Map common variations to standard types
        type_mapping = {
            "payment deviation": "Payment Deviation",
            "renewal terms": "Renewal / Pricing",
            "renewal": "Renewal / Pricing",
            "pricing": "Renewal / Pricing",
            "sla deviation": "SLA Deviation",
            "sla": "SLA Deviation",
            "termination right": "Termination Right",
            "termination": "Termination Right",
            "liability cap": "Liability Cap",
            "liability": "Liability Cap",
            "indemnification": "Indemnification",
            "ip ownership": "IP Ownership",
            "data residency": "Data Residency",
            "compliance": "Compliance",
            "dispute resolution": "Payment Deviation",  # Dispute resolution is a payment-related term
        }
        
        v_lower = v.lower() if v else ""
        return type_mapping.get(v_lower, v)  # Return mapped value or original
    
    @validator('key_values')
    def validate_key_values(cls, v):
        """Ensure key_values contains only flat key-value pairs with numeric values where appropriate"""
        if not isinstance(v, dict):
            return {}
        # Ensure all values are serializable and numeric where expected
        validated = {}
        for key, value in v.items():
            if isinstance(value, (int, float, str, bool, type(None))):
                validated[key] = value
            elif isinstance(value, (list, dict)):
                # Flatten simple structures
                if isinstance(value, list) and len(value) == 0:
                    continue
                validated[key] = str(value)  # Convert complex structures to string
        return validated


class RenewalTerms(BaseModel):
    """Renewal terms - LOCKED"""
    auto_renewal: Optional[bool] = Field(None, description="Whether contract auto-renews")
    notice_period_days: Optional[int] = Field(None, description="Days of notice required for renewal")
    max_price_increase_percent: Optional[float] = Field(None, description="Maximum price increase percentage")
    price_adjustment_basis: Optional[str] = Field(None, description="Basis for price adjustment (e.g., CPI, fixed percentage)")


class TerminationClauses(BaseModel):
    """Termination clauses - LOCKED"""
    termination_for_convenience: Optional[bool] = Field(None, description="Whether termination for convenience is allowed")
    termination_for_cause: Optional[bool] = Field(None, description="Whether termination for cause is allowed")
    data_retrieval_period_days: Optional[int] = Field(None, description="Days allowed for data retrieval after termination")
    data_deletion_period_days: Optional[int] = Field(None, description="Days after which data must be deleted")


class ServiceLevelAgreements(BaseModel):
    """Service level agreements - LOCKED"""
    availability_commitments: Dict[str, Any] = Field(default_factory=dict, description="Availability commitments - structured format with ranges")
    credit_cap_percent: Optional[float] = Field(None, description="Maximum service credit as percentage of monthly fees")
    measurement_period: Optional[str] = Field(None, description="Measurement period (e.g., 'Monthly', 'Quarterly')")
    remedy_exclusive: Optional[bool] = Field(None, description="Whether service credits are sole and exclusive remedy")


class ComplianceRequirements(BaseModel):
    """Compliance requirements - LOCKED"""
    standards: List[str] = Field(default_factory=list, description="List of compliance standards (e.g., ['SOC2', 'GDPR', 'HIPAA'])")
    audit_rights: Optional[bool] = Field(None, description="Whether audit rights are granted")


class DataResidency(BaseModel):
    """Data residency requirements - LOCKED"""
    regions_allowed: List[str] = Field(default_factory=list, description="List of allowed regions for data storage")
    restrictions: Optional[str] = Field(None, description="Additional data residency restrictions")


class Metadata(BaseModel):
    """Document metadata - LOCKED"""
    msa_type: MSAType = Field(..., description="Type of MSA")
    effective_date: Optional[str] = Field(None, description="Effective date in YYYY-MM-DD format")
    execution_date: Optional[str] = Field(None, description="Execution date in YYYY-MM-DD format")
    agreement_number: Optional[str] = Field(None, description="Agreement number or identifier")
    governing_law: Optional[str] = Field(None, description="Governing law jurisdiction")
    document_version: Optional[str] = Field(None, description="Document version")
    
    @validator('effective_date', 'execution_date')
    def validate_date_format(cls, v):
        if v is None:
            return v
        try:
            datetime.strptime(v, "%Y-%m-%d")
            return v
        except ValueError:
            return None


class ConfidenceSummary(BaseModel):
    """Confidence summary for extraction - LOCKED"""
    overall_confidence: float = Field(..., ge=0.0, le=1.0, description="Overall confidence score (0-1)")
    low_confidence_fields: List[str] = Field(default_factory=list, description="List of fields with low confidence")


# ============================================================================
# ROOT SCHEMA (LOCKED)
# ============================================================================

class MSASchema(BaseModel):
    """
    LOCKED FINAL SCHEMA for MSA Parser
    
    This is the master schema. All models must conform to this structure.
    Models adapt to schema - schema does not adapt to models.
    
    Status: LOCKED
    Last Updated: 2024-12-24
    """
    
    term_and_pricing: TermAndPricing = Field(default_factory=TermAndPricing)
    payment_terms: PaymentTerms = Field(default_factory=PaymentTerms)
    products_services: List[ProductService] = Field(default_factory=list)
    parties: List[Party] = Field(default_factory=list)
    special_terms: List[SpecialTerm] = Field(default_factory=list)
    renewal_terms: RenewalTerms = Field(default_factory=RenewalTerms)
    termination_clauses: TerminationClauses = Field(default_factory=TerminationClauses)
    service_level_agreements: ServiceLevelAgreements = Field(default_factory=ServiceLevelAgreements)
    compliance_requirements: ComplianceRequirements = Field(default_factory=ComplianceRequirements)
    data_residency: DataResidency = Field(default_factory=DataResidency)
    metadata: Metadata = Field(..., description="Metadata is required")
    confidence_summary: Optional[ConfidenceSummary] = Field(None, description="Confidence summary (optional)")
    
    class Config:
        # Allow extra fields but ignore them (for backward compatibility during transition)
        extra = "ignore"
        # Validate on assignment
        validate_assignment = True


# ============================================================================
# SCHEMA VALIDATOR (LOCKED)
# ============================================================================

class SchemaValidator:
    """Validates and normalizes data to locked schema"""
    
    @staticmethod
    def validate_and_normalize(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and normalize extracted data to locked schema
        
        Args:
            data: Raw extracted data (may have inconsistent field names)
            
        Returns:
            Normalized data conforming to locked schema
        """
        try:
            # Normalize field names (handle both snake_case and UPPER_CASE)
            normalized = SchemaValidator._normalize_field_names(data)
            
            # Create schema instance (will validate and normalize)
            schema_instance = MSASchema(**normalized)
            
            # Convert back to dict
            return schema_instance.dict(exclude_none=False)
            
        except Exception as e:
            # If validation fails, return partial normalized data
            # This ensures we never completely fail
            normalized = SchemaValidator._normalize_field_names(data)
            return normalized
    
    @staticmethod
    def _normalize_field_names(data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize field names from various formats to schema format"""
        normalized = {}
        
        # Field name mappings (handle variations)
        field_mappings = {
            # Term and pricing
            "TERM_AND_PRICING": "term_and_pricing",
            "term_pricing": "term_and_pricing",
            "term_and_pricing": "term_and_pricing",
            
            # Payment terms
            "PAYMENT_TERMS": "payment_terms",
            "payment_terms": "payment_terms",
            
            # Products services
            "PRODUCTS_SERVICES": "products_services",
            "products": "products_services",
            "products_services": "products_services",
            
            # Parties
            "PARTIES": "parties",
            "parties": "parties",
            
            # Special terms
            "SPECIAL_TERMS": "special_terms",
            "special_terms": "special_terms",
            
            # Renewal terms
            "RENEWAL_TERMS": "renewal_terms",
            "renewal_terms": "renewal_terms",
            
            # Termination clauses
            "TERMINATION_CLAUSES": "termination_clauses",
            "termination_clauses": "termination_clauses",
            
            # SLA
            "SERVICE_LEVEL_AGREEMENTS": "service_level_agreements",
            "SLA": "service_level_agreements",
            "service_level_agreements": "service_level_agreements",
            
            # Compliance
            "COMPLIANCE_REQUIREMENTS": "compliance_requirements",
            "compliance_requirements": "compliance_requirements",
            
            # Data residency
            "DATA_RESIDENCY": "data_residency",
            "data_residency": "data_residency",
            
            # Metadata
            "METADATA": "metadata",
            "metadata": "metadata",
        }
        
        for key, value in data.items():
            normalized_key = field_mappings.get(key, key.lower())
            normalized[normalized_key] = value
        
        return normalized
    
    @staticmethod
    def get_schema_json() -> Dict[str, Any]:
        """Get JSON Schema representation of locked schema"""
        return MSASchema.schema()


# ============================================================================
# SCHEMA DOCUMENTATION (LOCKED)
# ============================================================================

SCHEMA_DOCUMENTATION = """
# LOCKED FINAL SCHEMA - MSA Parser

## Status: LOCKED (2024-12-24)

This schema is FROZEN. All models must conform to this structure.

## Key Principles

1. **Models adapt to schema** - Not vice versa
2. **Partial extraction supported** - All fields are nullable/optional except where marked
3. **Actionable for sales orders** - Designed for deal desk use case
4. **Model-agnostic** - Works with any LLM model

## Field Naming Convention

- All fields use **snake_case**
- Root level sections match schema exactly
- No model-specific fields allowed

## Required Fields

Only `metadata.msa_type` is required. All other fields are optional to support partial extraction.

## Validation Rules

- Dates must be YYYY-MM-DD format
- Currency codes should be ISO-4217 (USD, EUR, etc.)
- Enums must match exactly (case-sensitive)
- Numbers must be numbers (not strings)

## Breaking Changes

Any changes to this schema require:
1. Explicit approval
2. Version bump
3. Migration guide
4. Update to all models

"""

