# MSA Parser System Architecture

## System Flow Diagram

```mermaid
flowchart TB
    subgraph Input["📄 INPUT"]
        A[MSA PDF Document]
    end
    
    subgraph Cache["💾 CACHE"]
        B[Cache Manager]
        B --> C{Cache Hit?}
        C -->|✅ Hit| D[Load Cached Results]
        C -->|❌ Miss| E[Continue Processing]
    end
    
    subgraph Preprocessing["🔍 PREPROCESSING"]
        E --> F[PDF Extractor]
        F --> G[Full Text]
        G --> H[NLP Filter<br/>Hybrid: Rule + ML]
        H --> I[Filtered Text<br/>50-60% Reduction]
        I --> J[Chunk Manager<br/>Hybrid: Section + Fixed]
        J --> K[Smart Chunks<br/>300-500 tokens]
        K --> L[MSA Type Detector]
        L --> M[Detected Type]
    end
    
    subgraph Extraction["🤖 EXTRACTION"]
        M --> N[LLM Model]
        N --> O[Parallel Processing]
        O --> P1[Chunk 1]
        O --> P2[Chunk 2]
        O --> P3[Chunk 3]
        O --> P4[Chunk N]
        
        P1 --> Q[LLM Extract]
        P2 --> Q
        P3 --> Q
        P4 --> Q
        
        Q --> R[Self-Healing JSON]
        R --> S{Valid?}
        S -->|✅| T[Extracted Data]
        S -->|❌| U[Retry 1x]
        U --> V{OK?}
        V -->|✅| T
        V -->|❌| W[Regex Fallback]
        W --> T
    end
    
    subgraph Processing["⚙️ PROCESSING"]
        T --> X[Special Terms Classifier]
        X --> Y{Rule Match?}
        Y -->|✅| Z[Classified]
        Y -->|❓| AA[LLM Fallback]
        AA --> Z
        
        Z --> AB[Schema Validator]
        AB --> AC[Date Normalize]
        AB --> AD[Amount Parse]
        AB --> AE[Validate Types]
        
        AC --> AG[Validated]
        AD --> AG
        AE --> AG
        
        AG --> AH[Chunk Merger]
        AH --> AI[Resolve Conflicts]
        AI --> AJ[Merged Data]
        
        AJ --> AK[Confidence Calc]
        AK --> AL[Consistency 40%]
        AK --> AM[LLM Conf 30%]
        AK --> AN[Clarity 30%]
        
        AL --> AO[Final Scores]
        AM --> AO
        AN --> AO
    end
    
    subgraph Output["📊 OUTPUT"]
        AO --> AP[Formatter]
        D --> AP
        AP --> AQ[Summary + Confidence]
        AP --> AR[Report + Indicators]
    end
    
    subgraph Audit["📝 AUDIT"]
        Q --> AS[Audit Logger]
        R --> AS
        T --> AS
        AS --> AT[Store Raw Results]
        AT --> AU[Auto-Cleanup]
    end
    
    subgraph CacheSave["💾 SAVE"]
        AO --> AV[Cache Manager]
        AV --> AW[Save Cache]
    end
    
    A --> B
    D --> AP
    
    style Input fill:#e3f2fd
    style Cache fill:#fff3e0
    style Preprocessing fill:#f3e5f5
    style Extraction fill:#e8f5e9
    style Processing fill:#fff9c4
    style Output fill:#fce4ec
    style Audit fill:#e0f2f1
    style CacheSave fill:#fff3e0
```

## Component Details

### 1. PDF Extractor Module
- **Input**: MSA PDF file
- **Output**: Full text with page metadata
- **Methods**: pdfplumber (primary), PyPDF2 (fallback)
- **Features**: Page-by-page extraction, metadata preservation

### 2. NLP Filter Module (Hybrid)
- **Rule-Based**: Keyword matching for relevant sections
- **ML-Based**: Relevance scoring using spaCy/NLTK
- **Output**: Filtered text (50-60% reduction)
- **Filters**: Pricing, Terms, Products, Payment, Parties, Special Terms, Renewal, Termination, SLA, Compliance
- **Threshold**: Moderate filtering (keeps most relevant sections)

### 3. Chunk Manager (NEW)
- **Strategy**: Hybrid (Section-based + Fixed-size fallback)
- **Section-Based**: Splits by logical sections (Term, Pricing, Products, etc.)
- **Fixed-Size Fallback**: 300-500 token chunks if section boundaries unclear
- **Output**: List of chunks with metadata (page numbers, section types)
- **Purpose**: Handle large documents (50-100 pages) that exceed model context limits

### 4. MSA Type Detector
- **Auto-detection** based on document structure
- **Types**: SaaS Subscription, Professional Services, Hybrid, Other
- **Method**: Pattern matching + keyword analysis
- **Output**: Detected type with confidence score and reasoning

### 5. LLM Extractor Module
- **Model Configuration**: Single model configured (no user selection in production)
- **Models Supported**: Mistral 7B, DeepSeek-V2 7B, Qwen 1.5/2 7B
- **Processing**: Parallel chunk processing (all chunks simultaneously)
- **Output**: Structured JSON data per chunk
- **Error Handling**: Continue processing other chunks if one fails

