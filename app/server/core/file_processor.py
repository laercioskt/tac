import json
import pandas as pd
import sqlite3
import io
import re
from typing import Dict, Any, List
from .sql_security import (
    execute_query_safely,
    validate_identifier,
    SQLSecurityError
)
from .constants import NESTED_FIELD_DELIMITER, ARRAY_INDEX_PREFIX

def sanitize_table_name(table_name: str) -> str:
    """
    Sanitize table name for SQLite by removing/replacing bad characters
    and validating against SQL injection
    """
    # Remove file extension if present
    if '.' in table_name:
        table_name = table_name.rsplit('.', 1)[0]
    
    # Replace bad characters with underscores
    sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', table_name)
    
    # Ensure it starts with a letter or underscore
    if sanitized and not sanitized[0].isalpha() and sanitized[0] != '_':
        sanitized = '_' + sanitized
    
    # Ensure it's not empty
    if not sanitized:
        sanitized = 'table'
    
    # Validate the sanitized name
    try:
        validate_identifier(sanitized, "table")
    except SQLSecurityError:
        # If validation fails, use a safe default
        sanitized = f"table_{hash(table_name) % 100000}"
    
    return sanitized

def convert_csv_to_sqlite(csv_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert CSV file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Read CSV into pandas DataFrame
        df = pd.read_csv(io.BytesIO(csv_content))
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting CSV to SQLite: {str(e)}")

def convert_json_to_sqlite(json_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSON file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Parse JSON
        data = json.loads(json_content.decode('utf-8'))
        
        # Ensure it's a list of objects
        if not isinstance(data, list):
            raise ValueError("JSON must be an array of objects")
        
        if not data:
            raise ValueError("JSON array is empty")
        
        # Convert to pandas DataFrame
        df = pd.DataFrame(data)
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting JSON to SQLite: {str(e)}")

def flatten_json_object(obj: dict, parent_key: str = "", delimiter: str = NESTED_FIELD_DELIMITER) -> dict:
    """
    Recursively flatten a nested JSON object.

    Nested dictionaries are flattened by concatenating keys with a delimiter.
    Nested lists are flattened by creating indexed fields.

    Args:
        obj: The JSON object to flatten
        parent_key: The parent key for nested structures (used in recursion)
        delimiter: The delimiter to use for concatenating nested keys

    Returns:
        A flattened dictionary with no nested structures

    Examples:
        {"user": {"name": "John"}} -> {"user__name": "John"}
        {"tags": ["a", "b"]} -> {"tags_0": "a", "tags_1": "b"}
        {"items": [{"id": 1}, {"id": 2}]} -> {"items_0__id": 1, "items_1__id": 2}
    """
    flattened = {}

    for key, value in obj.items():
        # Create the new key name
        new_key = f"{parent_key}{delimiter}{key}" if parent_key else key

        if isinstance(value, dict):
            # Recursively flatten nested dictionaries
            if value:  # Only flatten non-empty dicts
                flattened.update(flatten_json_object(value, new_key, delimiter))
            else:
                # Empty dict becomes None
                flattened[new_key] = None
        elif isinstance(value, list):
            # Flatten lists by creating indexed fields
            if value:
                for i, item in enumerate(value):
                    indexed_key = f"{new_key}{ARRAY_INDEX_PREFIX}{i}"
                    if isinstance(item, dict):
                        # Recursively flatten nested objects in arrays
                        flattened.update(flatten_json_object(item, indexed_key, delimiter))
                    else:
                        # Primitive values in arrays
                        flattened[indexed_key] = item
            else:
                # Empty list becomes None
                flattened[new_key] = None
        else:
            # Primitive values (string, number, boolean, null)
            flattened[new_key] = value

    return flattened

def convert_jsonl_to_sqlite(jsonl_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSONL (JSON Lines) file content to SQLite table.

    JSONL files contain one JSON object per line. This function:
    1. Parses each line as a separate JSON object
    2. Scans all objects to discover all possible fields (schema discovery)
    3. Flattens nested objects and arrays using delimiters
    4. Creates a SQLite table with all discovered columns

    Args:
        jsonl_content: The raw bytes of the JSONL file
        table_name: The name for the SQLite table

    Returns:
        Dictionary containing table_name, schema, row_count, and sample_data

    Raises:
        Exception: If the file is empty, malformed, or cannot be processed
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)

        # Decode and split into lines
        lines = jsonl_content.decode('utf-8').strip().split('\n')

        # Filter out empty lines
        lines = [line.strip() for line in lines if line.strip()]

        if not lines:
            raise ValueError("JSONL file is empty")

        # First pass: parse all JSON objects and collect all field names
        parsed_objects = []
        all_fields = set()

        for line_num, line in enumerate(lines, start=1):
            try:
                json_obj = json.loads(line)
                if not isinstance(json_obj, dict):
                    raise ValueError(f"Line {line_num}: Expected JSON object, got {type(json_obj).__name__}")

                # Flatten the object
                flattened = flatten_json_object(json_obj)
                parsed_objects.append(flattened)
                all_fields.update(flattened.keys())

            except json.JSONDecodeError as e:
                raise ValueError(f"Line {line_num}: Invalid JSON - {str(e)}")

        if not parsed_objects:
            raise ValueError("No valid JSON objects found in JSONL file")

        # Second pass: create a list of dictionaries with all fields
        # Fill missing fields with None
        normalized_data = []
        for obj in parsed_objects:
            normalized_obj = {field: obj.get(field, None) for field in all_fields}
            normalized_data.append(normalized_obj)

        # Convert to pandas DataFrame
        df = pd.DataFrame(normalized_data)

        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]

        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")

        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)

        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()

        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type

        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]

        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]

        conn.close()

        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }

    except Exception as e:
        raise Exception(f"Error converting JSONL to SQLite: {str(e)}")