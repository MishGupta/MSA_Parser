"""
MSA Parser - Production Script
Extracts structured data from MSA documents using Mistral-7B (via OpenRouter)
"""

import os
import json
import hashlib
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()  # Load .env file
    logger_env = logging.getLogger(__name__)
    logger_env.info("Loaded environment variables from .env file")
except ImportError:
    logging.warning("python-dotenv not installed. Install with: pip install python-dotenv")
    logging.warning("Or set environment variables manually")

# Import our modules
from pdf_extractor import PDFExtractor
from nlp_filter import NLPFilter
from msa_type_detector import MSATypeDetector

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ModelTester:
    """Test and compare multiple LLM models"""
    
    def __init__(self, pdf_path: str, use_api: bool = False):
        """
        Initialize model tester
        
        Args:
            pdf_path: Path to MSA PDF file
            use_api: If True, use API-based models (requires API keys)
                    If False, use local models (requires model downloads)
        """
        self.pdf_path = pdf_path
        self.use_api = use_api
        self.pdf_extractor = PDFExtractor()
        self.nlp_filter = NLPFilter()
        self.type_detector = MSATypeDetector()
        
        # Model configuration - MISTRAL-7B ONLY (Production Model)
        self.models = {
            "Mistral-7B": {
                "local": "mistralai/Mistral-7B-Instruct-v0.2",
                "api": "mistral",  # API endpoint name
                "api_provider": "mistral",  # For API key env var
                "openrouter": "mistralai/mistral-7b-instruct"  # OpenRouter model name (RECOMMENDED)
            }
        }
    
    def create_partial_extraction_prompt(self, section_text: str, section_name: str, msa_type: str) -> str:
        """
        Create focused prompt for partial extraction (single section only)
        
        Args:
            section_text: Text of the changed section with context
            section_name: Name of the section (e.g., "parties", "term_and_pricing")
            msa_type: Detected MSA type
            
        Returns:
            Focused prompt for extracting only this section
        """
        # Map section names to schema fields
        section_field_map = {
            "parties": "parties",
            "term_and_pricing": "term_and_pricing",
            "payment_terms": "payment_terms",
            "products_services": "products_services",
            "special_terms": "special_terms"
        }
        
        target_field = section_field_map.get(section_name, section_name)
        
        prompt = f"""You are extracting information from a Master Service Agreement document.

**IMPORTANT: Extract ONLY the {section_name} section. Do NOT extract other sections.**

DETECTED MSA TYPE: {msa_type}

TASK: Extract ONLY the {section_name} information from the text below and return a JSON object with ONLY the {target_field} field.

**ONLY EXTRACT THIS SECTION: {section_name.upper()}**

Text to extract from:
{section_text}

Return JSON in this format:
{{
  "{target_field}": {{
    // Extract only fields relevant to {section_name}
    // Follow the locked schema for this section
  }}
}}

**CRITICAL:**
- Return ONLY the {target_field} object
- Do NOT include other sections
- Do NOT include metadata, other sections, etc.
- Extract all relevant fields for this section only
"""
        return prompt
    
    def create_extraction_prompt(self, filtered_text: str, msa_type: str) -> str:
        """
        Create the extraction prompt for LLM
        
        Args:
            filtered_text: Pre-filtered text from NLP module
            msa_type: Detected MSA type
            
        Returns:
            Complete prompt for LLM
        """
        prompt = f"""You are an expert at extracting structured information from Master Service Agreement (MSA) documents.

**CRITICAL: YOU MUST CONFORM TO THE LOCKED SCHEMA. NO DEVIATIONS ALLOWED.**

TASK: Extract all relevant information from the MSA text below and return it as a valid JSON object conforming to the LOCKED SCHEMA.

DETECTED MSA TYPE: {msa_type}

**LOCKED SCHEMA - YOU MUST USE THESE EXACT FIELD NAMES:**

Root structure: term_and_pricing, payment_terms, products_services, parties, special_terms, renewal_terms, termination_clauses, service_level_agreements, compliance_requirements, data_residency, metadata

REQUIRED FIELDS TO EXTRACT (following locked schema):

1. TERM & PRICING (CRITICAL - Extract ALL numeric values):
   - initial_term_months: Initial term period in months (e.g., 36) or null. NORMALIZE: Convert years to months (1 year = 12 months). DO NOT use subscription_period_months - use initial_term_months only
   - start_date: Start date in YYYY-MM-DD format (e.g., "2025-01-01") or null. CHECK HEADER FIRST, then "effective date", "commencement date" clauses
   - end_date: End date in YYYY-MM-DD format (e.g., "2027-12-31") or null. Calculate from start_date + initial_term_months if needed
   - renewal_term_months: Renewal term period in months (e.g., 12) or null. Extract from "renewal term", "each renewal period" clauses
   - renewal_notice_period_days: Notice period required for renewal in days (e.g., 90) or null. Extract from "X days prior notice" patterns
   - auto_renewal: Boolean (true/false) - Does agreement auto-renew? Look for "automatic renewal", "auto-renew", "renews automatically"
   - annual_commitment: Annual commitment amount in USD (numeric, no currency symbol, e.g., 100000). Also called ACV (Annual Contract Value)
   - total_contract_value: Total contract value in USD (numeric, no currency symbol, e.g., 300000). Also called TCV. Calculate: annual_commitment × (subscription_period_months / 12) if available

2. PAYMENT TERMS (CRITICAL - Extract ALL payment mechanics, not just clauses):
   - payment_terms_days: Payment terms in days as NUMBER (e.g., 30 for "Net 30", 60 for "Net 60") or null. Extract from "Net 30", "Net 60", "due within X days" patterns
   - payment_schedule: One of "Annual", "Quarterly", "Monthly", "One-time", "Other", or null. CRITICAL: Extract from "invoiced annually", "billed quarterly", "monthly billing", "annual payment", "quarterly payment" patterns. This is VERY IMPORTANT - do not leave null if payment frequency is mentioned.
   - currency: Currency code as ISO-4217 (e.g., "USD", "EUR", "GBP") or null. CRITICAL: Extract from currency mentions, pricing sections, payment clauses, or "$" symbol (indicates USD). Look for "USD", "US Dollar", "$", "EUR", "Euro", etc.
   - late_payment_interest_rate_percent: Late payment interest rate as percentage per month (e.g., 1.5) or null. Extract from "X% per month" or "one and one-half percent" patterns
   - dispute_notice_period_days: Days within which invoice disputes must be raised (e.g., 15) or null. Extract from "X days of invoice date" patterns
   - suspension_right: Boolean (true/false) - Can vendor suspend services for non-payment? Look for "suspend services", "suspension for non-payment"
   - prepayment_required: Boolean (true/false) - Is prepayment required? Look for "prepayment", "advance payment", "payment in advance"

3. PRODUCTS/SERVICES (array of objects):
   Each product should have:
   - product_name: Name of product/service (e.g., "Snowflake Credits", "Storage")
   - product_type: Type (e.g., "Credits", "Storage", "Data Transfer")
   - region: Region if specified (e.g., "US West", "EU") or null
   - capacity_value: Capacity value as NUMBER ONLY (e.g., 2) or null. MUST be separate from capacity_unit
   - capacity_unit: Capacity unit as STRING (e.g., "Credits", "TB", "GB", "TB/m") or null. MUST be separate from capacity_value
   - price_per_unit: Price per unit (numeric) or null
   - annual_amount: Annual amount (numeric) or null
   CRITICAL: If capacity is "2 Credits", split into capacity_value: 2, capacity_unit: "Credits"

4. PARTIES (array of objects):
   Each party should have:
   - name: Company name (e.g., "Snowflake Inc.", "AppZen Inc.")
   - role: "Client" or "Vendor" or null
   - contact_name: Contact person name if mentioned or null
   - contact_title: Contact person title if mentioned or null

5. SPECIAL TERMS (array of objects) - EXTRACT ALL NUMERIC VALUES:
   Each special term should have:
   - term_type: Category (e.g., "Liability Cap", "Data Residency", "Payment Deviation", "Termination Right", "SLA Deviation", "Custom Clause", "Other") or null
   - description: Full text description of the term
   - key_values: Object with ALL extracted numeric values. MUST extract:
     * Payment-related: interest_rate_percent, dispute_notice_period_days, suspension_after_days
     * Renewal/Pricing: max_increase_percent, notice_period_days, cpi_reference
     * SLA: credit_cap_percent, availability_thresholds (object with ranges), consecutive_months_for_termination
     * Termination: data_retrieval_period_days, data_deletion_period_days, termination_notice_days
     * Liability: liability_cap_amount, liability_cap_multiplier
     * Example: {{"interest_rate_percent": 1.5, "dispute_notice_period_days": 15, "credit_cap_percent": 50, "consecutive_months_for_termination": 3}}
   - requires_approval: Boolean (true if non-standard, false otherwise)
   - deviation_reason: Brief explanation of why this deviates from standard (e.g., "Late payment interest applied", "Non-standard termination right") or null
   - standard_reference: Section/article reference if mentioned (e.g., "Section 4.5", "Article 13") or null
   - risk_level: DO NOT extract this - it will be calculated by rule engine. Set to null.

6. RENEWAL TERMS (structured object):
   - auto_renewal: Boolean (true/false) or null
   - notice_period_days: Number of days notice required (e.g., 90) or null
   - max_price_increase_percent: Maximum price increase percentage (e.g., 5) or null
   - price_adjustment_basis: Basis for adjustment (e.g., "CPI", "Fixed percentage") or null

7. TERMINATION CLAUSES (structured object):
   - termination_for_convenience: Boolean (true/false) or null
   - termination_for_cause: Boolean (true/false) or null
   - data_retrieval_period_days: Days allowed for data retrieval (e.g., 30) or null
   - data_deletion_period_days: Days after which data must be deleted (e.g., 60) or null

8. SERVICE LEVEL AGREEMENTS (structured object):
   - availability_commitments: Object with availability thresholds (e.g., {{"99.9%": "Standard tier"}}) or empty object
   - credit_cap_percent: Maximum service credit as percentage (e.g., 50) or null
   - measurement_period: Measurement period (e.g., "Monthly", "Quarterly") or null

9. COMPLIANCE REQUIREMENTS:
   - compliance_requirements: Text describing compliance requirements (SOC2, GDPR, HIPAA, ISO certifications, audit requirements) or null

10. DATA RESIDENCY:
    - data_residency_requirements: Text describing data location and residency requirements, or null

11. METADATA (CRITICAL - CHECK HEADER/FIRST PAGE FIRST - THESE ARE VERY IMPORTANT):
    - agreement_number: MSA agreement number if mentioned (e.g., "MSA-2024-SF-AZ-001", "Agreement No. 12345") or null. MUST CHECK: Document header, footer, first page, "Agreement Number" field, "Contract #" patterns. Search aggressively in first 2000 characters.
    - effective_date: Effective date of agreement in YYYY-MM-DD format or null. MUST CHECK: Document header first, then "Effective Date" clause, "Effective as of", "Commencement Date", first page date. Search in first 3000 characters.
    - document_version: Document version if mentioned (e.g., "2.0", "Version 1.1", "v1.0") or null. Check header, footer, or version clause
    - msa_type: Detected MSA type: "{msa_type}" (REQUIRED - always set this)
    - execution_date: Date when agreement was executed/signed in YYYY-MM-DD format or null. Look for "executed on", "signed on", "Execution Date", "Date of Execution", signature dates. Search in first 3000 characters.
    - governing_law: Governing law/jurisdiction if mentioned (e.g., "California", "State of California", "New York", "Delaware") or null. Look for "governed by", "laws of", "jurisdiction", "State of" clauses. Extract state/jurisdiction name only (not full sentence). Search in first 5000 characters.
    - contract_type: Type of contract if mentioned (e.g., "Master Service Agreement", "Enterprise Agreement") or null

CRITICAL EXTRACTION INSTRUCTIONS:

1. HEADER EXTRACTION (DO THIS FIRST):
   - ALWAYS check the FIRST PAGE and HEADER for: agreement_number, effective_date, execution_date, document_version
   - These are often in document headers/footers, not in body text
   - If found in header, extract them even if not mentioned in body

2. NUMERIC VALUE EXTRACTION (MANDATORY):
   - Extract ALL numbers from special terms: percentages, dollar amounts, days, months, thresholds
   - Payment: interest rates (%), dispute periods (days), suspension triggers
   - SLA: credit caps (%), availability thresholds (%), consecutive months
   - Renewal: increase percentages (%), notice periods (days)
   - Termination: data retention (days), deletion periods (days)
   - DO NOT leave key_values empty if numbers are present in the text

3. NORMALIZATION (REQUIRED):
   - Dates: Parse all formats → YYYY-MM-DD. "January 1, 2025" → "2025-01-01", "Q1 2025" → "2025-01-01", "end of year" → "2025-12-31"
   - Durations: Convert to months. "3 years" → 36, "12 months" → 12, "1 year" → 12
   - Amounts: Remove currency symbols and commas. "$1.2M" → 1200000, "1,200,000" → 1200000, "$1.2 million" → 1200000
   - Percentages: Extract as numbers. "1.5%" → 1.5, "fifty percent" → 50

4. DECISION SIGNALS (NOT JUST TEXT):
   - Extract: auto_renewal (true/false), suspension_right (true/false), prepayment_required (true/false)
   - Extract: risk_level based on potential business impact
   - Extract: deviation_reason explaining why approval is needed
   - Extract: ALL numeric limits, thresholds, caps, periods

5. CALCULATIONS:
   - TCV = annual_commitment × (initial_term_months / 12) if both available
   - end_date = start_date + initial_term_months if both available

6. GENERAL RULES:
   - Return ONLY valid JSON, no markdown formatting, no explanations
   - Use null for missing values (not empty strings or empty arrays)
   - Extract all information you can find, even if incomplete
   - Be thorough - extract EVERYTHING mentioned in the document
   - If a field is not found, set it to null
   - Arrays should be empty arrays [] if no items found

MSA TEXT TO EXTRACT FROM:
{filtered_text[:6000]}  # Limit to avoid token limits

Return the JSON object now:"""

        return prompt
    
    def extract_with_local_model(self, model_name: str, model_path: str, prompt: str) -> Dict[str, Any]:
        """Extract using local model (requires model download)"""
        try:
            from llm_extractor import LLMExtractor, LLMModel
            
            # Map model name to LLMModel enum
            model_mapping = {
                "DeepSeek-V3.2": LLMModel.DEEPSEEK_V2_7B,  # May need to add V3.2 to enum
                "Qwen-2.5-7B": LLMModel.QWEN_1_5_7B,
                "Mistral-7B": LLMModel.MISTRAL_7B,
                "DeepSeek-V2-7B": LLMModel.DEEPSEEK_V2_7B
            }
            
            # For now, use the available enum values
            # You may need to update LLMModel enum to include all models
            logger.warning(f"Using local model extraction for {model_name}")
            logger.warning("Note: You may need to update LLMModel enum with all model paths")
            
            # This is a placeholder - actual implementation depends on your LLM extractor
            return {
                "error": "Local model extraction not fully implemented. Use API mode or implement local model loading."
            }
            
        except Exception as e:
            logger.error(f"Error with local model {model_name}: {e}")
            return {"error": str(e)}
    
    def extract_with_api(self, model_name: str, model_config: Dict, prompt: str) -> Dict[str, Any]:
        """Extract using API (requires API keys)"""
        try:
            import requests
            
            # Check if using OpenRouter (preferred for DeepSeek models and others)
            openrouter_key = os.getenv("OPENROUTER_API_KEY")
            openrouter_model = model_config.get("openrouter")
            use_openrouter = openrouter_key is not None and openrouter_model is not None
            
            if use_openrouter:
                # Use OpenRouter API
                logger.info(f"Using OpenRouter API for {model_name} (model: {openrouter_model})")
                return self._extract_with_openrouter(model_name, model_config, prompt, openrouter_key)
            
            # Use direct API providers
            api_provider = model_config["api_provider"]
            api_key_env = f"{api_provider.upper()}_API_KEY"
            api_key = os.getenv(api_key_env)
            
            if not api_key:
                return {
                    "error": f"API key not found. Please set {api_key_env} in .env file or as environment variable. Alternatively, set OPENROUTER_API_KEY to use OpenRouter."
                }
            
            logger.info(f"Using API key from {api_key_env} (key length: {len(api_key) if api_key else 0})")
            
            # Different API providers have different endpoints
            if api_provider == "deepseek":
                # DeepSeek API
                response = requests.post(
                    "https://api.deepseek.com/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "deepseek-chat",
                        "messages": [
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.1,
                        "max_tokens": 2000
                    }
                )
                
                # Check for authentication errors
                if response.status_code == 401:
                    error_detail = response.text
                    return {
                        "success": False,
                        "error": f"401 Unauthorized - Your DeepSeek API key is invalid or expired. Please check your API key at https://platform.deepseek.com/. Error: {error_detail[:200]}"
                    }
                
                # Check for payment required
                if response.status_code == 402:
                    return {
                        "success": False,
                        "error": "402 Payment Required - Your DeepSeek API account needs credits. Please add credits to your account at https://platform.deepseek.com/"
                    }
                
                response.raise_for_status()
                result = response.json()
                generated_text = result["choices"][0]["message"]["content"]
                
            elif api_provider == "qwen":
                # Qwen API (via DashScope)
                try:
                    import dashscope
                    dashscope.api_key = api_key
                    
                    from dashscope import Generation
                    response = Generation.call(
                        model="qwen-turbo",  # or "qwen-plus", "qwen-max"
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.1,
                        max_tokens=2000
                    )
                    
                    # Check for errors in response
                    if response is None:
                        return {
                            "success": False,
                            "error": "Qwen API returned None. Check your API key and account status at https://dashscope.aliyun.com/"
                        }
                    
                    if not hasattr(response, 'output') or response.output is None:
                        error_msg = "Unknown error"
                        if hasattr(response, 'message'):
                            error_msg = response.message
                        elif hasattr(response, 'status_code'):
                            error_msg = f"Status code: {response.status_code}"
                        return {
                            "success": False,
                            "error": f"Qwen API error: {error_msg}. Check your API key and account at https://dashscope.aliyun.com/"
                        }
                    
                    if not hasattr(response.output, 'choices') or not response.output.choices:
                        return {
                            "success": False,
                            "error": "Qwen API returned no choices. Check your API key and model availability at https://dashscope.aliyun.com/"
                        }
                    
                    generated_text = response.output.choices[0].message.content
                except ImportError:
                    return {
                        "success": False,
                        "error": "dashscope module not found. Install with: python3 -m pip install dashscope"
                    }
                except Exception as e:
                    return {
                        "success": False,
                        "error": f"Qwen API error: {str(e)}. Check your API key at https://dashscope.aliyun.com/"
                    }
                
            elif api_provider == "mistral":
                # Mistral API
                response = requests.post(
                    "https://api.mistral.ai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "mistral-medium",  # or "mistral-small", "mistral-large"
                        "messages": [
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.1,
                        "max_tokens": 2000
                    }
                )
                response.raise_for_status()
                result = response.json()
                generated_text = result["choices"][0]["message"]["content"]
            
            else:
                return {"error": f"Unknown API provider: {api_provider}"}
            
            # Extract JSON from response
            json_text = self._extract_json_from_text(generated_text)
            
            try:
                extracted_data = json.loads(json_text)
                
                # Post-process to add missing decision-ready signals
                extracted_data = self._post_process_extraction(extracted_data, model_name)
                
                return {
                    "success": True,
                    "data": extracted_data,
                    "raw_output": generated_text
                }
            except json.JSONDecodeError as e:
                # Try to fix common JSON issues (self-healing)
                fixed_json = self._fix_json(json_text)
                try:
                    extracted_data = json.loads(fixed_json)
                    
                    # Post-process to add missing decision-ready signals
                    extracted_data = self._post_process_extraction(extracted_data, model_name)
                    
                    logger.warning(f"Fixed JSON parsing error for {model_name}")
                    return {
                        "success": True,
                        "data": extracted_data,
                        "raw_output": generated_text,
                        "json_fixed": True
                    }
                except json.JSONDecodeError:
                    # Still failed, return error with raw output
                    return {
                        "success": False,
                        "error": f"JSON parsing error: {e}. Raw output saved for review.",
                        "raw_output": generated_text,
                        "extracted_json_attempt": json_text[:500]  # First 500 chars for debugging
                    }
                
        except Exception as e:
            logger.error(f"Error with API model {model_name}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _extract_with_openrouter(self, model_name: str, model_config: Dict, prompt: str, api_key: str) -> Dict[str, Any]:
        """Extract using OpenRouter API with retry logic"""
        import requests
        import time
        
        openrouter_model = model_config.get("openrouter")
        if not openrouter_model:
            return {
                "success": False,
                "error": f"OpenRouter model name not configured for {model_name}"
            }
        
        logger.info(f"Using OpenRouter model: {openrouter_model}")
        
        # Retry logic for rate limits
        max_retries = 3
        retry_delay = 5  # Start with 5 seconds
        
        for attempt in range(max_retries):
            try:
                response = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                        "HTTP-Referer": "https://github.com/your-repo",  # Optional: for tracking
                        "X-Title": "MSA Parser"  # Optional: for tracking
                    },
                    json={
                        "model": openrouter_model,
                        "messages": [
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.1,
                        "max_tokens": 4000  # Increased for Mistral to avoid truncation
                    }
                )
                
                # Check for rate limit (429)
                if response.status_code == 429:
                    if attempt < max_retries - 1:
                        retry_after = response.headers.get('Retry-After')
                        wait_time = int(retry_after) if retry_after else retry_delay * (2 ** attempt)
                        logger.warning(f"Rate limit hit for {model_name}. Waiting {wait_time} seconds before retry {attempt + 1}/{max_retries}...")
                        time.sleep(wait_time)
                        continue
                    else:
                        return {
                            "success": False,
                            "error": f"429 Too Many Requests - Rate limit exceeded. Please wait a few minutes and try again, or check your OpenRouter account limits at https://openrouter.ai/"
                        }
                
                # Check for errors
                if response.status_code == 400:
                    error_detail = response.text
                    try:
                        error_json = response.json()
                        error_msg = error_json.get("error", {}).get("message", error_detail)
                    except:
                        error_msg = error_detail
                    return {
                        "success": False,
                        "error": f"400 Bad Request - Model '{openrouter_model}' may not be available or name is incorrect. Check available models at https://openrouter.ai/models. Error: {error_msg[:300]}"
                    }
                
                if response.status_code == 401:
                    error_detail = response.text
                    return {
                        "success": False,
                        "error": f"401 Unauthorized - Your OpenRouter API key is invalid. Please check your API key at https://openrouter.ai/. Error: {error_detail[:200]}"
                    }
                
                if response.status_code == 402:
                    return {
                        "success": False,
                        "error": "402 Payment Required - Your OpenRouter account needs credits. Please add credits at https://openrouter.ai/"
                    }
                
                # If we get here, request was successful
                response.raise_for_status()
                result = response.json()
                
                if "choices" not in result or not result["choices"]:
                    return {
                        "success": False,
                        "error": f"OpenRouter API returned no choices. Response: {result}"
                    }
                
                generated_text = result["choices"][0]["message"]["content"]
                
                # Extract JSON from response
                json_text = self._extract_json_from_text(generated_text)
                
                try:
                    extracted_data = json.loads(json_text)
                    
                    # Post-process to add missing decision-ready signals
                    extracted_data = self._post_process_extraction(extracted_data, model_name)
                    
                    return {
                        "success": True,
                        "data": extracted_data,
                        "raw_output": generated_text
                    }
                except json.JSONDecodeError as e:
                    # Try to fix common JSON issues (self-healing)
                    fixed_json = self._fix_json(json_text)
                    try:
                        extracted_data = json.loads(fixed_json)
                        
                        # Post-process to add missing decision-ready signals
                        extracted_data = self._post_process_extraction(extracted_data, model_name)
                        
                        logger.warning(f"Fixed JSON parsing error for {model_name}")
                        return {
                            "success": True,
                            "data": extracted_data,
                            "raw_output": generated_text,
                            "json_fixed": True
                        }
                    except json.JSONDecodeError:
                        return {
                            "success": False,
                            "error": f"JSON parsing error: {e}. Raw output saved for review.",
                            "raw_output": generated_text,
                            "extracted_json_attempt": json_text[:500]
                        }
                        
            except Exception as e:
                if attempt < max_retries - 1:
                    logger.warning(f"Error on attempt {attempt + 1}/{max_retries} for {model_name}: {e}. Retrying...")
                    time.sleep(retry_delay * (2 ** attempt))
                    continue
                else:
                    logger.error(f"Error with OpenRouter API for {model_name} after {max_retries} attempts: {e}")
                    return {
                        "success": False,
                        "error": str(e)
                    }
        
        # If we exhausted all retries without returning, return error
        return {
            "success": False,
            "error": f"Failed to extract with {model_name} after {max_retries} attempts"
        }
    
    def _extract_json_from_text(self, text: str) -> str:
        """Extract JSON object from LLM response"""
        # Remove markdown code blocks if present
        text = text.strip()
        if text.startswith('```json'):
            text = text[7:]  # Remove ```json
        if text.startswith('```'):
            text = text[3:]  # Remove ```
        if text.endswith('```'):
            text = text[:-3]  # Remove closing ```
        text = text.strip()
        
        # Try to find JSON object
        json_start = text.find('{')
        json_end = text.rfind('}') + 1
        
        if json_start != -1 and json_end > json_start:
            return text[json_start:json_end]
        
        # If no JSON found, return empty dict
        return "{}"
    
    def _fix_json(self, json_text: str) -> str:
        """Try to fix common JSON issues"""
        import re
        
        # Remove trailing commas before } or ]
        json_text = re.sub(r',(\s*[}\]])', r'\1', json_text)
        
        # Remove comments (// or /* */)
        json_text = re.sub(r'//.*?$', '', json_text, flags=re.MULTILINE)
        json_text = re.sub(r'/\*.*?\*/', '', json_text, flags=re.DOTALL)
        
        # Fix unescaped newlines in strings (common Mistral issue)
        # Replace unescaped newlines within string values with \n
        json_text = re.sub(r':\s*"([^"]*)\n([^"]*)"', r': "\1\\n\2"', json_text)
        
        # Fix missing commas between object properties
        json_text = re.sub(r'}\s*"', r'}, "', json_text)
        json_text = re.sub(r']\s*"', r'], "', json_text)
        json_text = re.sub(r'}\s*{', r'}, {', json_text)
        
        # Fix common issues with nested structures
        # Fix "renewal_terms": {"renewal_terms": ...} -> "renewal_terms": "..."
        json_text = re.sub(
            r'"renewal_terms":\s*\{\s*"renewal_terms":\s*"([^"]+)"\s*\}',
            r'"renewal_terms": "\1"',
            json_text,
            flags=re.DOTALL
        )
        json_text = re.sub(
            r'"termination_clauses":\s*\{\s*"termination_clauses":\s*"([^"]+)"\s*\}',
            r'"termination_clauses": "\1"',
            json_text,
            flags=re.DOTALL
        )
        json_text = re.sub(
            r'"service_level_agreements":\s*\{\s*"service_level_agreements":\s*"([^"]+)"\s*\}',
            r'"service_level_agreements": "\1"',
            json_text,
            flags=re.DOTALL
        )
        
        # Fix truncated strings (common when JSON is cut off)
        # If we see an unclosed string at the end, try to close it
        if json_text.count('"') % 2 != 0:
            # Odd number of quotes - might be unclosed string
            # Try to find and close the last unclosed string
            last_quote = json_text.rfind('"')
            if last_quote > 0:
                # Check if it's an opening quote (followed by text)
                if last_quote < len(json_text) - 1:
                    # It's an opening quote, close it
                    json_text = json_text[:last_quote+1] + '"' + json_text[last_quote+1:]
        
        return json_text
    
    def _post_process_extraction(self, extracted_data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """Post-process extracted data to add missing decision-ready signals and validate against locked schema"""
        try:
            from post_processor import PostProcessor
            from schema import SchemaValidator
            
            processor = PostProcessor()
            filtered_text = getattr(self, '_last_filtered_text', "")
            
            # Step 1: Post-process to extract numeric values and metadata
            enhanced_data = processor.process(extracted_data, filtered_text)
            logger.info(f"Post-processed extraction for {model_name}")
            
            # Step 2: Validate and normalize to locked schema
            validator = SchemaValidator()
            normalized_data = validator.validate_and_normalize(enhanced_data)
            logger.info(f"Validated and normalized to locked schema for {model_name}")
            
            return normalized_data
        except Exception as e:
            logger.warning(f"Post-processing/validation failed for {model_name}: {e}, using raw extraction")
            # Try to at least normalize field names
            try:
                from schema import SchemaValidator
                validator = SchemaValidator()
                return validator.validate_and_normalize(extracted_data)
            except:
                return extracted_data
    
    def test_all_models(self, check_changes: bool = True) -> Dict[str, Dict[str, Any]]:
        """
        Extract MSA data using Mistral-7B (production model)
        
        Args:
            check_changes: If True, check for document changes before parsing
        
        Returns:
            Dictionary with extraction results
        """
        logger.info(f"Starting model testing on: {self.pdf_path}")
        
        # Step 1: Extract and filter text (CHEAP - no LLM cost)
        logger.info("Step 1: Extracting and filtering text...")
        pdf_result = self.pdf_extractor.extract_text(self.pdf_path)
        full_text = pdf_result['text']
        
        filter_result = self.nlp_filter.filter_relevant_sections(full_text)
        filtered_text = filter_result['filtered_text']
        
        type_result = self.type_detector.detect_type(filtered_text)
        msa_type = type_result['type']
        
        logger.info(f"Filtered text: {len(filtered_text)} chars")
        logger.info(f"Detected MSA type: {msa_type}")
        
        # Store filtered text for post-processing
        self._last_filtered_text = filtered_text
        
        # Step 2: Check for changes BEFORE parsing (if enabled)
        # Uses text diff approach (no .txt files saved, extracts old text from stored PDF)
        stored_data = None
        change_check_result = None
        if check_changes:
            try:
                from change_detector import ChangeDetector
                change_detector = ChangeDetector()
                
                logger.info("Step 2: Checking for document changes (text diff comparison)...")
                change_check_result = change_detector.check_for_changes(
                    self.pdf_path,
                    new_text=full_text  # Pass extracted text (in memory, not saved)
                )
                
                if not change_check_result.get("changed", True):
                    # No changes detected - use stored data!
                    stored_data = change_check_result.get("stored_extraction")
                    logger.info("✅ No changes detected (formatting only)")
                    logger.info("💰 Using stored extracted data - no LLM parsing needed!")
                    
                    # Return stored data as if we extracted it
                    results = {
                        "Mistral-7B": {
                            "success": True,
                            "data": stored_data,
                            "from_cache": True,
                            "change_check": change_check_result
                        }
                    }
                    return results
                
                # Changes detected
                needs_full_parse = change_check_result.get("needs_full_parse", True)
                stored_data = change_check_result.get("stored_extraction")
                
                if needs_full_parse:
                    logger.info("ℹ️  Document changed significantly - full parse needed")
                else:
                    logger.info("ℹ️  Document changed (minor) - partial parse possible")
                    logger.info(f"   Changed sections: {change_check_result.get('changed_sections', [])}")
                    
            except ImportError:
                logger.warning("ChangeDetector not available. Skipping change detection.")
            except Exception as e:
                logger.warning(f"Change detection failed: {e}. Continuing with extraction.")
                change_check_result = None
        
        # Step 3: Parse with LLM (full or partial based on change detection)
        needs_full_parse = change_check_result.get("needs_full_parse", True) if change_check_result else True
        changed_sections = change_check_result.get("changed_sections", []) if change_check_result else []
        
        if not needs_full_parse and changed_sections and stored_data:
            # Partial parsing - only parse changed sections
            logger.info(f"\n{'='*80}")
            logger.info(f"Step 3: Partial parsing (changed sections only)")
            logger.info(f"{'='*80}")
            
            try:
                from merge_manager import MergeManager
                merge_manager = MergeManager()
                
                # Extract changed sections with context
                changed_sections_with_context = change_check_result.get("changed_sections", [])
                
                # For each changed section, create focused prompt
                partial_extractions = {}
                for section_info in changed_sections_with_context:
                    section_name = section_info.get("section_name")
                    section_text = section_info.get("section_text")
                    
                    logger.info(f"Parsing section: {section_name}")
                    
                    # Create focused prompt for this section
                    focused_prompt = self.create_partial_extraction_prompt(
                        section_text, section_name, msa_type
                    )
                    
                    # Extract with LLM
                    model_name = "Mistral-7B"
                    model_config = self.models[model_name]
                    
                    if self.use_api:
                        section_result = self.extract_with_api(model_name, model_config, focused_prompt)
                    else:
                        section_result = self.extract_with_local_model(model_name, model_config["local"], focused_prompt)
                    
                    if section_result.get("success") or "data" in section_result:
                        partial_extractions[section_name] = section_result.get("data", {})
                
                # Merge partial extractions with stored data
                logger.info("Merging partial extractions with stored data...")
                merged_data = merge_manager.merge_extractions(
                    stored_data,
                    partial_extractions,
                    [s.get("section_name") for s in changed_sections_with_context]
                )
                
                # Validate merged extraction
                logger.info("Validating merged extraction...")
                validation_result = merge_manager.validate_merged_extraction(merged_data)
                
                if validation_result.get("warnings"):
                    for warning in validation_result["warnings"]:
                        logger.warning(f"⚠️  {warning}")
                
                if validation_result.get("errors"):
                    for error in validation_result["errors"]:
                        logger.error(f"❌ {error}")
                
                # Return merged result
                results = {
                    "Mistral-7B": {
                        "success": True,
                        "data": validation_result.get("validated_data", merged_data),
                        "from_partial_parse": True,
                        "change_check": change_check_result,
                        "validation": validation_result
                    }
                }
                
                logger.info("✅ Partial parsing and merging successful")
                return results
                
            except ImportError:
                logger.warning("MergeManager not available. Falling back to full parse.")
            except Exception as e:
                logger.warning(f"Partial parsing failed: {e}. Falling back to full parse.")
        
        # Full parsing (either needed or fallback)
        logger.info(f"\n{'='*80}")
        logger.info(f"Step 3: Full extraction with Mistral-7B (Production Model)")
        logger.info(f"{'='*80}")
        
        # Create prompt
        prompt = self.create_extraction_prompt(filtered_text, msa_type)
        
        results = {}
        model_name = "Mistral-7B"
        model_config = self.models[model_name]
        
        try:
            if self.use_api:
                result = self.extract_with_api(model_name, model_config, prompt)
            else:
                result = self.extract_with_local_model(model_name, model_config["local"], prompt)
            
            results[model_name] = result
            
            if result.get("success") or "data" in result:
                logger.info(f"✅ {model_name}: Extraction successful")
                
                # Validate if we have merge manager
                try:
                    from merge_manager import MergeManager
                    merge_manager = MergeManager()
                    validation_result = merge_manager.validate_merged_extraction(result.get("data", {}))
                    
                    if validation_result.get("warnings"):
                        for warning in validation_result["warnings"]:
                            logger.warning(f"⚠️  {warning}")
                    
                    if validation_result.get("errors"):
                        for error in validation_result["errors"]:
                            logger.error(f"❌ {error}")
                    
                    # Update result with validated data
                    if validation_result.get("is_valid"):
                        result["data"] = validation_result.get("validated_data", result.get("data"))
                        result["validation"] = validation_result
                except:
                    pass
                
            else:
                logger.error(f"❌ {model_name}: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            logger.error(f"❌ {model_name}: Exception - {e}")
            results[model_name] = {
                "success": False,
                "error": str(e)
            }
        
        return results
    
    def save_results(self, results: Dict[str, Dict[str, Any]], output_dir: str = "test_results", 
                     save_to_storage: bool = False):
        """
        Save test results to files and optionally to Pinecone
        
        Args:
            results: Extraction results
            output_dir: Directory to save JSON files
            save_to_pinecone: If True, also save embedding to Pinecone
        """
        os.makedirs(output_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save individual model results
        for model_name, result in results.items():
            filename = f"{output_dir}/{model_name}_{timestamp}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump({
                    "model": model_name,
                    "timestamp": timestamp,
                    "pdf_path": self.pdf_path,
                    "result": result
                }, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved results for {model_name} to {filename}")
        
        # Save extraction result (single model now)
        summary_file = f"{output_dir}/extraction_{timestamp}.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump({
                "timestamp": timestamp,
                "pdf_path": self.pdf_path,
                "model": list(results.keys())[0] if results else "Mistral-7B",
                "result": list(results.values())[0] if results else {}
            }, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved extraction result to {summary_file}")
        
        # Save to storage if requested (for change detection)
        if save_to_storage:
            try:
                from change_detector import ChangeDetector
                change_detector = ChangeDetector()
                
                # Get extracted data
                model_name = list(results.keys())[0] if results else "Mistral-7B"
                result = results.get(model_name, {})
                extracted_data = result.get("data", {})
                
                if extracted_data:
                    # Calculate PDF hash
                    pdf_hash = change_detector.get_pdf_hash(self.pdf_path)
                    
                    # Save extraction JSON
                    success = change_detector.save_extraction(pdf_hash, extracted_data)
                    if success:
                        logger.info("✅ Saved extraction to storage")
                    else:
                        logger.warning("⚠️  Failed to save extraction")
                    
                    # Save metadata (includes PDF path for old text extraction)
                    success_meta = change_detector.save_metadata(pdf_hash, self.pdf_path, extracted_data)
                    if success_meta:
                        logger.info("✅ Saved metadata to storage")
                    else:
                        logger.warning("⚠️  Failed to save metadata")
                else:
                    logger.warning("⚠️  No extracted data to save")
                    
            except ImportError:
                logger.warning("ChangeDetector not available. Skipping storage save.")
            except Exception as e:
                logger.error(f"Failed to save to storage: {e}")
        
        return summary_file
    
    def print_comparison(self, results: Dict[str, Dict[str, Any]]):
        """Print extraction results"""
        print("\n" + "="*80)
        print("EXTRACTION RESULTS")
        print("="*80)
        
        for model_name, result in results.items():
            print(f"\n{'='*80}")
            print(f"MODEL: {model_name} (Production)")
            print(f"{'='*80}")
            
            if result.get("success") or "data" in result:
                data = result.get("data", {})
                print(f"✅ Status: Success")
                print(f"\nExtracted Fields:")
                
                # Show key fields
                metadata = data.get("metadata", {})
                if metadata.get("agreement_number"):
                    print(f"  Agreement Number: {metadata['agreement_number']}")
                if metadata.get("effective_date"):
                    print(f"  Effective Date: {metadata['effective_date']}")
                
                term_pricing = data.get("term_and_pricing", {})
                if term_pricing.get("start_date"):
                    print(f"  Start Date: {term_pricing['start_date']}")
                if term_pricing.get("end_date"):
                    print(f"  End Date: {term_pricing['end_date']}")
                if term_pricing.get("annual_commitment"):
                    print(f"  Annual Commitment: ${term_pricing['annual_commitment']:,.2f}")
                if term_pricing.get("total_contract_value"):
                    print(f"  Total Contract Value: ${term_pricing['total_contract_value']:,.2f}")
                
                payment_terms = data.get("payment_terms", {})
                if payment_terms.get("payment_schedule"):
                    print(f"  Payment Schedule: {payment_terms['payment_schedule']}")
                if payment_terms.get("currency"):
                    print(f"  Currency: {payment_terms['currency']}")
                
                products = data.get("products_services", [])
                if products and len(products) > 0:
                    print(f"  Products/Services Found: {len(products)}")
                
                special_terms = data.get("special_terms", [])
                if special_terms and len(special_terms) > 0:
                    print(f"  Special Terms Found: {len(special_terms)}")
                    
            else:
                print(f"❌ Status: Failed")
                print(f"  Error: {result.get('error', 'Unknown error')}")


def main():
    """Main testing function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Extract MSA data using Mistral-7B (Production Model)")
    parser.add_argument(
        "--pdf",
        type=str,
        default="Test_MSA_Document.pdf",
        help="Path to MSA PDF file"
    )
    parser.add_argument(
        "--api",
        action="store_true",
        help="Use API-based models (requires API keys)"
    )
    parser.add_argument(
        "--local",
        action="store_true",
        help="Use local models (requires model downloads)"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="test_results",
        help="Directory to save test results"
    )
    parser.add_argument(
        "--save",
        action="store_true",
        help="Save extracted data to storage for change detection"
    )
    parser.add_argument(
        "--no-change-check",
        action="store_true",
        help="Skip change detection (always re-parse)"
    )
    
    args = parser.parse_args()
    
    # Determine mode
    use_api = args.api if args.api else (not args.local)
    
    if use_api:
        print("="*80)
        print("API MODE - Checking for API keys...")
        print("="*80)
        
        # Check for OpenRouter API key (RECOMMENDED - single key for all models)
        openrouter_key = os.getenv("OPENROUTER_API_KEY")
        
        print("\nAPI Key Status:")
        if openrouter_key:
            print("  OPENROUTER_API_KEY: ✅ Found (RECOMMENDED)")
            print("\n✅ Using OpenRouter - Single API key for Mistral-7B")
        else:
            print("  OPENROUTER_API_KEY: ❌ Missing")
            print("\n⚠️  Please set OPENROUTER_API_KEY in .env file")
            print("   Get your key at: https://openrouter.ai/")
            print("   See OPENROUTER_SETUP.md for instructions")
        
        print("="*80)
        print()
        
        # Warn if no key found
        if not openrouter_key:
            print("⚠️  WARNING: OPENROUTER_API_KEY not found!")
            print("   Please create a .env file with your OpenRouter API key")
            print("   See .env.example for format")
            print("   Get your key at: https://openrouter.ai/")
            print()
    
    # Initialize tester
    tester = ModelTester(args.pdf, use_api=use_api)
    
    # Run tests (with change detection unless disabled)
    results = tester.test_all_models(check_changes=not args.no_change_check)
    
    # Print comparison
    tester.print_comparison(results)
    
    # Save results (to file and optionally to storage)
    summary_file = tester.save_results(results, args.output_dir, save_to_storage=args.save)
    
    print(f"\n{'='*80}")
    print(f"Results saved to: {summary_file}")
    if args.save:
        print("✅ Extraction saved to storage for change detection")
    print(f"{'='*80}\n")


if __name__ == "__main__":
    main()

