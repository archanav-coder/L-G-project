"""
Simple Word Document Validation Module
Validates Word documents without requiring master Excel file
"""
import logging
import pandas as pd
import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

class SimpleWordValidator:
    """
    Simple validator for Word documents focused on structure and content validation
    """
    
    def __init__(self):
        """Initialize validator with basic validation rules"""
        self.validation_rules = self._setup_validation_rules()
        logger.info("Simple Word Document Validator initialized")
    
    def _setup_validation_rules(self) -> Dict[str, Any]:
        """Setup validation rules"""
        return {
            'document_types': {
                'PRR doc': ['Product Risk Review', 'PRR', 'Risk Review'],
                'Distribution Stats doc': ['Distribution', 'Stats', 'Distribution Stats']
            },
            'mandatory_keywords': [
                'reporting period',
                'sign off',
                'completed',
                'status'
            ],
            'critical_keywords': [
                # These MUST be present or document fails
                'reporting period',
                'status'
            ],
            'prohibited_words': [
                # These words indicate invalid content
                'test document',
                'sample data',
                'placeholder',
                'lorem ipsum',
                'dummy text'
            ],
            'minimum_requirements': {
                'min_paragraphs': 5,
                'min_tables': 1,
                'min_content_length': 500,
                'min_unique_words': 50
            },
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
        Validate Word document structure and content
        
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
                'table_count': len(tables),
                'content': ' '.join(paragraphs)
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
            
            # 2. Content Structure Check
            structure_result = self._validate_content_structure(word_data, tables)
            validation_result['checks_performed'].append('Content Structure')
            
            if not structure_result['valid']:
                validation_result['warnings'].extend(structure_result['errors'])
            validation_result['warnings'].extend(structure_result.get('warnings', []))
            
            # 3. Table Data Quality Check
            table_result = self._validate_table_quality(tables)
            validation_result['checks_performed'].append('Table Data Quality')
            
            if not table_result['valid']:
                validation_result['warnings'].extend(table_result['errors'])
            
            # 4. Mandatory Fields Check
            fields_result = self._validate_mandatory_fields(word_data)
            validation_result['checks_performed'].append('Mandatory Fields')
            
            if not fields_result['valid']:
                validation_result['errors'].extend(fields_result['errors'])
                validation_result['is_valid'] = False
            
            # 5. Date Format Validation
            date_result = self._validate_date_formats(word_data['content'])
            validation_result['checks_performed'].append('Date Format Validation')
            
            if not date_result['valid']:
                validation_result['warnings'].extend(date_result['errors'])
            
            # Create validation report
            validation_result['validation_report'] = {
                'total_checks': len(validation_result['checks_performed']),
                'errors_count': len(validation_result['errors']),
                'warnings_count': len(validation_result['warnings']),
                'overall_status': 'PASS' if validation_result['is_valid'] else 'FAIL',
                'checks_performed': validation_result['checks_performed'],
                'document_info': {
                    'type': validation_result['document_type'],
                    'period': validation_result['reporting_period'],
                    'table_count': len(tables),
                    'paragraph_count': len(paragraphs)
                }
            }
            
            logger.info(f"Validation completed: {validation_result['validation_report']}")
            
        except Exception as e:
            logger.error(f"Error during validation: {e}")
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"Validation system error: {str(e)}")
        
        return validation_result
    
    def _validate_document_type_and_period(self, word_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate document type and reporting period"""
        result = {'valid': True, 'errors': [], 'warnings': [], 'document_type': None, 'reporting_period': None}
        
        try:
            content = word_data.get('content', '').lower()
            
            # Check for document type indicators
            document_type = None
            if 'product risk review' in content or 'prr' in content:
                document_type = 'PRR doc'
            elif 'distribution' in content and 'stats' in content:
                document_type = 'Distribution Stats doc'
            
            result['document_type'] = document_type
            
            if not document_type:
                result['valid'] = False
                result['errors'].append("Could not identify document type (PRR doc or Distribution Stats doc)")
            
            # Check for reporting period
            period_patterns = [
                r'Q[1-4]\s+\d{4}',
                r'quarter\s+[1-4]\s+\d{4}',
                r'\d{4}[-/]\d{2}',
                r'[A-Za-z]{3,9}\s+\d{4}'
            ]
            
            reporting_period = None
            for pattern in period_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                if matches:
                    reporting_period = matches[0]
                    break
            
            result['reporting_period'] = reporting_period
            
            if not reporting_period:
                result['warnings'].append("Could not identify reporting period clearly")
                
        except Exception as e:
            result['valid'] = False
            result['errors'].append(f"Error validating document type: {str(e)}")
        
        return result
    
    def _validate_content_structure(self, word_data: Dict[str, Any], tables: List[pd.DataFrame]) -> Dict[str, Any]:
        """Validate content structure"""
        result = {'valid': True, 'errors': [], 'warnings': []}
        
        try:
            content = word_data.get('content', '')
            paragraph_count = len(word_data.get('paragraphs', []))
            table_count = len(tables)
            
            min_reqs = self.validation_rules['minimum_requirements']
            
            # STRICT checks that fail validation
            if len(content) < min_reqs['min_content_length']:
                result['valid'] = False
                result['errors'].append(f"Document content is too short ({len(content)} characters, minimum {min_reqs['min_content_length']})")
            
            if paragraph_count < min_reqs['min_paragraphs']:
                result['valid'] = False
                result['errors'].append(f"Document has only {paragraph_count} paragraphs, minimum {min_reqs['min_paragraphs']} required")
            
            if table_count < min_reqs['min_tables']:
                result['valid'] = False
                result['errors'].append(f"Document has {table_count} tables, minimum {min_reqs['min_tables']} required")
            
            # Check for prohibited content
            prohibited_words = self.validation_rules['prohibited_words']
            found_prohibited = [word for word in prohibited_words if word.lower() in content.lower()]
            if found_prohibited:
                result['valid'] = False
                result['errors'].append(f"Document contains prohibited content: {', '.join(found_prohibited)}")
            
            # Check vocabulary diversity
            words = content.lower().split()
            unique_words = len(set(words))
            if unique_words < min_reqs['min_unique_words']:
                result['valid'] = False
                result['errors'].append(f"Document vocabulary too limited ({unique_words} unique words, minimum {min_reqs['min_unique_words']})")
            
            # Check for key sections (warnings only)
            key_sections = ['summary', 'conclusion', 'recommendation', 'status', 'action']
            found_sections = [section for section in key_sections if section in content.lower()]
            
            if len(found_sections) < 2:
                result['warnings'].append(f"Only found {len(found_sections)} key sections: {', '.join(found_sections)}")
                
        except Exception as e:
            result['valid'] = False
            result['errors'].append(f"Error validating content structure: {str(e)}")
        
        return result
    
    def _validate_table_quality(self, tables: List[pd.DataFrame]) -> Dict[str, Any]:
        """Validate table data quality"""
        result = {'valid': True, 'errors': [], 'warnings': []}
        
        try:
            if not tables:
                result['warnings'].append("No tables found for validation")
                return result
            
            for i, table in enumerate(tables):
                # Check for empty tables
                if table.empty:
                    result['warnings'].append(f"Table {i+1} is empty")
                    continue
                
                # Check for minimum columns
                if len(table.columns) < 2:
                    result['warnings'].append(f"Table {i+1} has only {len(table.columns)} column(s)")
                
                # Check for data completeness
                null_percentage = (table.isnull().sum().sum() / (len(table) * len(table.columns))) * 100
                if null_percentage > 50:
                    result['warnings'].append(f"Table {i+1} has {null_percentage:.1f}% missing data")
                
        except Exception as e:
            result['valid'] = False
            result['errors'].append(f"Error validating table quality: {str(e)}")
        
        return result
    
    def _validate_mandatory_fields(self, word_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate mandatory fields presence"""
        result = {'valid': True, 'errors': [], 'warnings': []}
        
        try:
            content = word_data.get('content', '').lower()
            
            # Critical keywords that MUST be present
            critical_keywords = self.validation_rules['critical_keywords']
            missing_critical = []
            
            for keyword in critical_keywords:
                if keyword.lower() not in content:
                    missing_critical.append(keyword)
            
            if missing_critical:
                result['valid'] = False
                result['errors'].append(f"Missing CRITICAL keywords: {', '.join(missing_critical)}")
            
            # Regular mandatory keywords (warnings)
            mandatory_keywords = self.validation_rules['mandatory_keywords']
            missing_keywords = []
            
            for keyword in mandatory_keywords:
                if keyword.lower() not in content:
                    missing_keywords.append(keyword)
            
            if missing_keywords:
                result['warnings'].append(f"Missing recommended keywords: {', '.join(missing_keywords)}")
                
        except Exception as e:
            result['valid'] = False
            result['errors'].append(f"Error validating mandatory fields: {str(e)}")
        
        return result
    
    def _validate_date_formats(self, content: str) -> Dict[str, Any]:
        """Validate date formats in content"""
        result = {'valid': True, 'errors': [], 'warnings': []}
        
        try:
            date_patterns = self.validation_rules['date_formats']
            found_dates = []
            
            for pattern in date_patterns:
                matches = re.findall(pattern, content)
                found_dates.extend(matches)
            
            if not found_dates:
                result['warnings'].append("No recognizable date formats found")
            else:
                result['warnings'].append(f"Found {len(found_dates)} date(s) in document")
                
        except Exception as e:
            result['valid'] = False
            result['errors'].append(f"Error validating date formats: {str(e)}")
        
        return result
