# Quick Start Guide

## Python Setup (macOS)

On macOS, use `python3` instead of `python`:

```bash
# Check Python version
python3 --version

# Install requirements
python3 -m pip install -r requirements.txt
python3 -m pip install -r test_requirements.txt

# Run tests
python3 test_models.py --pdf Test_MSA_Document.pdf --api
```

## Common Issues

### Issue 1: "command not found: python"
**Solution:** Use `python3` instead of `python`

### Issue 2: "pip: command not found"
**Solution:** Use `python3 -m pip` instead of `pip`

### Issue 3: "Module not found"
**Solution:** Install requirements:
```bash
python3 -m pip install -r requirements.txt
python3 -m pip install -r test_requirements.txt
```

## Quick Test

```bash
# 1. Make sure .env file exists with API keys
# 2. Install requirements
python3 -m pip install -r requirements.txt
python3 -m pip install -r test_requirements.txt

# 3. Run test
python3 test_models.py --pdf Test_MSA_Document.pdf --api
```

