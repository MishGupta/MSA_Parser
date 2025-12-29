# 🔒 LOCKED FINAL SCHEMA - MSA Parser

**Status:** LOCKED  
**Date Locked:** 2024-12-24  
**Version:** 1.0.0

---

## ⚠️ CRITICAL: THIS SCHEMA IS FROZEN

**DO NOT MODIFY THIS SCHEMA WITHOUT:**
1. Explicit approval from project stakeholders
2. Version bump
3. Migration guide
4. Update to all models and validation logic

---

## Core Principle

> **Models adapt to schema — NOT vice versa**

All LLM models (Qwen, DeepSeek, Mistral, etc.) must conform to this exact structure. The schema is the source of truth.

---

## Schema Structure

### Root Level

```json
{
  "term_and_pricing": {},
  "payment_terms": {},
  "products_services": [],
  "parties": [],
  "special_terms": [],
  "renewal_terms": {},
  "termination_clauses": {},
  "service_level_agreements": {},
  "compliance_requirements": {},
  "data_residency": {},
  "metadata": {},
  "confidence_summary": {}
}
```

---

## 1. term_and_pricing

```json
{
  "start_date": "YYYY-MM-DD | null",
  "end_date": "YYYY-MM-DD | null",
  "initial_term_months": "number | null",
  "renewal_term_months": "number | null",
  "auto_renewal": "boolean | null",
  "renewal_notice_period_days": "number | null",
  "annual_commitment": "number | null",
  "total_contract_value": "number | null",
  "currency": "ISO-4217 | null"
}
```

**Rules:**
- Dates must be YYYY-MM-DD format
- All durations in months (convert years → months)
- Currency codes: ISO-4217 (USD, EUR, GBP, etc.)

---

## 2. payment_terms

```json
{
  "payment_terms_days": "number | null",
  "payment_schedule": "Monthly | Quarterly | Annual | One-time | Other | null",
  "currency": "ISO-4217 | null",
  "late_payment_interest_rate_percent": "number | null",
  "dispute_notice_period_days": "number | null",
  "suspension_right": "boolean | null",
  "prepayment_required": "boolean | null"
}
```

**Rules:**
- `payment_terms_days`: Net 30 → 30, Net 60 → 60
- `payment_schedule`: Must match enum exactly
- Interest rates as percentages (1.5% → 1.5)

---

## 3. products_services

```json
[
  {
    "product_name": "string (REQUIRED)",
    "product_type": "Credits | Storage | Data Transfer | Professional Services | Other (REQUIRED)",
    "region": "string | null",
    "capacity_value": "number | null",
    "capacity_unit": "string | null",
    "price_per_unit": "number | null",
    "annual_amount": "number | null"
  }
]
```

**Rules:**
- `product_name` and `product_type` are REQUIRED
- `product_type` must match enum exactly
- Split capacity into `capacity_value` (number) and `capacity_unit` (string)

---

## 4. parties

```json
[
  {
    "name": "string (REQUIRED)",
    "role": "Vendor | Client | Partner | Other (REQUIRED)",
    "contact_name": "string | null",
    "contact_title": "string | null"
  }
]
```

**Rules:**
- `name` and `role` are REQUIRED
- `role` must match enum exactly

---

## 5. special_terms

```json
[
  {
    "term_type": "Payment Deviation | Renewal / Pricing | SLA Deviation | Termination Right | Liability Cap | Indemnification | IP Ownership | Data Residency | Compliance | Custom (REQUIRED)",
    "description": "string (REQUIRED)",
    "key_values": {
      "key": "value (numeric where appropriate)"
    },
    "requires_approval": "boolean | null",
    "risk_level": "Low | Medium | High | null"
  }
]
```

**Rules:**
- `term_type` and `description` are REQUIRED
- `term_type` must match enum exactly
- `key_values` must contain ALL numeric values extracted
- No nested structures in `key_values` (flat key-value only)

**Example key_values:**
```json
{
  "interest_rate_percent": 1.5,
  "dispute_notice_period_days": 15,
  "credit_cap_percent": 50,
  "consecutive_months_for_termination": 3
}
```

---

## 6. renewal_terms

```json
{
  "auto_renewal": "boolean | null",
  "notice_period_days": "number | null",
  "max_price_increase_percent": "number | null",
  "price_adjustment_basis": "string | null"
}
```

---

## 7. termination_clauses

```json
{
  "termination_for_convenience": "boolean | null",
  "termination_for_cause": "boolean | null",
  "data_retrieval_period_days": "number | null",
  "data_deletion_period_days": "number | null"
}
```

---

## 8. service_level_agreements

```json
{
  "availability_commitments": {},
  "credit_cap_percent": "number | null",
  "measurement_period": "string | null"
}
```

---

## 9. compliance_requirements

```json
{
  "standards": ["string"],
  "audit_rights": "boolean | null"
}
```

**Example:**
```json
{
  "standards": ["SOC2", "GDPR", "HIPAA"],
  "audit_rights": true
}
```

---

## 10. data_residency

```json
{
  "regions_allowed": ["string"],
  "restrictions": "string | null"
}
```

**Example:**
```json
{
  "regions_allowed": ["EU", "US East"],
  "restrictions": "Data must remain within EU for GDPR compliance"
}
```

---

## 11. metadata

```json
{
  "msa_type": "SaaS | Professional Services | Hybrid | Other (REQUIRED)",
  "effective_date": "YYYY-MM-DD | null",
  "execution_date": "YYYY-MM-DD | null",
  "agreement_number": "string | null",
  "governing_law": "string | null",
  "document_version": "string | null"
}
```

**Rules:**
- `msa_type` is REQUIRED
- Dates must be YYYY-MM-DD format

---

## 12. confidence_summary (Optional)

```json
{
  "overall_confidence": "number (0-1)",
  "low_confidence_fields": ["string"]
}
```

---

## Field Name Normalization

The schema uses **snake_case** for all fields. Models may return:
- `TERM_AND_PRICING` → normalized to `term_and_pricing`
- `term_pricing` → normalized to `term_and_pricing`
- `products` → normalized to `products_services`

The `SchemaValidator` handles this automatically.

---

## Validation Rules

1. **Dates:** Must be YYYY-MM-DD or null
2. **Enums:** Must match exactly (case-sensitive)
3. **Numbers:** Must be numbers (not strings)
4. **Booleans:** Must be true/false (not "yes"/"no")
5. **Required Fields:** Only `metadata.msa_type`, `product_name`, `product_type`, `party.name`, `party.role`, `special_term.term_type`, `special_term.description`

---

## Partial Extraction Support

All fields except those marked REQUIRED are nullable/optional. This supports:
- Incomplete MSAs
- Missing information
- Partial extraction

---

## Migration Notes

If you need to change this schema:

1. **Version the schema** (e.g., `schema_v2.py`)
2. **Create migration script** to convert old → new
3. **Update all models** to use new schema
4. **Update validation logic**
5. **Document breaking changes**

---

## Implementation Files

- **Schema Definition:** `schema.py` (Pydantic models)
- **Validator:** `schema.py::SchemaValidator`
- **Integration:** `test_models.py::_post_process_extraction()`
- **Post-Processor:** `post_processor.py` (extracts values before validation)

---

## Testing

To verify schema compliance:

```python
from schema import SchemaValidator, MSASchema

validator = SchemaValidator()
normalized = validator.validate_and_normalize(extracted_data)

# This will raise ValidationError if schema is violated
schema_instance = MSASchema(**normalized)
```

---

## Questions?

If you need to modify this schema:
1. Document the business case
2. Get approval
3. Follow migration process above

**This schema is locked for production use.**


