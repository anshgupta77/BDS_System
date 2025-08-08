from typing import List, Dict, Any
import fitz  # PyMuPDF
from PIL import Image
import io
import pandas as pd
import logging
import base64
from schemas.chatbot import ImageData, TableData
import os 

logger = logging.getLogger(__name__)

class VisualExtractor:
    def extract_images(self, pdf_path: str) -> List[ImageData]:
        images = []
        try:
            pdf_document = fitz.open(pdf_path)
            for page_num in range(len(pdf_document)):
                page = pdf_document[page_num]
                image_list = page.get_images(full=True)
                
                for img_index, img in enumerate(image_list):
                    xref = img[0]
                    base_image = pdf_document.extract_image(xref)
                    image_bytes = base_image["image"]
                    
                    image = Image.open(io.BytesIO(image_bytes))
                    
                    # Convert binary data to base64 string for JSON serialization
                    image_base64 = base64.b64encode(image_bytes).decode('utf-8')
                    
                    images.append(ImageData(
                        image_bytes=image_base64,  # Now a string instead of bytes
                        page=page_num + 1,
                        index=img_index,
                        width=image.width,
                        height=image.height,
                        format=base_image.get("ext", "png")
                    ))
            
            pdf_document.close()  # Don't forget to close the PDF
            return images
        except Exception as e:
            logger.error(f"Image extraction error: {e}")
            return []
    
    def extract_tables(self, pdf_path: str) -> List[TableData]:
        tables = []
        try:
            pdf_document = fitz.open(pdf_path)
            
            for page_num in range(len(pdf_document)):
                page = pdf_document[page_num]
                blocks = page.get_text("dict")["blocks"]
                
                for block in blocks:
                    if block.get("type") == 1:  # Type 1 is a table
                        table_data = []
                        for line in block.get("lines", []):
                            row = [span["text"] for span in line.get("spans", [])]
                            if row:  # Only add non-empty rows
                                table_data.append(row)
                        
                        if table_data and len(table_data) > 1:  # Need at least 2 rows (header + data)
                            try:
                                df = pd.DataFrame(table_data)
                                # Set first row as headers
                                df.columns = df.iloc[0]
                                df = df[1:].reset_index(drop=True)
                                
                                # Only add if we have actual data rows
                                if len(df) > 0:
                                    tables.append(TableData(
                                        data=df.to_dict("records"),
                                        page=page_num + 1,
                                        columns=list(df.columns)
                                    ))
                            except Exception as e:
                                logger.warning(f"Table processing error on page {page_num+1}: {e}")
            
            pdf_document.close()  # Don't forget to close the PDF
            return tables
        except Exception as e:
            logger.error(f"Table extraction error: {e}")
            return []

    # Helper method to decode base64 images back to bytes if needed
    def decode_image_data(self, base64_string: str) -> bytes:
        """Convert base64 string back to bytes for image processing"""
        return base64.b64decode(base64_string)
    
    # Alternative method that saves images to disk instead of embedding in response
    def extract_images_to_files(self, pdf_path: str, output_dir: str = "extracted_images") -> List[ImageData]:
        """Extract images and save to files, return file paths instead of binary data"""
        images = []
        os.makedirs(output_dir, exist_ok=True)
        
        try:
            pdf_document = fitz.open(pdf_path)
            for page_num in range(len(pdf_document)):
                page = pdf_document[page_num]
                image_list = page.get_images(full=True)
                
                for img_index, img in enumerate(image_list):
                    xref = img[0]
                    base_image = pdf_document.extract_image(xref)
                    image_bytes = base_image["image"]
                    
                    image = Image.open(io.BytesIO(image_bytes))
                    
                    # Save image to file
                    filename = f"page_{page_num+1}_img_{img_index}.{base_image.get('ext', 'png')}"
                    filepath = os.path.join(output_dir, filename)
                    
                    with open(filepath, "wb") as f:
                        f.write(image_bytes)
                    
                    images.append(ImageData(
                        image_bytes=filepath,  # Store file path instead of binary data
                        page=page_num + 1,
                        index=img_index,
                        width=image.width,
                        height=image.height,
                        format=base_image.get("ext", "png")
                    ))
            
            pdf_document.close()
            return images
        except Exception as e:
            logger.error(f"Image extraction error: {e}")
            return []