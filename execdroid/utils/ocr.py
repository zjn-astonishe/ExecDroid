"""
OCR text extraction utilities for UI elements.

This module provides tools for:
- Extracting text from UI elements using OCR
- Filling missing text in accessibility tree data
- Supporting RapidOCR for lightweight text recognition
"""

import logging
import numpy as np
from typing import List, Dict, Any
from PIL import Image

# Configure logging
logger = logging.getLogger(__name__)

# Optional import RapidOCR for text extraction
try:
    from rapidocr_onnxruntime import RapidOCR
    RAPIDOCR_AVAILABLE = True
    logger.info("RapidOCR is available for text extraction")
except ImportError:
    RAPIDOCR_AVAILABLE = False
    logger.warning("RapidOCR not installed. Install with: pip install rapidocr-onnxruntime")


class OCRTextExtractor:
    """Extract text from UI elements using OCR when accessibility tree text is missing."""
    
    def __init__(self, use_ocr: bool = True):
        """Initialize OCR extractor.
        
        Args:
            use_ocr: Whether to enable OCR text extraction
        """
        self.use_ocr = use_ocr and RAPIDOCR_AVAILABLE
        self.ocr_engine = None
        
        if self.use_ocr:
            try:
                self.ocr_engine = RapidOCR()
                logger.debug("OCR engine initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize OCR engine: {e}")
                self.use_ocr = False
    
    def fill_missing_text(self, nodes: List[Dict[str, Any]], screenshot: Image.Image) -> None:
        """Fill missing text in UI nodes using OCR.
        
        Args:
            nodes: List of UI nodes (modified in-place)
            screenshot: Screenshot image
        """
        if not self.use_ocr or self.ocr_engine is None:
            return
        
        for node in nodes:
            # Check if node has missing text and looks like a text element
            class_name = node.get('className', '')
            current_text = node.get('text', '')
            
            # Skip if already has text or not a text-like element
            if current_text or not self._is_text_element(class_name):
                continue
            
            # Extract bounds
            bounds_str = node.get('bounds', '')
            if not bounds_str:
                continue
            
            try:
                # Parse bounds
                coords = list(map(int, bounds_str.split(',')))
                if len(coords) != 4:
                    continue
                
                x1, y1, x2, y2 = coords
                
                # Validate bounds
                if x2 <= x1 or y2 <= y1:
                    continue
                
                # Crop image to element bounds
                crop_img = screenshot.crop((x1, y1, x2, y2))
                
                # Convert to numpy array for RapidOCR
                img_array = np.array(crop_img)
                
                # Run OCR
                result, _ = self.ocr_engine(img_array)
                
                if result:
                    # Extract text from OCR results and join
                    extracted_text = " ".join([line[1] for line in result])
                    node['text'] = extracted_text.strip()
                    logger.debug(f"OCR extracted text for {class_name}: '{extracted_text[:50]}'")
            
            except Exception as e:
                logger.debug(f"OCR failed for element {class_name}: {e}")
                continue
    
    @staticmethod
    def _is_text_element(class_name: str) -> bool:
        """Check if element class name suggests it should contain text.
        
        Args:
            class_name: Element class name
            
        Returns:
            True if element likely contains text
        """
        text_classes = [
            'Text', 'TextView', 'EditText', 'Button',
            'Label', 'Title', 'Heading', 'Caption', 'View'
        ]
        return any(text_class == class_name for text_class in text_classes)


def ocr_extract(image: Image.Image) -> str:
    """Extract text from an image using OCR.
    
    Args:
        image: Image to extract text from
        
    Returns:
        Extracted text
    """
    if not RAPIDOCR_AVAILABLE:
        logger.warning("RapidOCR not available for text extraction")
        return ""
    
    try:
        ocr_engine = RapidOCR()
        result, _ = ocr_engine(np.array(image))
                    
        if result:
            # Extract text from OCR results and join
            extracted_text = " ".join([line[1] for line in result])
            return extracted_text.strip()
    except Exception as e:
        logger.warning(f"OCR extraction failed: {e}")
    
    return ""