### 6. Self-Healing JSON (NEW)
- **Purpose**: Fix malformed JSON from LLM
- **Process**:
  1. Validate JSON structure
  2. If invalid → Retry with fix instruction (1 attempt)
  3. If retry fails → Regex fallback extraction (partial data)
- **Never Fails**: Always returns some data (even if partial)
- **Logging**: Logs all fixes and fallbacks for debugging

### 7. Special Terms Classifier (NEW)
- **Primary Method**: Rule-based classification
- **Categories**:
  - Liability Cap
  - Data Residency
  - Payment Deviation
  - Termination Right
  - SLA Deviation
  - IP Ownership
  - Indemnification
  - Custom Clause
  - Other
- **LLM Fallback**: For ambiguous cases that don't match rules
- **Key Value Extraction**: Extracts amounts, dates, regions, time periods
- **Approval Rules**: Extracted from document only (no defaults)
- **Learning System**: Tracks unclassified terms for future learning

### 8. Schema Validator (NEW)
- **Validation**:
  - Date normalization (all formats → YYYY-MM-DD)
  - Amount parsing (1.2M, 1,200,000, $1.2 million → numeric)
  - Payment terms validation (normalize to standard values)
  - Type validation (MSA type, currency codes)
- **Mode**: Lenient (tries to fix, logs all changes)
- **Currency**: Preserves currency symbol with amount
- **Date Formats Supported**:
  - Standard dates: "Jan 1, 2025" → "2025-01-01"
  - Quarters: "Q1 2025" → "2025-01-01" (start of quarter)
  - Relative: "30 days from signing" → calculated date
  - Vague: "end of year" → "2025-12-31"

### 9. Chunk Merger (NEW)
- **Purpose**: Merge results from multiple chunks into single structured data
- **Conflict Resolution**:
  - **Dates**: Later pages override earlier ones
  - **Products**: Merge arrays, deduplicate by product_name + region
  - **Amounts**: Use most specific/largest value
  - **Payment Terms**: Later pages override
  - **Special Terms**: Combine all (additive)
  - **Parties**: Merge arrays, deduplicate by company name
  - **Metadata**: First occurrence wins
- **Logging**: Logs all conflicts and resolutions

### 10. Data Schema (Order Form)
- Term & Pricing
- Payment Terms
- Products/Services (array)
- Parties (array)
- Special Terms (categorized + structured with approval flags)
- Renewal Terms
- Termination Clauses
- SLAs
- Compliance Requirements
- Data Residency Requirements
- Metadata

### 11. Cache Manager (NEW)
- **Purpose**: Cache expensive LLM extraction results
- **Storage**: File-based cache in `cache/` directory
- **Cache Key**: PDF file hash (SHA256) + model name
- **Features**:
  - Automatic cache lookup before processing
  - Cache hit → Load and return immediately
  - Cache miss → Process and save results
  - Auto-cleanup: Delete cache files older than configured days
- **Invalidation**: 
  - Manual: `--no-cache` flag
  - Automatic: If PDF file modified (hash changes)
- **Benefits**: Saves time and cost when reprocessing same PDF

### 12. Confidence Calculator (NEW)
- **Purpose**: Calculate confidence scores for each extracted field
- **Method**: Weighted combination of three factors
  - **Detection Consistency (40%)**: Same value found across multiple chunks?
  - **LLM Self-Evaluation (30%)**: LLM's own confidence rating
  - **Text Clarity (30%)**: How explicit/clear was the source text?
- **Output**: Confidence score (0-1) per field
- **Display**: Integrated into output (shown alongside each field)
- **Use Case**: Helps users identify which fields need manual review

### 13. Audit Logger (NEW)
- **Purpose**: Store raw chunk results for debugging and audit trail
- **Storage**: JSON files in `audit/` directory, organized by PDF hash
- **What's Stored**:
  - Raw LLM output (before self-healing)
  - After self-healing JSON
  - After schema validation
  - Chunk metadata (page numbers, section type)
  - Processing timestamps
- **Auto-Cleanup**: Delete audit files after configured number of days
- **Benefits**: 
  - Debug extraction issues
  - Analyze failures to improve prompts
  - Full transparency and audit trail

### 14. Result Formatter
- **Input**: Merged structured JSON data with confidence scores
- **Output**: 
  - Structured data summary (with confidence indicators)
  - Human-readable text report (with confidence scores displayed)
- **Format**: Normal text (not JSON/CSV)
- **Confidence Display**: Shows confidence score next to each field (e.g., "Start Date: 2025-01-01 [Confidence: 0.95]")

## Data Flow

