"""
Main Application for MSA Parser
Orchestrates the entire extraction pipeline
"""

import sys
import os
from typing import List, Optional
import logging

from pdf_extractor import PDFExtractor
from nlp_filter import NLPFilter
from msa_type_detector import MSATypeDetector
from llm_extractor import LLMExtractor, LLMModel
from formatter import ResultFormatter

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MSAParser:
    """Main MSA Parser application"""
    
    def __init__(self):
        """Initialize all components"""
        self.pdf_extractor = PDFExtractor()
        self.nlp_filter = NLPFilter()
        self.type_detector = MSATypeDetector()
        self.formatter = ResultFormatter()
    
    def process_msa(self, pdf_path: str, selected_models: List[LLMModel]) -> str:
        """
        Process MSA document through the entire pipeline
        
        Args:
            pdf_path: Path to MSA PDF file
            selected_models: List of models to test
            
        Returns:
            Formatted results text
        """
        logger.info(f"Starting MSA processing for: {pdf_path}")
        
        # Step 1: Extract text from PDF
        logger.info("Step 1: Extracting text from PDF...")
        try:
            pdf_result = self.pdf_extractor.extract_text(pdf_path)
            full_text = pdf_result['text']
            logger.info(f"Extracted {pdf_result['pages']} pages, {len(full_text)} characters")
        except Exception as e:
            error_msg = f"❌ Failed to extract text from PDF: {e}"
            logger.error(error_msg)
            return error_msg
        
        # Step 2: Filter relevant sections using NLP
        logger.info("Step 2: Filtering relevant sections with NLP...")
        try:
            filter_result = self.nlp_filter.filter_relevant_sections(full_text)
            filtered_text = filter_result['filtered_text']
            logger.info(f"Filtered: {filter_result['reduction_percent']:.1f}% reduction "
                       f"({filter_result['original_length']} -> {filter_result['filtered_length']} chars)")
        except Exception as e:
            error_msg = f"❌ Failed to filter text: {e}"
            logger.error(error_msg)
            return error_msg
        
        # Step 3: Detect MSA type
        logger.info("Step 3: Detecting MSA type...")
        try:
            type_result = self.type_detector.detect_type(filtered_text)
            detected_type = type_result['type']
            logger.info(f"Detected MSA type: {detected_type} (confidence: {type_result['confidence']:.2f})")
        except Exception as e:
            logger.warning(f"Type detection failed: {e}, continuing with unknown type")
            detected_type = "Other"
            type_result = {'type': detected_type, 'confidence': 0.0, 'reasoning': 'Detection failed'}
        
        # Step 4: Extract with selected LLM models
        logger.info(f"Step 4: Extracting with {len(selected_models)} model(s)...")
        results = {}
        
        for model in selected_models:
            logger.info(f"Processing with {model.value}...")
            try:
                extractor = LLMExtractor(model_name=model, use_quantization=True)
                extracted_data = extractor.extract(filtered_text)
                
                # Add detected type to extracted data
                if isinstance(extracted_data, dict) and 'error' not in extracted_data:
                    extracted_data['msa_type'] = detected_type
                
                results[model.value] = {
                    'success': True,
                    'data': extracted_data
                }
                logger.info(f"✅ Successfully extracted with {model.value}")
                
            except Exception as e:
                error_msg = str(e)
                logger.error(f"❌ Error with {model.value}: {error_msg}")
                results[model.value] = {
                    'success': False,
                    'error': error_msg
                }
                # Continue with other models
                continue
        
        # Step 5: Format and return results
        if len(selected_models) == 1:
            # Single model - show detailed summary
            model_name = selected_models[0].value
            if results.get(model_name, {}).get('success'):
                output = self.formatter.format_summary(
                    results[model_name]['data'],
                    model_name=model_name
                )
            else:
                output = f"❌ Extraction failed for {model_name}\n"
                output += f"Error: {results.get(model_name, {}).get('error', 'Unknown error')}"
        else:
            # Multiple models - show comparison
            output = self.formatter.format_comparison(results)
        
        return output


def get_user_model_selection() -> List[LLMModel]:
    """Get model selection from user"""
    print("\n" + "=" * 80)
    print("AVAILABLE MODELS")
    print("=" * 80)
    print("1. Mistral 7B (mistralai/Mistral-7B-Instruct-v0.2)")
    print("2. DeepSeek-V2 7B (deepseek-ai/DeepSeek-V2)")
    print("3. Qwen 2.5 7B (Qwen/Qwen2.5-7B-Instruct)")
    print("4. Qwen 2 7B (Qwen/Qwen2-7B-Instruct)")
    print("5. Test All Models")
    print("=" * 80)
    
    while True:
        try:
            choice = input("\nEnter your choice (1-5, or comma-separated for multiple): ").strip()
            
            if choice == "5":
                return [LLMModel.MISTRAL_7B, LLMModel.DEEPSEEK_V2_7B, LLMModel.QWEN_1_5_7B]
            
            # Parse comma-separated choices
            choices = [c.strip() for c in choice.split(',')]
            selected = []
            
            for c in choices:
                if c == "1":
                    selected.append(LLMModel.MISTRAL_7B)
                elif c == "2":
                    selected.append(LLMModel.DEEPSEEK_V2_7B)
                elif c == "3":
                    selected.append(LLMModel.QWEN_1_5_7B)
                elif c == "4":
                    selected.append(LLMModel.QWEN_2_7B)
                else:
                    raise ValueError(f"Invalid choice: {c}")
            
            if not selected:
                raise ValueError("No models selected")
            
            return selected
            
        except ValueError as e:
            print(f"❌ Invalid input: {e}. Please try again.")
        except KeyboardInterrupt:
            print("\n\nExiting...")
            sys.exit(0)


def main():
    """Main entry point"""
    print("=" * 80)
    print("MSA PARSER - Master Service Agreement Information Extractor")
    print("=" * 80)
    print()
    
    # Get PDF path
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
    else:
        pdf_path = input("Enter path to MSA PDF file: ").strip().strip('"').strip("'")
    
    if not os.path.exists(pdf_path):
        print(f"❌ Error: File not found: {pdf_path}")
        sys.exit(1)
    
    # Get model selection
    selected_models = get_user_model_selection()
    
    print(f"\n📄 Processing: {pdf_path}")
    print(f"🤖 Selected models: {', '.join([m.value for m in selected_models])}")
    print("\n" + "=" * 80)
    print("PROCESSING...")
    print("=" * 80 + "\n")
    
    # Process MSA
    parser = MSAParser()
    results = parser.process_msa(pdf_path, selected_models)
    
    # Display results
    print("\n" + "=" * 80)
    print("EXTRACTION RESULTS")
    print("=" * 80)
    print(results)
    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()



