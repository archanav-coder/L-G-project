"""
Word document processing for change detection
"""
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime
import pandas as pd

try:
    from docx import Document
    from docx.shared import Inches
except ImportError:
    Document = None

logger = logging.getLogger(__name__)

class WordProcessor:
    """Processes Word documents for change detection"""
    
    def __init__(self):
        """Initialize the Word processor"""
        if Document is None:
            raise ImportError("python-docx is required for Word document processing. Install with: pip install python-docx")
        logger.info("Word processor initialized")
    
    def read_word_file(self, file_path: str) -> Optional[pd.DataFrame]:
        """
        Read a Word document and extract text content as a DataFrame
        
        Args:
            file_path: Path to the Word document
            
        Returns:
            DataFrame with document content or None if error
        """
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                logger.error(f"File not found: {file_path}")
                return None
            
            logger.info(f"Reading Word document: {file_path}")
            
            doc = Document(file_path)
            
            # Extract paragraphs
            paragraphs = []
            for i, paragraph in enumerate(doc.paragraphs):
                if paragraph.text.strip():  # Only non-empty paragraphs
                    paragraphs.append({
                        'paragraph_number': i + 1,
                        'text': paragraph.text.strip(),
                        'style': paragraph.style.name if paragraph.style else 'Normal'
                    })
            
            # Extract tables if any
            tables_data = []
            for table_idx, table in enumerate(doc.tables):
                for row_idx, row in enumerate(table.rows):
                    row_data = []
                    for cell in row.cells:
                        row_data.append(cell.text.strip())
                    tables_data.append({
                        'table_number': table_idx + 1,
                        'row_number': row_idx + 1,
                        'content': ' | '.join(row_data)
                    })
            
            # Combine paragraphs and tables into a single DataFrame
            all_content = []
            
            # Add paragraphs
            for para in paragraphs:
                all_content.append({
                    'content_type': 'paragraph',
                    'content_number': para['paragraph_number'],
                    'text': para['text'],
                    'style': para['style']
                })
            
            # Add table content
            for table in tables_data:
                all_content.append({
                    'content_type': 'table',
                    'content_number': f"T{table['table_number']}_R{table['row_number']}",
                    'text': table['content'],
                    'style': 'Table'
                })
            
            if not all_content:
                logger.warning(f"No content found in document: {file_path}")
                return pd.DataFrame(columns=['content_type', 'content_number', 'text', 'style'])
            
            df = pd.DataFrame(all_content)
            logger.info(f"Successfully read Word document with {len(df)} content items")
            return df
            
        except Exception as e:
            logger.error(f"Error reading Word document {file_path}: {e}")
            return None
    
    def extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """
        Extract metadata from a Word document
        
        Args:
            file_path: Path to the Word document
            
        Returns:
            Dictionary containing document metadata
        """
        try:
            file_path_obj = Path(file_path)
            stat = file_path_obj.stat()
            
            # Try to get Word-specific info
            doc = Document(file_path)
            
            file_info = {
                "file_name": file_path_obj.name,
                "file_path": str(file_path_obj),
                "file_size": stat.st_size,
                "modified_time": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "created_time": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            }
            
            # Add document-specific metadata
            if doc:
                paragraphs = [p for p in doc.paragraphs if p.text.strip()]
                tables = doc.tables
                
                file_info.update({
                    "paragraphs": len(paragraphs),
                    "tables": len(tables),
                    "total_content_items": len(paragraphs) + sum(len(table.rows) for table in tables),
                    "has_content": len(paragraphs) > 0 or len(tables) > 0
                })
            
            return file_info
            
        except Exception as e:
            logger.error(f"Error extracting metadata from {file_path}: {e}")
            return {"error": str(e)}
    
    def validate_word_structure(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Validate Word document structure
        
        Args:
            df: DataFrame containing document content
            
        Returns:
            Validation result dictionary
        """
        try:
            validation_result = {
                "is_valid": True,
                "warnings": [],
                "errors": [],
                "info": {}
            }
            
            if df is None or df.empty:
                validation_result["is_valid"] = False
                validation_result["errors"].append("Document is empty or could not be read")
                return validation_result
            
            # Check for required columns
            required_columns = ['content_type', 'content_number', 'text', 'style']
            missing_columns = [col for col in required_columns if col not in df.columns]
            if missing_columns:
                validation_result["errors"].append(f"Missing required columns: {missing_columns}")
                validation_result["is_valid"] = False
            
            # Check for empty content
            empty_content = df['text'].isna().sum()
            if empty_content > 0:
                validation_result["warnings"].append(f"Found {empty_content} items with empty content")
            
            # Add general info
            validation_result["info"] = {
                "total_items": len(df),
                "paragraph_count": len(df[df['content_type'] == 'paragraph']),
                "table_items": len(df[df['content_type'] == 'table']),
                "content_types": df['content_type'].unique().tolist()
            }
            
            logger.info(f"Word document validation completed. Valid: {validation_result['is_valid']}")
            return validation_result
            
        except Exception as e:
            logger.error(f"Error validating Word document structure: {e}")
            return {
                "is_valid": False,
                "errors": [str(e)],
                "warnings": [],
                "info": {}
            }
    
    def extract_tables_as_dataframes(self, file_path: str) -> List[pd.DataFrame]:
        """
        Extract all tables from Word document as separate DataFrames
        
        Args:
            file_path: Path to the Word document
            
        Returns:
            List of DataFrames, one for each table
        """
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                logger.error(f"File not found: {file_path}")
                return []
            
            logger.info(f"Extracting tables from Word document: {file_path}")
            
            doc = Document(file_path)
            table_dataframes = []
            
            for table_idx, table in enumerate(doc.tables):
                # Extract table data
                table_data = []
                headers = []
                
                # Get headers from first row
                if len(table.rows) > 0:
                    header_row = table.rows[0]
                    for cell in header_row.cells:
                        headers.append(cell.text.strip())
                
                # Get data rows (skip header row)
                for row_idx, row in enumerate(table.rows[1:], 1):
                    row_data = []
                    for cell in row.cells:
                        row_data.append(cell.text.strip())
                    
                    # Only add non-empty rows
                    if any(cell_value.strip() for cell_value in row_data):
                        table_data.append(row_data)
                
                # Create DataFrame if we have data
                if table_data and headers:
                    # Ensure all rows have the same number of columns as headers
                    max_cols = len(headers)
                    normalized_data = []
                    for row in table_data:
                        # Pad or trim row to match header length
                        normalized_row = row[:max_cols] + [''] * (max_cols - len(row))
                        normalized_data.append(normalized_row)
                    
                    df = pd.DataFrame(normalized_data, columns=headers)
                    table_dataframes.append(df)
                    logger.info(f"Extracted table {table_idx + 1} with {len(df)} rows and columns: {list(df.columns)}")
            
            logger.info(f"Successfully extracted {len(table_dataframes)} tables from Word document")
            return table_dataframes
            
        except Exception as e:
            logger.error(f"Error extracting tables from Word document {file_path}: {e}")
            return []
    
    def validate_table_for_excel_mapping(self, df: pd.DataFrame, expected_columns: List[str]) -> Dict[str, Any]:
        """
        Validate if a DataFrame can be mapped to Excel columns with flexible matching
        
        Args:
            df: DataFrame to validate
            expected_columns: List of expected column names for Excel mapping
            
        Returns:
            Validation result with mapping information
        """
        try:
            validation_result = {
                "is_valid": True,
                "errors": [],
                "warnings": [],
                "column_mapping": {},
                "unmapped_columns": [],
                "missing_columns": []
            }
            
            if df.empty:
                validation_result["is_valid"] = False
                validation_result["errors"].append("Table is empty")
                return validation_result
            
            # Create flexible column mapping (case-insensitive and partial matching)
            df_columns = [col.strip() for col in df.columns]
            expected_columns_clean = [col.strip() for col in expected_columns]
            
            # First pass: exact case-insensitive match
            for df_col in df_columns:
                for expected_col in expected_columns_clean:
                    if df_col.lower() == expected_col.lower():
                        validation_result["column_mapping"][df_col] = expected_col
                        break
            
            # Second pass: flexible matching for common variations
            word_to_excel_mappings = {
                "data opened": "date opened",
                "data_opened": "date_opened", 
                "dataopened": "dateopened",
                "issue": "issue",
                "status": "status",
                "proposed actions": "proposed actions",
                "proposed_actions": "proposed_actions",
                "priority": "priority",
                "assigned to": "assigned to",
                "assigned_to": "assigned_to",
                "due date": "due date",
                "due_date": "due_date",
                "category": "category",
                "description": "description",
                "resolution": "resolution"
            }
            
            # Apply flexible mappings for unmapped columns
            for df_col in df_columns:
                if df_col not in validation_result["column_mapping"]:
                    df_col_clean = df_col.lower().strip()
                    
                    # Check direct mapping
                    if df_col_clean in word_to_excel_mappings:
                        target_pattern = word_to_excel_mappings[df_col_clean]
                        # Find matching Excel column
                        for expected_col in expected_columns_clean:
                            if expected_col.lower().strip() == target_pattern:
                                validation_result["column_mapping"][df_col] = expected_col
                                break
                    
                    # Check partial matches (contains)
                    if df_col not in validation_result["column_mapping"]:
                        for expected_col in expected_columns_clean:
                            expected_clean = expected_col.lower().strip()
                            if (df_col_clean in expected_clean or 
                                expected_clean in df_col_clean or
                                any(word in expected_clean for word in df_col_clean.split()) or
                                any(word in df_col_clean for word in expected_clean.split())):
                                validation_result["column_mapping"][df_col] = expected_col
                                break
            
            # Identify unmapped columns
            for df_col in df_columns:
                if df_col not in validation_result["column_mapping"]:
                    validation_result["unmapped_columns"].append(df_col)
            
            # Identify missing columns (Excel columns not found in Word)
            mapped_expected = list(validation_result["column_mapping"].values())
            for expected_col in expected_columns_clean:
                if expected_col not in mapped_expected:
                    validation_result["missing_columns"].append(expected_col)
            
            # Add warnings and info
            if validation_result["unmapped_columns"]:
                validation_result["warnings"].append(f"Unmapped Word columns: {validation_result['unmapped_columns']}")
            
            if validation_result["missing_columns"]:
                validation_result["warnings"].append(f"Missing Excel columns: {validation_result['missing_columns']}")
            
            if validation_result["column_mapping"]:
                validation_result["warnings"].append(f"Column mappings: {validation_result['column_mapping']}")
            
            # We're now more lenient - as long as we have SOME mappings, it's valid
            if not validation_result["column_mapping"]:
                validation_result["is_valid"] = False
                validation_result["errors"].append("No column mappings found between Word and Excel")
            
            logger.info(f"Table validation completed. Valid: {validation_result['is_valid']}, Mappings: {len(validation_result['column_mapping'])}")
            return validation_result
            
        except Exception as e:
            logger.error(f"Error validating table for Excel mapping: {e}")
            return {
                "is_valid": False,
                "errors": [str(e)],
                "warnings": [],
                "column_mapping": {},
                "unmapped_columns": [],
                "missing_columns": []
            }
