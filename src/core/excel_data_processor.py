"""
Excel data processor for handling master Excel sheet operations
"""
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
import pandas as pd
from datetime import datetime

try:
    import openpyxl
except ImportError:
    openpyxl = None

logger = logging.getLogger(__name__)

class ExcelDataProcessor:
    """Handles operations on the master Excel sheet"""
    
    def __init__(self, master_excel_path: str = "data/master.xlsx"):
        """
        Initialize the Excel data processor
        
        Args:
            master_excel_path: Path to the master Excel file
        """
        self.master_excel_path = Path(master_excel_path)
        if openpyxl is None:
            raise ImportError("openpyxl is required for Excel processing. Install with: pip install openpyxl")
        logger.info(f"Excel data processor initialized with master file: {self.master_excel_path}")
    
    def load_master_excel(self, sheet_name: str = None) -> Optional[pd.DataFrame]:
        """
        Load the master Excel sheet
        
        Args:
            sheet_name: Name of the sheet to load (if None, loads first sheet)
            
        Returns:
            DataFrame with Excel data or None if error
        """
        try:
            if not self.master_excel_path.exists():
                logger.error(f"Master Excel file not found: {self.master_excel_path}")
                return None
            
            logger.info(f"Loading master Excel sheet: {self.master_excel_path}")
            
            if sheet_name:
                df = pd.read_excel(self.master_excel_path, sheet_name=sheet_name)
            else:
                df = pd.read_excel(self.master_excel_path)
            
            logger.info(f"Successfully loaded Excel sheet with {len(df)} rows and columns: {list(df.columns)}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading master Excel sheet: {e}")
            return None
    
    def get_excel_columns(self, sheet_name: str = None) -> List[str]:
        """
        Get column names from the master Excel sheet
        
        Args:
            sheet_name: Name of the sheet
            
        Returns:
            List of column names
        """
        try:
            df = self.load_master_excel(sheet_name)
            if df is not None:
                return list(df.columns)
            return []
        except Exception as e:
            logger.error(f"Error getting Excel columns: {e}")
            return []
    
    def append_data_to_excel(self, new_data: pd.DataFrame, sheet_name: str = None, 
                           validate_columns: bool = True) -> Dict[str, Any]:
        """
        Append new data to the master Excel sheet with smart column matching
        
        Args:
            new_data: DataFrame with new data to append
            sheet_name: Name of the sheet to append to
            validate_columns: Whether to validate column matching
            
        Returns:
            Result dictionary with success status and details
        """
        try:
            result = {
                "success": False,
                "message": "",
                "rows_added": 0,
                "errors": [],
                "warnings": [],
                "matched_columns": [],
                "missing_columns": []
            }
            
            # Load existing data
            existing_df = self.load_master_excel(sheet_name)
            if existing_df is None:
                result["errors"].append("Could not load master Excel file")
                return result
            
            # Get column names
            excel_columns = list(existing_df.columns)
            word_columns = list(new_data.columns)
            
            logger.info(f"Excel columns: {excel_columns}")
            logger.info(f"Word columns: {word_columns}")
            
            # Smart column matching - find columns that exist in both
            matched_columns = []
            missing_columns = []
            
            for excel_col in excel_columns:
                if excel_col in word_columns:
                    matched_columns.append(excel_col)
                else:
                    missing_columns.append(excel_col)
            
            result["matched_columns"] = matched_columns
            result["missing_columns"] = missing_columns
            
            # Create new rows to append with smart column mapping
            rows_to_append = []
            
            for _, word_row in new_data.iterrows():
                new_excel_row = {}
                
                # Fill matched columns from Word data
                for excel_col in excel_columns:
                    if excel_col in matched_columns:
                        new_excel_row[excel_col] = word_row[excel_col]
                    else:
                        # Leave blank for missing columns
                        new_excel_row[excel_col] = ""
                
                rows_to_append.append(new_excel_row)
            
            # Convert to DataFrame
            new_rows_df = pd.DataFrame(rows_to_append)
            
            # Append the data
            combined_df = pd.concat([existing_df, new_rows_df], ignore_index=True)
            
            # Save back to Excel
            self._save_dataframe_to_excel(combined_df, sheet_name)
            
            result["success"] = True
            result["rows_added"] = len(new_rows_df)
            result["message"] = f"Successfully added {len(new_rows_df)} rows to master Excel sheet. Matched {len(matched_columns)} columns, {len(missing_columns)} columns left blank."
            
            if missing_columns:
                result["warnings"].append(f"Columns not found in Word data (left blank): {missing_columns}")
            
            if matched_columns:
                result["warnings"].append(f"Matched columns: {matched_columns}")
            
            logger.info(f"Successfully appended {len(new_rows_df)} rows to Excel sheet with {len(matched_columns)} matched columns")
            return result
            
        except Exception as e:
            logger.error(f"Error appending data to Excel: {e}")
            return {
                "success": False,
                "message": f"Error appending data: {str(e)}",
                "rows_added": 0,
                "errors": [str(e)],
                "warnings": [],
                "matched_columns": [],
                "missing_columns": []
            }
    
    def _save_dataframe_to_excel(self, df: pd.DataFrame, sheet_name: str = None):
        """
        Save DataFrame to Excel file
        
        Args:
            df: DataFrame to save
            sheet_name: Name of the sheet
        """
        try:
            # Create backup of existing file
            self._create_backup()
            
            # Save the DataFrame
            if sheet_name:
                with pd.ExcelWriter(self.master_excel_path, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
            else:
                df.to_excel(self.master_excel_path, index=False, engine='openpyxl')
            
            logger.info(f"Successfully saved DataFrame to Excel file")
            
        except Exception as e:
            logger.error(f"Error saving DataFrame to Excel: {e}")
            raise
    
    def _create_backup(self):
        """Create a backup of the master Excel file"""
        try:
            if self.master_excel_path.exists():
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_name = f"{self.master_excel_path.stem}_backup_{timestamp}{self.master_excel_path.suffix}"
                backup_path = self.master_excel_path.parent / "backups" / backup_name
                
                # Ensure backup directory exists
                backup_path.parent.mkdir(exist_ok=True)
                
                # Copy file
                import shutil
                shutil.copy2(self.master_excel_path, backup_path)
                logger.info(f"Created backup: {backup_path}")
                
        except Exception as e:
            logger.warning(f"Could not create backup: {e}")
    
    def validate_data_quality(self, df: pd.DataFrame, required_columns: List[str] = None) -> Dict[str, Any]:
        """
        Validate data quality before inserting into Excel
        
        Args:
            df: DataFrame to validate
            required_columns: List of required column names
            
        Returns:
            Validation result
        """
        try:
            validation_result = {
                "is_valid": True,
                "errors": [],
                "warnings": [],
                "data_quality": {}
            }
            
            if df.empty:
                validation_result["is_valid"] = False
                validation_result["errors"].append("Data is empty")
                return validation_result
            
            # Check required columns
            if required_columns:
                missing_cols = [col for col in required_columns if col not in df.columns]
                if missing_cols:
                    validation_result["is_valid"] = False
                    validation_result["errors"].append(f"Missing required columns: {missing_cols}")
            
            # Check for completely empty rows
            empty_rows = df.isnull().all(axis=1).sum()
            if empty_rows > 0:
                validation_result["warnings"].append(f"Found {empty_rows} completely empty rows")
            
            # Check data quality metrics
            validation_result["data_quality"] = {
                "total_rows": len(df),
                "total_columns": len(df.columns),
                "empty_rows": empty_rows,
                "null_values_per_column": df.isnull().sum().to_dict()
            }
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Error validating data quality: {e}")
            return {
                "is_valid": False,
                "errors": [str(e)],
                "warnings": [],
                "data_quality": {}
            }

    def upsert_data_from_word(self, word_data: pd.DataFrame, column_mapping: Dict[str, str], sheet_name: str = None) -> Dict[str, Any]:
        """
        Update existing rows or append new rows based on full Word table scan
        
        Args:
            word_data: DataFrame with Word table data
            column_mapping: Mapping from Word columns to Excel columns
            sheet_name: Name of the Excel sheet
            
        Returns:
            Dictionary with operation results
        """
        try:
            result = {
                "success": False,
                "message": "",
                "rows_updated": 0,
                "rows_added": 0,
                "total_processed": 0,
                "errors": [],
                "warnings": [],
                "details": []
            }
            
            # Load existing Excel data
            existing_df = self.load_master_excel(sheet_name)
            if existing_df is None:
                result["errors"].append("Could not load master Excel file")
                return result
            
            # Get Excel columns
            excel_columns = list(existing_df.columns)
            
            # Process each row from Word document
            for word_idx, word_row in word_data.iterrows():
                result["total_processed"] += 1
                
                # Create Excel row with mapped values
                excel_row = {}
                mapped_columns = []
                
                for excel_col in excel_columns:
                    if excel_col in column_mapping.values():
                        # Find the Word column that maps to this Excel column
                        word_col = next(wc for wc, ec in column_mapping.items() if ec == excel_col)
                        excel_row[excel_col] = word_row[word_col]
                        mapped_columns.append(excel_col)
                    else:
                        excel_row[excel_col] = ""
                
                # Look for existing row that matches this Word row
                match_found = False
                update_needed = False
                
                for excel_idx, existing_row in existing_df.iterrows():
                    # Check if this is a potential match by comparing mapped columns
                    potential_match = True
                    differences = []
                    
                    for col in mapped_columns:
                        word_value = str(excel_row[col]).strip()
                        excel_value = str(existing_row[col]).strip()
                        
                        # If any mapped column is significantly different, not a match
                        if word_value and excel_value and word_value.lower() != excel_value.lower():
                            potential_match = False
                            break
                    
                    if potential_match:
                        # Found a potential match, check if update is needed
                        match_found = True
                        
                        for col in mapped_columns:
                            word_value = str(excel_row[col]).strip()
                            excel_value = str(existing_row[col]).strip()
                            
                            if word_value != excel_value:
                                differences.append(f"{col}: '{excel_value}' -> '{word_value}'")
                                update_needed = True
                        
                        if update_needed:
                            # Update the existing row
                            for col in mapped_columns:
                                existing_df.at[excel_idx, col] = excel_row[col]
                            
                            result["rows_updated"] += 1
                            result["details"].append({
                                "action": "updated",
                                "word_row": word_idx + 1,
                                "excel_row": excel_idx + 1,
                                "changes": differences
                            })
                        else:
                            result["details"].append({
                                "action": "no_change",
                                "word_row": word_idx + 1,
                                "excel_row": excel_idx + 1,
                                "message": "Row already matches"
                            })
                        break
                
                if not match_found:
                    # No matching row found, append as new row
                    new_row_df = pd.DataFrame([excel_row])
                    existing_df = pd.concat([existing_df, new_row_df], ignore_index=True)
                    
                    result["rows_added"] += 1
                    result["details"].append({
                        "action": "added",
                        "word_row": word_idx + 1,
                        "excel_row": len(existing_df),
                        "data": {col: excel_row[col] for col in mapped_columns if excel_row[col]}
                    })
            
            # Save the updated DataFrame back to Excel
            if result["rows_updated"] > 0 or result["rows_added"] > 0:
                self._save_dataframe_to_excel(existing_df, sheet_name)
            
            result["success"] = True
            result["message"] = f"Processed {result['total_processed']} rows: {result['rows_updated']} updated, {result['rows_added']} added"
            
            logger.info(f"Upsert completed: {result['rows_updated']} updated, {result['rows_added']} added")
            return result
            
        except Exception as e:
            logger.error(f"Error in upsert_data_from_word: {e}")
            return {
                "success": False,
                "message": f"Error processing Word data: {str(e)}",
                "rows_updated": 0,
                "rows_added": 0,
                "total_processed": 0,
                "errors": [str(e)],
                "warnings": [],
                "details": []
            }

    def get_excel_data_for_view(self, sheet_name: str = None) -> Dict[str, Any]:
        """
        Get Excel data formatted for web viewing
        
        Args:
            sheet_name: Name of the sheet to load
            
        Returns:
            Dictionary with Excel data and metadata
        """
        try:
            df = self.load_master_excel(sheet_name)
            if df is None:
                return {
                    "success": False,
                    "error": "Could not load master Excel file",
                    "data": [],
                    "columns": []
                }
            
            # Convert DataFrame to dict for JSON serialization
            data_dict = df.to_dict('records')
            columns = list(df.columns)
            
            return {
                "success": True,
                "data": data_dict,
                "columns": columns,
                "total_rows": len(df),
                "last_updated": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting Excel data for view: {e}")
            return {
                "success": False,
                "error": str(e),
                "data": [],
                "columns": []
            }
    
    def upsert_data_from_word(self, new_data: pd.DataFrame, sheet_name: str = None) -> Dict[str, Any]:
        """
        For each row in new_data (from Word), if a row in Excel matches on all non-blank columns, update it; else append as new row.
        Returns a dict with counts of updated and added rows.
        """
        result = {
            "success": False,
            "rows_added": 0,
            "rows_updated": 0,
            "message": "",
            "errors": [],
            "warnings": []
        }
        try:
            existing_df = self.load_master_excel(sheet_name)
            if existing_df is None:
                result["errors"].append("Could not load master Excel file")
                return result
            excel_columns = list(existing_df.columns)
            word_columns = list(new_data.columns)
            updated_indices = set()
            rows_to_append = []
            for _, word_row in new_data.iterrows():
                # Build a mask for all rows in Excel that match all non-blank columns in Word row
                mask = pd.Series([True] * len(existing_df))
                for col in excel_columns:
                    if col in word_columns:
                        word_val = word_row[col]
                        if pd.notna(word_val) and str(word_val).strip() != "":
                            mask = mask & (existing_df[col].astype(str).str.strip() == str(word_val).strip())
                match_indices = existing_df[mask].index.tolist()
                if match_indices:
                    # Update the first matching row if any value differs
                    idx = match_indices[0]
                    updated = False
                    for col in excel_columns:
                        if col in word_columns:
                            word_val = word_row[col]
                            if pd.notna(word_val) and str(word_val).strip() != "":
                                if str(existing_df.at[idx, col]).strip() != str(word_val).strip():
                                    existing_df.at[idx, col] = word_val
                                    updated = True
                    if updated:
                        updated_indices.add(idx)
                else:
                    # No match, append as new row
                    new_excel_row = {}
                    for col in excel_columns:
                        if col in word_columns:
                            new_excel_row[col] = word_row[col]
                        else:
                            new_excel_row[col] = ""
                    rows_to_append.append(new_excel_row)
            # Append new rows
            if rows_to_append:
                append_df = pd.DataFrame(rows_to_append)
                combined_df = pd.concat([existing_df, append_df], ignore_index=True)
            else:
                combined_df = existing_df
            # Save back to Excel
            self._save_dataframe_to_excel(combined_df, sheet_name)
            result["success"] = True
            result["rows_added"] = len(rows_to_append)
            result["rows_updated"] = len(updated_indices)
            result["message"] = f"Added {len(rows_to_append)} new rows, updated {len(updated_indices)} rows."
            return result
        except Exception as e:
            result["errors"].append(str(e))
            result["message"] = f"Error during upsert: {e}"
            return result
