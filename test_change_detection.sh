#!/bin/bash

# Test Change Detection System
# Tests with original and modified PDF files

echo "🧪 Testing Change Detection System"
echo "=================================="
echo ""

# Step 1: Save original document
echo "📄 Step 1: Processing and saving original document..."
echo "   File: Test_MSA_Document.pdf"
echo ""
python3 test_models.py --pdf Test_MSA_Document.pdf --api --save

echo ""
echo "=================================="
echo ""

# Step 2: Test modified document
echo "📄 Step 2: Testing modified document..."
echo "   File: Test_MSA_Document_Modify.pdf"
echo ""
python3 test_models.py --pdf Test_MSA_Document_Modify.pdf --api

echo ""
echo "=================================="
echo ""
echo "✅ Test complete!"
echo ""
echo "Check results in:"
echo "  - storage/extracted/ (saved extractions)"
echo "  - storage/metadata/ (PDF paths)"
echo "  - test_results/ (extraction outputs)"
echo ""