```
PDF Document
    ↓
Cache Manager (Check cache by PDF hash)
    ├─ Cache Hit → Load and return
    └─ Cache Miss → Continue
        ↓
PDF Extractor (Full Text)
        ↓
NLP Filter (50-60% reduction)
        ↓
Chunk Manager (Hybrid chunking)
        ↓
MSA Type Detector (Auto-detect)
        ↓
Parallel Chunk Processing (All chunks simultaneously)
        ↓
Audit Logger (Store raw chunk results)
        ↓
Self-Healing JSON (1 retry + regex fallback)
        ↓
Special Terms Classifier (Rule-based + LLM fallback)
        ↓
Schema Validator (Lenient with logging)
        ↓
Chunk Merger (Smart conflict resolution)
        ↓
Confidence Calculator (Per-field confidence scores)
        ↓
Cache Manager (Save results to cache)
        ↓
Result Formatter (Human-readable output with confidence)
        ↓
Display Results
```

## Parallel Processing Flow

```
Chunk 1 ──┐
Chunk 2 ──┤
Chunk 3 ──┼──→ All processed simultaneously
Chunk 4 ──┤
Chunk 5 ──┘
    ↓
Results merged in order
```

## Error Handling Flow

```
Chunk Processing
    ↓
LLM Extraction
    ↓
JSON Validation
    ├─ Valid → Continue
    ├─ Invalid → Retry (1 attempt)
    │   ├─ Success → Continue
    │   └─ Failure → Regex Fallback
    └─ Fallback → Partial Extraction (never fails completely)
```

## Conflict Resolution Rules

### Date Fields
- **Rule**: Later pages override earlier ones
- **Reason**: Amendments are usually in later pages
- **Example**: Start date in page 5 vs page 20 → Use page 20

### Products/Services
- **Rule**: Merge arrays, deduplicate by product_name + region
- **Reason**: Same product may appear in multiple sections
- **Example**: "Snowflake Credits" in chunk 1 and 3 → Merge details

### Amounts
- **Rule**: Use most specific/largest value
- **Reason**: Conservative approach, prefer explicit values
- **Example**: $100K vs $100,000 → Use $100,000 (more specific)

### Special Terms
- **Rule**: Combine all (additive)
- **Reason**: Multiple special terms are valid
- **Example**: Liability cap + Data residency → Both included

### Payment Terms
- **Rule**: Later pages override
- **Reason**: Payment terms may be amended
- **Example**: "Net 30" in page 10 vs "Net 60" in page 25 → Use "Net 60"

## Key Improvements

### 1. Chunk Manager
- **Problem Solved**: Large documents (50-100 pages) exceed model context
- **Solution**: Smart chunking preserves section boundaries
- **Benefit**: More accurate extraction, handles any document size

### 2. Self-Healing JSON
- **Problem Solved**: LLMs sometimes produce malformed JSON
- **Solution**: Automatic retry + regex fallback
- **Benefit**: Higher success rate, never completely fails

### 3. Schema Validator
- **Problem Solved**: Inconsistent data formats from LLM
- **Solution**: Normalization and validation
- **Benefit**: Clean, consistent output ready for use

### 4. Special Terms Classifier
- **Problem Solved**: Special terms need categorization and approval flags
- **Solution**: Rule-based + LLM fallback + learning system
- **Benefit**: Better organization, easier review process

### 5. Chunk Merger
- **Problem Solved**: Multiple chunks produce conflicting data
- **Solution**: Smart conflict resolution rules
- **Benefit**: Single, accurate merged result

### 6. Parallel Processing
- **Problem Solved**: Sequential processing is slow
- **Solution**: Process all chunks simultaneously
- **Benefit**: Faster extraction (same cost, better speed)

## Configuration

### Model Selection
- **Testing Phase**: Manual model selection for comparison
- **Production**: Single model configured via config file
- **Config File**: `config.yaml` or environment variable

### Approval Rules
- **Source**: Extracted from document only
- **No Defaults**: System doesn't assume default rules
- **If Not Found**: `requires_approval` set to `false` or `null`
- **User Decision**: Users review and decide based on extracted data

## Performance Characteristics

- **Chunking**: O(n) where n = number of sections
- **Parallel Processing**: All chunks processed simultaneously
- **Cost**: Same as sequential (same number of LLM calls)
- **Speed**: Significantly faster (parallel execution)
- **Memory**: Higher peak usage (all chunks in memory)

## Configuration

### Cache Settings
- **Location**: `cache/` directory in project root
- **Cleanup**: Auto-delete cache files older than configured days (default: 30 days)
- **Key Format**: `{pdf_hash}_{model_name}.json`

### Audit Settings
- **Location**: `audit/` directory in project root
- **Cleanup**: Auto-delete audit files older than configured days (default: 90 days)
- **Structure**: Organized by PDF hash, includes timestamps

### Confidence Settings
- **Display**: Integrated into output (shown with each field)
- **Format**: `Field Name: Value [Confidence: 0.95]`
- **No Threshold Flagging**: All fields shown regardless of confidence level

## Future Enhancements

- [ ] Learning system for special terms classification
- [ ] Pattern library for common MSA structures
- [ ] Batch processing multiple documents
- [ ] Web interface for easier use
- [ ] API endpoint for integration
- [ ] Fine-tuning on domain-specific MSAs
- [ ] Configurable cache/audit retention periods
- [ ] Cache statistics and monitoring
