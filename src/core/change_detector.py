"""
Change detection algorithms for Excel data comparison
"""
import pandas as pd
import logging
from typing import Dict, Any, List, Tuple, Optional
import hashlib
import json

logger = logging.getLogger(__name__)

class ChangeDetector:
    """Detects changes between two Excel DataFrames"""
    
    def __init__(self):
        """Initialize the change detector"""
        logger.info("Change detector initialized")
    
    def detect_changes(self, current_df: pd.DataFrame, previous_df: pd.DataFrame, 
                      key_column: Optional[str] = None) -> Dict[str, Any]:
        """
        Detect changes between current and previous DataFrames
        
        Args:
            current_df: Current version of the data
            previous_df: Previous version of the data
            key_column: Column to use as unique identifier (if None, uses row index)
            
        Returns:
            Dictionary containing detected changes
        """
        try:
            logger.info("Starting change detection...")
            
            changes = {
                "summary": {},
                "added_rows": [],
                "modified_rows": [],
                "deleted_rows": [],
                "unchanged_rows": [],
                "metadata": {
                    "current_shape": current_df.shape,
                    "previous_shape": previous_df.shape,
                    "comparison_method": "row_by_row" if key_column else "index_based"
                }
            }
            
            if key_column:
                changes.update(self._detect_changes_by_key(current_df, previous_df, key_column))
            else:
                changes.update(self._detect_changes_by_index(current_df, previous_df))
            
            # Generate summary
            changes["summary"] = {
                "total_added": len(changes["added_rows"]),
                "total_modified": len(changes["modified_rows"]),
                "total_deleted": len(changes["deleted_rows"]),
                "total_unchanged": len(changes["unchanged_rows"]),
                "change_percentage": self._calculate_change_percentage(changes)
            }
            
            logger.info(f"Change detection completed. Summary: {changes['summary']}")
            return changes
            
        except Exception as e:
            logger.error(f"Error detecting changes: {e}")
            return {"error": str(e)}
    
    def _detect_changes_by_key(self, current_df: pd.DataFrame, previous_df: pd.DataFrame, 
                              key_column: str) -> Dict[str, List]:
        """
        Detect changes using a key column for matching rows
        
        Args:
            current_df: Current DataFrame
            previous_df: Previous DataFrame
            key_column: Column to use as key
            
        Returns:
            Dictionary with categorized changes
        """
        changes = {
            "added_rows": [],
            "modified_rows": [],
            "deleted_rows": [],
            "unchanged_rows": []
        }
        
        if key_column not in current_df.columns or key_column not in previous_df.columns:
            logger.warning(f"Key column '{key_column}' not found in one or both DataFrames")
            return changes
        
        # Create sets of keys for comparison
        current_keys = set(current_df[key_column].values)
        previous_keys = set(previous_df[key_column].values)
        
        # Find added, deleted, and potentially modified rows
        added_keys = current_keys - previous_keys
        deleted_keys = previous_keys - current_keys
        common_keys = current_keys & previous_keys
        
        # Process added rows
        added_rows = current_df[current_df[key_column].isin(added_keys)]
        changes["added_rows"] = self._convert_to_serializable(added_rows.to_dict('records'))
        
        # Process deleted rows
        deleted_rows = previous_df[previous_df[key_column].isin(deleted_keys)]
        changes["deleted_rows"] = self._convert_to_serializable(deleted_rows.to_dict('records'))
        
        # Check for modifications in common rows
        for key in common_keys:
            current_row = current_df[current_df[key_column] == key].iloc[0]
            previous_row = previous_df[previous_df[key_column] == key].iloc[0]
            
            if not current_row.equals(previous_row):
                modification_details = {
                    "key": key,
                    "current": self._convert_to_serializable(current_row.to_dict()),
                    "previous": self._convert_to_serializable(previous_row.to_dict()),
                    "changed_fields": self._get_changed_fields(current_row, previous_row)
                }
                changes["modified_rows"].append(modification_details)
            else:
                changes["unchanged_rows"].append(self._convert_to_serializable(current_row.to_dict()))
        
        return changes
    
    def _detect_changes_by_index(self, current_df: pd.DataFrame, previous_df: pd.DataFrame) -> Dict[str, List]:
        """
        Detect changes using DataFrame index for matching rows
        
        Args:
            current_df: Current DataFrame
            previous_df: Previous DataFrame
            
        Returns:
            Dictionary with categorized changes
        """
        changes = {
            "added_rows": [],
            "modified_rows": [],
            "deleted_rows": [],
            "unchanged_rows": []
        }
        
        max_rows = max(len(current_df), len(previous_df))
        
        for i in range(max_rows):
            current_exists = i < len(current_df)
            previous_exists = i < len(previous_df)
            
            if current_exists and previous_exists:
                current_row = current_df.iloc[i]
                previous_row = previous_df.iloc[i]
                
                if not current_row.equals(previous_row):
                    modification_details = {
                        "row_index": i,
                        "current": self._convert_to_serializable(current_row.to_dict()),
                        "previous": self._convert_to_serializable(previous_row.to_dict()),
                        "changed_fields": self._get_changed_fields(current_row, previous_row)
                    }
                    changes["modified_rows"].append(modification_details)
                else:
                    changes["unchanged_rows"].append(self._convert_to_serializable(current_row.to_dict()))
            
            elif current_exists and not previous_exists:
                # New row added
                added_row = self._convert_to_serializable(current_df.iloc[i].to_dict())
                added_row["row_index"] = i
                changes["added_rows"].append(added_row)
            
            elif not current_exists and previous_exists:
                # Row deleted
                deleted_row = self._convert_to_serializable(previous_df.iloc[i].to_dict())
                deleted_row["row_index"] = i
                changes["deleted_rows"].append(deleted_row)
        
        return changes
    
    def _get_changed_fields(self, current_row: pd.Series, previous_row: pd.Series) -> List[Dict[str, Any]]:
        """
        Identify which specific fields changed between two rows
        
        Args:
            current_row: Current row data
            previous_row: Previous row data
            
        Returns:
            List of changed fields with their values
        """
        changed_fields = []
        
        for column in current_row.index:
            if column in previous_row.index:
                current_value = current_row[column]
                previous_value = previous_row[column]
                
                # Handle NaN values
                if pd.isna(current_value) and pd.isna(previous_value):
                    continue
                
                if current_value != previous_value:
                    changed_fields.append({
                        "field": column,
                        "current_value": self._convert_to_serializable(current_value),
                        "previous_value": self._convert_to_serializable(previous_value)
                    })
        
        return changed_fields
    
    def _calculate_change_percentage(self, changes: Dict[str, Any]) -> float:
        """
        Calculate the percentage of data that changed
        
        Args:
            changes: Changes dictionary
            
        Returns:
            Percentage of changed data
        """
        try:
            total_current = changes["metadata"]["current_shape"][0]
            total_changes = (changes["summary"]["total_added"] + 
                           changes["summary"]["total_modified"] + 
                           changes["summary"]["total_deleted"])
            
            if total_current == 0:
                return 0.0
            
            return (total_changes / total_current) * 100
            
        except (KeyError, ZeroDivisionError):
            return 0.0
    
    def generate_change_hash(self, df: pd.DataFrame) -> str:
        """
        Generate a hash for the DataFrame to quickly detect changes
        
        Args:
            df: DataFrame to hash
            
        Returns:
            Hash string
        """
        try:
            # Convert DataFrame to JSON string for hashing
            df_string = df.to_json()
            hash_object = hashlib.md5(df_string.encode())
            return hash_object.hexdigest()
            
        except Exception as e:
            logger.error(f"Error generating hash: {e}")
            return ""
    
    def quick_change_check(self, current_df: pd.DataFrame, previous_df: pd.DataFrame) -> bool:
        """
        Quickly check if there are any changes using hash comparison
        
        Args:
            current_df: Current DataFrame
            previous_df: Previous DataFrame
            
        Returns:
            True if changes detected, False otherwise
        """
        current_hash = self.generate_change_hash(current_df)
        previous_hash = self.generate_change_hash(previous_df)
        
        has_changes = current_hash != previous_hash
        logger.info(f"Quick change check: {'Changes detected' if has_changes else 'No changes'}")
        
        return has_changes
    
    def _convert_to_serializable(self, obj):
        """
        Convert objects to JSON-serializable format
        
        Args:
            obj: Object to convert
            
        Returns:
            Serializable version of the object
        """
        import pandas as pd
        from datetime import datetime, date
        import numpy as np
        
        if isinstance(obj, dict):
            return {k: self._convert_to_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._convert_to_serializable(item) for item in obj]
        elif isinstance(obj, (datetime, date)):
            return obj.isoformat()
        elif isinstance(obj, pd.Timestamp):
            return obj.isoformat()
        elif isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif pd.isna(obj):
            return None
        else:
            return obj
