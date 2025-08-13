"""
Advanced Word Document Validation Module
Validates Word documents against L&G Master Excel requirements
"""
import logging
import pandas as pd
import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

class WordDocumentValidator:
    """
    Comprehensive validator for Word documents against L&G Master Excel requirements
    """
    
    def __init__(self, master_excel_path: str = None):
        """
        Initialize validator with master Excel file
        
        Args:
            master_excel_path: Path to the master Excel file
        """
        # Auto-detect L&G master Excel file if path not provided
        if master_excel_path is None:
            # Look for L&G master Excel file in data folder
            data_folder = Path(__file__).parent.parent.parent / 'data'
            
            # Find the L&G master file
            lg_files = list(data_folder.glob('*L&G*.xlsx'))
            
            if lg_files:
                self.master_excel_path = lg_files[0]
                logger.info(f"Auto-detected L&G master Excel file: {self.master_excel_path}")
            else:
                # Fallback to any Excel file in data folder
                excel_files = list(data_folder.glob('*.xlsx'))
                if excel_files:
                    self.master_excel_path = excel_files[0]
                    logger.info(f"Using fallback Excel file: {self.master_excel_path}")
                else:
                    raise FileNotFoundError("No Excel files found in data folder")
        else:
            self.master_excel_path = Path(master_excel_path)
        
        self.master_df = None
        self.load_master_excel()
        
        # Validation rules configuration
        self.validation_rules = self._setup_validation_rules()
        
        logger.info(f"Word Document Validator initialized with master file: {self.master_excel_path}")
    
    def load_master_excel(self):
        """Load and cache the master Excel file"""
        try:
            if not self.master_excel_path.exists():
                raise FileNotFoundError(f"Master Excel file not found: {self.master_excel_path}")
            
            self.master_df = pd.read_excel(self.master_excel_path)
            logger.info(f"Loaded master Excel with {len(self.master_df)} rows and {len(self.master_df.columns)} columns")
            
        except Exception as e:
            logger.error(f"Error loading master Excel: {e}")
            raise
    
    def _setup_validation_rules(self) -> Dict[str, Any]:
        """Setup validation rules based on your requirements"""
        return {
            'document_types': {
                'PRR doc': ['Product Risk Review', 'PRR', 'Risk Review'],
                'Distribution Stats doc': ['Distribution', 'Stats', 'Distribution Stats']
            },
            'mandatory_fields': [
                'document_type',
                'reporting_period', 
                'sign_off_by',
                'data_completed'
            ],
            'date_formats': [
                r'\d{2}/\d{2}/\d{4}',  # DD/MM/YYYY
                r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
                r'Q[1-4]\s+\d{4}',     # Q2 2025
                r'[A-Za-z]{3}-\d{2}'   # Mar-25
            ],
            'rag_statuses': ['Green', 'Amber', 'Red', 'green', 'amber', 'red'],
            'action_statuses': ['Open', 'Closed', 'In Progress', 'open', 'closed', 'in progress']
        }
    
    def validate_document(self, file_path: str) -> Dict[str, Any]:
        """
        Comprehensive validation of Word document against master Excel
        
        Args:
            file_path: Path to the Word document file
            
        Returns:
            Validation result with detailed feedback
        """
        from .word_processor import WordProcessor
        
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'checks_performed': [],
            'document_type': None,
            'reporting_period': None,
            'validation_report': {},
            'file_path': file_path
        }
        
        try:
            # Extract data from Word document
            word_processor = WordProcessor()
            
            # Extract tables and paragraphs
            tables = word_processor.extract_tables_from_word(file_path)
            paragraphs = word_processor.extract_paragraphs_from_word(file_path)
            
            # Create word data structure
            word_data = {
                'file_path': file_path,
                'paragraphs': paragraphs,
                'table_count': len(tables)
            }
            
            # 1. Check Document Type & Period
            doc_type_result = self._validate_document_type_and_period(word_data)
            validation_result['checks_performed'].append('Document Type & Period')
            validation_result['document_type'] = doc_type_result.get('document_type')
            validation_result['reporting_period'] = doc_type_result.get('reporting_period')
            
            if not doc_type_result['valid']:
                validation_result['is_valid'] = False
                validation_result['errors'].extend(doc_type_result['errors'])
            validation_result['warnings'].extend(doc_type_result.get('warnings', []))
            
            # 2. Outcome Relevance Check
            outcome_result = self._validate_outcome_relevance(word_data, validation_result['document_type'])
            validation_result['checks_performed'].append('Outcome Relevance')
            
            if not outcome_result['valid']:
                validation_result['warnings'].extend(outcome_result['errors'])
            validation_result['warnings'].extend(outcome_result.get('warnings', []))
            
            # 3. Test Criteria Match
            test_criteria_result = self._validate_test_criteria_match(word_data, tables, validation_result['document_type'])
            validation_result['checks_performed'].append('Test Criteria Match')
            
            if not test_criteria_result['valid']:
                validation_result['warnings'].extend(test_criteria_result['errors'])
            
            # 4. RAG/Threshold Alignment
            rag_result = self._validate_rag_threshold_alignment(word_data, tables, validation_result['document_type'])
            validation_result['checks_performed'].append('RAG/Threshold Alignment')
            
            if not rag_result['valid']:
                validation_result['warnings'].extend(rag_result['errors'])
            
            # 5. Material Actions Cross-Check
            actions_result = self._validate_material_actions(tables, validation_result['reporting_period'])
            validation_result['checks_performed'].append('Material Actions Cross-Check')
            
            if not actions_result['valid']:
                validation_result['errors'].extend(actions_result['errors'])
                validation_result['is_valid'] = False
            validation_result['warnings'].extend(actions_result.get('warnings', []))
            
            # 6. Owner & Sign-off Verification
            owner_result = self._validate_owner_and_signoff(word_data, validation_result['document_type'])
            validation_result['checks_performed'].append('Owner & Sign-off Verification')
            
            if not owner_result['valid']:
                validation_result['errors'].extend(owner_result['errors'])
                validation_result['is_valid'] = False
            
            # 7. Completeness Check
            completeness_result = self._validate_completeness(word_data, tables, validation_result['document_type'])
            validation_result['checks_performed'].append('Completeness Check')
            
            if not completeness_result['valid']:
                validation_result['errors'].extend(completeness_result['errors'])
                validation_result['is_valid'] = False
            validation_result['warnings'].extend(completeness_result.get('warnings', []))
            
            # Create validation report
            validation_result['validation_report'] = {
                'total_checks': len(validation_result['checks_performed']),
                'errors_count': len(validation_result['errors']),
                'warnings_count': len(validation_result['warnings']),
                'overall_status': 'PASS' if validation_result['is_valid'] else 'FAIL',
                'checks_performed': validation_result['checks_performed'],
                'document_info': {
                    'type': validation_result['document_type'],
                    'period': validation_result['reporting_period']
                }
            }
            
            logger.info(f"Validation completed: {validation_result['validation_report']}")
            
        except Exception as e:
            logger.error(f"Error during validation: {e}")
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"Validation system error: {str(e)}")
        
        return validation_result
    
    def _validate_document_type_and_period(self, word_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate document type and reporting period against master Excel
        """
        result = {'valid': True, 'errors': [], 'warnings': [], 'document_type': None, 'reporting_period': None}
        
        try:
            # Extract document content from paragraphs
            paragraphs = word_data.get('paragraphs', [])
            doc_content = ' '.join(paragraphs).lower()
            document_type = None
            
            # Check for document type indicators
            if 'product risk review' in doc_content or 'prr' in doc_content:
                document_type = 'PRR doc'
            elif 'distribution' in doc_content and 'stats' in doc_content:
                document_type = 'Distribution Stats doc'
            
            if not document_type:
                result['valid'] = False
                result['errors'].append("Could not identify document type (PRR doc or Distribution Stats doc)")
            else:
                result['document_type'] = document_type
                
                # Check if this document type exists in master Excel column A
                if self.master_df is not None:
                    col_a_values = self.master_df.iloc[:, 0].astype(str).str.lower()
                    doc_type_lower = document_type.lower()
                    
                    if not any(doc_type_lower in val for val in col_a_values):
                        result['warnings'].append(f"Document type '{document_type}' not found in master Excel planning column")
            
            # Extract reporting period
            period_patterns = [
                r'Q[1-4]\s+\d{4}',  # Q2 2025
                r'\d{4}\s+Q[1-4]',  # 2025 Q2
                r'[A-Za-z]{3}-\d{2}',  # Mar-25
                r'\d{2}/\d{4}',  # 03/2025
            ]
            
            reporting_period = None
            for pattern in period_patterns:
                matches = re.findall(pattern, word_data.get('content', ''))
                if matches:
                    reporting_period = matches[0]
                    break
            
            if not reporting_period:
                result['valid'] = False
                result['errors'].append("Could not identify reporting period (e.g., Q2 2025, Mar-25)")
            else:
                result['reporting_period'] = reporting_period
                
                # Check if period matches expected frequency in Excel
                if self.master_df is not None:
                    # Look for period columns in Excel (like Jan-25, Mar-25, etc.)
                    period_columns = [col for col in self.master_df.columns if re.match(r'[A-Za-z]{3}-\d{2}', str(col))]
                    if period_columns and reporting_period not in [str(col) for col in period_columns]:
                        result['warnings'].append(f"Reporting period '{reporting_period}' not found in Excel schedule columns")
        
        except Exception as e:
            result['valid'] = False
            result['errors'].append(f"Error validating document type and period: {str(e)}")
        
        return result
    
    def _validate_outcome_relevance(self, word_data: Dict[str, Any], document_type: str) -> Dict[str, Any]:
        """
        Validate that Word document content matches expected outcomes from Excel
        """
        result = {'valid': True, 'errors': [], 'warnings': []}
        
        try:
            if self.master_df is None or document_type is None:
                result['warnings'].append("Cannot validate outcome relevance - missing master data or document type")
                return result
            
            # Find rows in Excel for this document type
            doc_rows = self.master_df[self.master_df.iloc[:, 0].astype(str).str.contains(document_type.split()[0], case=False, na=False)]
            
            if len(doc_rows) == 0:
                result['warnings'].append(f"No rows found in master Excel for document type: {document_type}")
                return result
            
            # Check outcome statements (assuming column E contains outcome statements)
            if len(self.master_df.columns) > 4:  # Column E (index 4)
                outcome_statements = doc_rows.iloc[:, 4].dropna().astype(str)
                
                word_content_lower = word_data.get('content', '').lower()
                
                for outcome in outcome_statements:
                    outcome_keywords = outcome.lower().split()
                    # Check if at least 2 keywords from outcome appear in Word content
                    matches = sum(1 for keyword in outcome_keywords if len(keyword) > 3 and keyword in word_content_lower)
                    
                    if matches < 2:
                        result['warnings'].append(f"Outcome '{outcome}' may not be adequately covered in Word document")
        
        except Exception as e:
            result['warnings'].append(f"Error validating outcome relevance: {str(e)}")
        
        return result
    
    def _validate_test_criteria_match(self, word_data: Dict[str, Any], extracted_tables: List[pd.DataFrame], document_type: str) -> Dict[str, Any]:
        """
        Validate that Word document contains data required for Excel test criteria
        """
        result = {'valid': True, 'errors': [], 'warnings': []}
        
        try:
            if self.master_df is None or document_type is None:
                result['warnings'].append("Cannot validate test criteria - missing master data or document type")
                return result
            
            # Find test criteria in Excel (assuming column F contains test criteria)
            doc_rows = self.master_df[self.master_df.iloc[:, 0].astype(str).str.contains(document_type.split()[0], case=False, na=False)]
            
            if len(doc_rows) == 0 or len(self.master_df.columns) <= 5:
                result['warnings'].append("Cannot find test criteria in master Excel")
                return result
            
            test_criteria = doc_rows.iloc[:, 5].dropna().astype(str)  # Column F
            word_content = word_data.get('content', '').lower()
            
            for test in test_criteria:
                test_keywords = ['completion', 'compliance', 'regulatory', 'plan', 'schedule', 'threshold', 'target']
                required_keywords = [kw for kw in test_keywords if kw in test.lower()]
                
                missing_keywords = [kw for kw in required_keywords if kw not in word_content]
                
                if missing_keywords:
                    result['warnings'].append(f"Test criteria '{test}' may be missing data for: {', '.join(missing_keywords)}")
        
        except Exception as e:
            result['warnings'].append(f"Error validating test criteria: {str(e)}")
        
        return result
    
    def _validate_rag_threshold_alignment(self, word_data: Dict[str, Any], extracted_tables: List[pd.DataFrame], document_type: str) -> Dict[str, Any]:
        """
        Validate RAG status alignment with thresholds
        """
        result = {'valid': True, 'errors': [], 'warnings': []}
        
        try:
            word_content = word_data.get('content', '').lower()
            
            # Look for RAG indicators in Word content
            rag_indicators = ['green', 'amber', 'red', 'overdue', 'months', 'threshold', 'percentage']
            found_rag_data = [indicator for indicator in rag_indicators if indicator in word_content]
            
            if len(found_rag_data) < 2:
                result['warnings'].append("Limited RAG/threshold data found in Word document")
            
            # Check tables for RAG-related data
            for table in extracted_tables:
                table_str = table.to_string().lower()
                if any(rag_word in table_str for rag_word in ['green', 'amber', 'red', 'status']):
                    result['warnings'].append("Found potential RAG data in table - verify alignment with Excel thresholds")
                    break
        
        except Exception as e:
            result['warnings'].append(f"Error validating RAG alignment: {str(e)}")
        
        return result
    
    def _validate_material_actions(self, extracted_tables: List[pd.DataFrame], reporting_period: str) -> Dict[str, Any]:
        """
        Validate Material Actions table against requirements
        """
        result = {'valid': True, 'errors': [], 'warnings': []}
        
        try:
            # Look for Material Actions table
            actions_table = None
            for table in extracted_tables:
                table_str = table.to_string().lower()
                if 'material actions' in table_str or ('issue' in table_str and 'status' in table_str):
                    actions_table = table
                    break
            
            if actions_table is None:
                result['valid'] = False
                result['errors'].append("Material Actions table not found in Word document")
                return result
            
            # Check required columns
            required_columns = ['issue', 'status', 'date opened', 'data opened']
            table_columns_lower = [str(col).lower() for col in actions_table.columns]
            
            missing_columns = []
            for req_col in required_columns:
                if not any(req_col in table_col for table_col in table_columns_lower):
                    missing_columns.append(req_col)
            
            if missing_columns:
                result['errors'].append(f"Material Actions table missing columns: {', '.join(missing_columns)}")
                result['valid'] = False
            
            # Validate status values
            status_column = None
            for i, col in enumerate(table_columns_lower):
                if 'status' in col:
                    status_column = actions_table.iloc[:, i]
                    break
            
            if status_column is not None:
                invalid_statuses = []
                for status in status_column.dropna():
                    if str(status).lower() not in ['open', 'closed', 'in progress', 'resolved']:
                        invalid_statuses.append(str(status))
                
                if invalid_statuses:
                    result['warnings'].append(f"Unusual status values found: {', '.join(invalid_statuses)}")
            
            # Check for date format in date columns
            for col_name in actions_table.columns:
                if 'date' in str(col_name).lower():
                    date_column = actions_table[col_name].dropna()
                    for date_val in date_column:
                        if not self._is_valid_date(str(date_val)):
                            result['warnings'].append(f"Invalid date format in column '{col_name}': {date_val}")
        
        except Exception as e:
            result['errors'].append(f"Error validating Material Actions: {str(e)}")
            result['valid'] = False
        
        return result
    
    def _validate_owner_and_signoff(self, word_data: Dict[str, Any], document_type: str) -> Dict[str, Any]:
        """
        Validate owner and sign-off information
        """
        result = {'valid': True, 'errors': [], 'warnings': []}
        
        try:
            word_content = word_data.get('content', '')
            
            # Look for sign-off information
            signoff_patterns = [
                r'signed.off by:?\s*([A-Za-z\s]+)',
                r'signed-off by:?\s*([A-Za-z\s]+)',
                r'by:?\s*([A-Za-z\s]+)',
                r'([A-Za-z]+\s+[A-Za-z]+)'  # Generic name pattern
            ]
            
            found_signoff = False
            for pattern in signoff_patterns:
                matches = re.findall(pattern, word_content, re.IGNORECASE)
                if matches:
                    found_signoff = True
                    signoff_name = matches[0].strip()
                    
                    # Check against master Excel responsible persons (assuming column AH)
                    if self.master_df is not None and len(self.master_df.columns) > 33:  # Column AH (index 33)
                        responsible_persons = self.master_df.iloc[:, 33].dropna().astype(str)
                        
                        if not any(signoff_name.lower() in person.lower() for person in responsible_persons):
                            result['warnings'].append(f"Sign-off person '{signoff_name}' not found in master Excel responsible persons list")
                    break
            
            if not found_signoff:
                result['valid'] = False
                result['errors'].append("Sign-off information not found in Word document")
            
            # Look for Data Completed date
            date_patterns = [
                r'data completed:?\s*(\d{2}/\d{2}/\d{4})',
                r'data completed:?\s*(\d{2}/\d{1,2}/\d{4})',
                r'completed:?\s*(\d{2}/\d{2}/\d{4})'
            ]
            
            found_date = False
            for pattern in date_patterns:
                matches = re.findall(pattern, word_content, re.IGNORECASE)
                if matches:
                    found_date = True
                    completed_date = matches[0]
                    
                    # Validate date is reasonable (within last 6 months)
                    try:
                        date_obj = datetime.strptime(completed_date, '%d/%m/%Y')
                        days_old = (datetime.now() - date_obj).days
                        
                        if days_old > 180:  # More than 6 months old
                            result['warnings'].append(f"Data completion date is quite old: {completed_date}")
                        elif days_old < 0:  # Future date
                            result['warnings'].append(f"Data completion date is in the future: {completed_date}")
                    except ValueError:
                        result['warnings'].append(f"Invalid date format: {completed_date}")
                    break
            
            if not found_date:
                result['valid'] = False
                result['errors'].append("Data Completed date not found in Word document")
        
        except Exception as e:
            result['errors'].append(f"Error validating owner and sign-off: {str(e)}")
            result['valid'] = False
        
        return result
    
    def _validate_completeness(self, word_data: Dict[str, Any], extracted_tables: List[pd.DataFrame], document_type: str) -> Dict[str, Any]:
        """
        Validate completeness of mandatory data points
        """
        result = {'valid': True, 'errors': [], 'warnings': []}
        
        try:
            word_content = word_data.get('content', '').lower()
            
            # Define mandatory elements based on document type
            if document_type == 'PRR doc':
                mandatory_elements = [
                    'date range', 'status update', 'completion', 'regulatory', 
                    'material actions', 'issues', 'percentage', 'risk'
                ]
            elif document_type == 'Distribution Stats doc':
                mandatory_elements = [
                    'percentage', 'target', 'customer', 'range', 'distribution',
                    'stats', 'date range', 'status'
                ]
            else:
                mandatory_elements = ['date', 'status', 'percentage', 'target']
            
            missing_elements = []
            for element in mandatory_elements:
                if element not in word_content:
                    missing_elements.append(element)
            
            if missing_elements:
                if len(missing_elements) > len(mandatory_elements) / 2:  # More than half missing
                    result['valid'] = False
                    result['errors'].append(f"Critical data missing: {', '.join(missing_elements)}")
                else:
                    result['warnings'].append(f"Some data points may be missing: {', '.join(missing_elements)}")
            
            # Check for required table structure
            if not extracted_tables:
                result['valid'] = False
                result['errors'].append("No tables found in Word document - at least one data table is required")
            
            # Validate metrics are present (percentages, counts, etc.)
            metrics_patterns = [r'\d+%', r'\d+\.\d+%', r'\d+ customers?', r'\d+ items?']
            found_metrics = False
            
            for pattern in metrics_patterns:
                if re.search(pattern, word_content):
                    found_metrics = True
                    break
            
            if not found_metrics:
                result['warnings'].append("No quantitative metrics (percentages, counts) found in document")
        
        except Exception as e:
            result['warnings'].append(f"Error validating completeness: {str(e)}")
        
        return result
    
    def _is_valid_date(self, date_string: str) -> bool:
        """Check if string is a valid date"""
        date_formats = ['%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y', '%m/%d/%Y']
        
        for fmt in date_formats:
            try:
                datetime.strptime(date_string, fmt)
                return True
            except ValueError:
                continue
        return False
    
    def generate_validation_report(self, validation_result: Dict[str, Any]) -> str:
        """
        Generate a detailed validation report
        """
        report = []
        report.append("=== WORD DOCUMENT VALIDATION REPORT ===")
        report.append(f"Validation Status: {validation_result['validation_summary']['overall_status']}")
        report.append(f"Document Type: {validation_result.get('document_type', 'Unknown')}")
        report.append(f"Reporting Period: {validation_result.get('reporting_period', 'Unknown')}")
        report.append("")
        
        report.append(f"Checks Performed: {validation_result['validation_summary']['total_checks']}")
        report.append(f"Errors Found: {validation_result['validation_summary']['errors_count']}")
        report.append(f"Warnings: {validation_result['validation_summary']['warnings_count']}")
        report.append("")
        
        if validation_result['errors']:
            report.append("ERRORS (Must be fixed):")
            for i, error in enumerate(validation_result['errors'], 1):
                report.append(f"  {i}. {error}")
            report.append("")
        
        if validation_result['warnings']:
            report.append("WARNINGS (Should be reviewed):")
            for i, warning in enumerate(validation_result['warnings'], 1):
                report.append(f"  {i}. {warning}")
            report.append("")
        
        report.append("Validation Checks Performed:")
        for i, check in enumerate(validation_result['checks_performed'], 1):
            report.append(f"  {i}. {check}")
        
        report.append("")
        report.append("=== END OF REPORT ===")
        
        return "\n".join(report)
