# MSA Parser - Master Service Agreement Information Extractor

An intelligent system to extract structured information from Master Service Agreement (MSA) documents using NLP filtering and LLM extraction.

## Overview

This system helps sales operations teams by automatically extracting key information from MSA documents to create Order Forms/Sales Orders. It uses a two-stage approach:

1. **NLP Filtering**: Reduces token usage by 50-60% by filtering out irrelevant sections
2. **LLM Extraction**: Uses state-of-the-art language models to extract structured data

## Features

- ✅ **Auto-detects MSA type** (SaaS Subscription, Professional Services, Hybrid, Other)
- ✅ **Hybrid NLP filtering** (rule-based + ML-based) for cost optimization
- ✅ **Multiple LLM model support** (Mistral 7B, DeepSeek-V2 7B, Qwen 1.5/2 7B)
- ✅ **Comprehensive data extraction** including:
  - Term & Pricing
  - Payment Terms
  - Products/Services
  - Parties
  - Special Terms (categorized)
  - Renewal Terms
  - Termination Clauses
  - SLAs
  - Compliance Requirements
  - Data Residency
- ✅ **Human-readable output** with structured summaries
- ✅ **Model comparison** for testing and evaluation

## Installation

### Prerequisites

- Python 3.8 or higher
- CUDA-capable GPU (recommended for LLM inference, but CPU works too)

### Setup

1. **Clone or navigate to the project directory**

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Download NLP models**:
```bash
# For spaCy
python3 -m spacy download en_core_web_sm

# NLTK data will be downloaded automatically on first run
```

4. **Download LLM models** (models will be downloaded automatically on first use):
   - Models are downloaded from Hugging Face automatically
   - First run will take time to download models (~14GB total)
   - Models are cached for subsequent runs

## Usage

### Basic Usage

**Note:** On macOS, use `python3` instead of `python`

```bash
python3 main.py path/to/msa_document.pdf
```

Or run interactively:
```bash
python3 main.py
# Then enter the PDF path when prompted
```

### Model Selection

When you run the script, you'll be prompted to select which models to test:

```
AVAILABLE MODELS
================================================================================
1. Mistral 7B (mistralai/Mistral-7B-Instruct-v0.2)
2. DeepSeek-V2 7B (deepseek-ai/DeepSeek-V2)
3. Qwen 2.5 7B (Qwen/Qwen2.5-7B-Instruct)
4. Qwen 2 7B (Qwen/Qwen2-7B-Instruct)
5. Test All Models
================================================================================

Enter your choice (1-5, or comma-separated for multiple):
```

- Enter a single number (1-4) to test one model
- Enter comma-separated numbers (e.g., "1,2,3") to test multiple models
- Enter "5" to test all three main models

### Output

The system displays:
- **Structured data summary** with all extracted fields
- **Human-readable text report** organized by sections
- **Model comparison** (if multiple models tested)

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed system architecture and flow diagrams.

### Pipeline Flow

```
PDF Document
    ↓
PDF Extractor (Full Text)
    ↓
NLP Filter (50-60% reduction)
    ↓
MSA Type Detector (Auto-detect)
    ↓
User Model Selection
    ↓
LLM Extractor (Structured Data)
    ↓
Result Formatter (Human-readable)
    ↓
Display Results
```

## Project Structure

```
MSA Parser/
├── main.py                 # Main application entry point
├── pdf_extractor.py        # PDF text extraction
├── nlp_filter.py           # NLP-based filtering module
├── msa_type_detector.py    # MSA type auto-detection
├── llm_extractor.py        # LLM extraction with multiple models
├── formatter.py            # Output formatting
├── requirements.txt        # Python dependencies
├── ARCHITECTURE.md         # System architecture documentation
└── README.md               # This file
```

## Extracted Data Schema

The system extracts the following structured information:

### Term & Pricing
- Subscription period (months)
- Start/End dates
- Annual commitment
- Total contract value

### Payment Terms
- Payment schedule (Annual/Quarterly/Monthly)
- Payment terms (Net 30/60/etc)
- Currency

### Products/Services
- Product name, type, region
- Capacity, unit, price
- Annual amount

### Parties
- Company names
- Roles (Client/Vendor)
- Contact information (if available)

### Special Terms (Categorized)
- Term type (Liability Cap, Data Location, etc.)
- Full description
- Key values (amounts, dates)
- Approval requirement flag

### Additional Fields
- Renewal terms
- Termination clauses
- Service Level Agreements (SLAs)
- Compliance requirements
- Data residency requirements
- Metadata (agreement number, dates, version, MSA type)

## Model Information

### Supported Models

1. **Mistral 7B** (`mistralai/Mistral-7B-Instruct-v0.2`)
   - Strong instruction following
   - Good for structured extraction

2. **DeepSeek-V2 7B** (`deepseek-ai/DeepSeek-V2`)
   - Efficient architecture
   - Good performance/size ratio

3. **Qwen 2.5 7B** (`Qwen/Qwen2.5-7B-Instruct`)
   - Excellent multilingual support
   - Strong reasoning capabilities

4. **Qwen 2 7B** (`Qwen/Qwen2-7B-Instruct`)
   - Alternative Qwen variant

### Model Selection Tips

- **For testing**: Use option 5 to test all models and compare results
- **For production**: Choose the model that gives best results for your MSA types
- **For speed**: Qwen models are often faster
- **For accuracy**: Test all and compare on your specific documents

## Error Handling

- If a model fails to load or extract, the system:
  - Shows a clear error message
  - Continues with other selected models
  - Logs errors for debugging

## Performance Notes

- **First run**: Slow due to model downloads (~14GB)
- **Subsequent runs**: Faster (models cached)
- **NLP filtering**: Reduces processing time and cost by 50-60%
- **GPU recommended**: Significantly faster inference (10-100x)
- **CPU works**: But much slower (may take minutes per extraction)

## Troubleshooting

### Model Download Issues
- Ensure stable internet connection
- Models are large (~7GB each)
- Check Hugging Face access (some models may require acceptance)

### Memory Issues
- Use quantization (enabled by default)
- Close other applications
- Consider using smaller models or CPU mode

### PDF Extraction Issues
- Try different PDF extractor (pdfplumber vs PyPDF2)
- Some PDFs may have poor text extraction (scanned images)

## Future Enhancements

- [ ] Support for more MSA types
- [ ] Fine-tuning on domain-specific MSAs
- [ ] Batch processing multiple documents
- [ ] Export to CSV/Excel
- [ ] Web interface
- [ ] API endpoint

## License

This project is for internal use to assist sales operations teams.

## Support

For issues or questions, please check the architecture documentation or review the code comments.

---

**Note**: This tool is designed to assist sales operations teams, not replace them. Always review extracted information for accuracy.



