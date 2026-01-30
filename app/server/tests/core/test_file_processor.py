import pytest
import json
import pandas as pd
import sqlite3
import os
import io
from pathlib import Path
from unittest.mock import patch
from core.file_processor import convert_csv_to_sqlite, convert_json_to_sqlite, convert_jsonl_to_sqlite, flatten_json_object


@pytest.fixture
def test_db():
    """Create an in-memory test database"""
    # Create in-memory database
    conn = sqlite3.connect(':memory:')
    
    # Patch the database connection to use our in-memory database
    with patch('core.file_processor.sqlite3.connect') as mock_connect:
        mock_connect.return_value = conn
        yield conn
    
    conn.close()


@pytest.fixture
def test_assets_dir():
    """Get the path to test assets directory"""
    return Path(__file__).parent.parent / "assets"


class TestFileProcessor:
    
    def test_convert_csv_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real CSV file
        csv_file = test_assets_dir / "test_users.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 4  # 4 users in test file
        assert len(result['sample_data']) <= 5  # Should return up to 5 samples
        
        # Verify schema has expected columns (cleaned names)
        assert 'name' in result['schema']
        assert 'age' in result['schema'] 
        assert 'city' in result['schema']
        assert 'email' in result['schema']
        
        # Verify sample data structure and content
        john_data = next((item for item in result['sample_data'] if item['name'] == 'John Doe'), None)
        assert john_data is not None
        assert john_data['age'] == 25
        assert john_data['city'] == 'New York'
        assert john_data['email'] == 'john@example.com'
    
    def test_convert_csv_to_sqlite_column_cleaning(self, test_db, test_assets_dir):
        # Test column name cleaning with real file
        csv_file = test_assets_dir / "column_names.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "test_users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify columns were cleaned in the schema
        assert 'full_name' in result['schema']
        assert 'birth_date' in result['schema']
        assert 'email_address' in result['schema']
        assert 'phone_number' in result['schema']
        
        # Verify sample data has cleaned column names and actual content
        sample = result['sample_data'][0]
        assert 'full_name' in sample
        assert 'birth_date' in sample
        assert 'email_address' in sample
        assert sample['full_name'] == 'John Doe'
        assert sample['birth_date'] == '1990-01-15'
    
    def test_convert_csv_to_sqlite_with_inconsistent_data(self, test_db, test_assets_dir):
        # Test with CSV that has inconsistent row lengths - should raise error
        csv_file = test_assets_dir / "invalid.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "inconsistent_table"
        
        # Pandas will fail on inconsistent CSV data
        with pytest.raises(Exception) as exc_info:
            convert_csv_to_sqlite(csv_data, table_name)
        
        assert "Error converting CSV to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real JSON file
        json_file = test_assets_dir / "test_products.json"
        with open(json_file, 'rb') as f:
            json_data = f.read()
        
        table_name = "products"
        result = convert_json_to_sqlite(json_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 3  # 3 products in test file
        assert len(result['sample_data']) == 3
        
        # Verify schema has expected columns
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'price' in result['schema']
        assert 'category' in result['schema']
        assert 'in_stock' in result['schema']
        
        # Verify sample data structure and content
        laptop_data = next((item for item in result['sample_data'] if item['name'] == 'Laptop'), None)
        assert laptop_data is not None
        assert laptop_data['price'] == 999.99
        assert laptop_data['category'] == 'Electronics'
        assert laptop_data['in_stock'] == True
    
    def test_convert_json_to_sqlite_invalid_json(self):
        # Test with invalid JSON
        json_data = b'invalid json'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "Error converting JSON to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_not_array(self):
        # Test with JSON that's not an array
        json_data = b'{"name": "John", "age": 25}'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "JSON must be an array of objects" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_empty_array(self):
        # Test with empty JSON array
        json_data = b'[]'
        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)

        assert "JSON array is empty" in str(exc_info.value)


class TestFlattenJsonObject:
    """Test suite for the flatten_json_object utility function"""

    def test_flatten_json_object_simple(self):
        # Test basic nested object flattening
        obj = {"user": {"name": "John"}}
        result = flatten_json_object(obj)
        assert result == {"user__name": "John"}

    def test_flatten_json_object_multiple_levels(self):
        # Test multiple levels of nesting
        obj = {"user": {"profile": {"name": "John", "age": 30}}}
        result = flatten_json_object(obj)
        assert result == {
            "user__profile__name": "John",
            "user__profile__age": 30
        }

    def test_flatten_json_object_with_arrays(self):
        # Test array flattening with primitive values
        obj = {"tags": ["python", "fastapi", "sql"]}
        result = flatten_json_object(obj)
        assert result == {
            "tags_0": "python",
            "tags_1": "fastapi",
            "tags_2": "sql"
        }

    def test_flatten_json_object_with_object_arrays(self):
        # Test array of objects
        obj = {"items": [{"id": 1, "name": "A"}, {"id": 2, "name": "B"}]}
        result = flatten_json_object(obj)
        assert result == {
            "items_0__id": 1,
            "items_0__name": "A",
            "items_1__id": 2,
            "items_1__name": "B"
        }

    def test_flatten_json_object_complex(self):
        # Test deeply nested structures with both objects and arrays
        obj = {
            "id": 1,
            "user": {
                "name": "Alice",
                "address": {
                    "city": "NYC",
                    "zip": "10001"
                }
            },
            "tags": ["admin", "user"]
        }
        result = flatten_json_object(obj)
        assert result == {
            "id": 1,
            "user__name": "Alice",
            "user__address__city": "NYC",
            "user__address__zip": "10001",
            "tags_0": "admin",
            "tags_1": "user"
        }

    def test_flatten_json_object_empty_dict(self):
        # Test empty nested dict becomes None
        obj = {"user": {}}
        result = flatten_json_object(obj)
        assert result == {"user": None}

    def test_flatten_json_object_empty_list(self):
        # Test empty list becomes None
        obj = {"tags": []}
        result = flatten_json_object(obj)
        assert result == {"tags": None}

    def test_flatten_json_object_null_values(self):
        # Test null values are preserved
        obj = {"name": "John", "email": None}
        result = flatten_json_object(obj)
        assert result == {"name": "John", "email": None}

    def test_flatten_json_object_primitive_values(self):
        # Test various primitive types
        obj = {
            "string": "text",
            "number": 42,
            "float": 3.14,
            "boolean": True,
            "null": None
        }
        result = flatten_json_object(obj)
        assert result == obj


class TestConvertJsonlToSqlite:
    """Test suite for JSONL to SQLite conversion"""

    def test_convert_jsonl_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real JSONL file
        jsonl_file = test_assets_dir / "test_events.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "events"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result

        # Test the returned data
        assert result['row_count'] == 6  # 6 events in test file
        assert len(result['sample_data']) <= 5

        # Verify schema has expected columns
        assert 'timestamp' in result['schema']
        assert 'event_type' in result['schema']
        assert 'user_id' in result['schema']
        assert 'message' in result['schema']

    def test_convert_jsonl_to_sqlite_nested_data(self, test_db, test_assets_dir):
        # Load nested JSONL file
        jsonl_file = test_assets_dir / "test_nested_data.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "nested_data"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify return structure
        assert result['table_name'] == table_name
        assert result['row_count'] == 5

        # Verify nested fields are properly flattened
        assert 'user__name' in result['schema']
        assert 'user__email' in result['schema']

        # Verify nested address fields
        assert 'user__address__city' in result['schema']
        assert 'user__address__zip' in result['schema']

        # Verify array indexing
        assert 'tags_0' in result['schema']
        assert 'tags_1' in result['schema']

        # Verify nested array objects
        assert 'items_0__id' in result['schema']
        assert 'items_0__name' in result['schema']
        assert 'items_0__price' in result['schema']

    def test_convert_jsonl_to_sqlite_schema_discovery(self, test_db):
        # Test that all fields are discovered even when not present in all objects
        jsonl_data = b'{"id": 1, "name": "Alice", "field_a": "value_a"}\n{"id": 2, "name": "Bob", "field_b": "value_b"}\n{"id": 3, "name": "Charlie", "field_c": "value_c"}'

        table_name = "schema_test"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # All fields should be in schema
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'field_a' in result['schema']
        assert 'field_b' in result['schema']
        assert 'field_c' in result['schema']

        # Verify row count
        assert result['row_count'] == 3

    def test_convert_jsonl_to_sqlite_invalid_jsonl(self, test_db):
        # Test error handling for malformed JSONL
        jsonl_data = b'{"id": 1, "name": "Alice"}\ninvalid json line\n{"id": 2}'

        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "Error converting JSONL to SQLite" in str(exc_info.value)
        assert "Invalid JSON" in str(exc_info.value)

    def test_convert_jsonl_to_sqlite_empty_file(self, test_db):
        # Test error handling for empty files
        jsonl_data = b''

        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "JSONL file is empty" in str(exc_info.value)

    def test_convert_jsonl_to_sqlite_empty_lines(self, test_db):
        # Test that empty lines are skipped gracefully
        jsonl_data = b'{"id": 1, "name": "Alice"}\n\n{"id": 2, "name": "Bob"}\n\n\n{"id": 3, "name": "Charlie"}'

        table_name = "test_table"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Should have 3 rows despite empty lines
        assert result['row_count'] == 3

    def test_convert_jsonl_to_sqlite_single_object(self, test_db):
        # Test JSONL with a single object
        jsonl_data = b'{"id": 1, "name": "Alice", "age": 30}'

        table_name = "single_row"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert result['row_count'] == 1
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'age' in result['schema']

    def test_convert_jsonl_to_sqlite_not_object(self, test_db):
        # Test error when line contains non-object JSON
        jsonl_data = b'[1, 2, 3]\n{"id": 2}'

        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "Expected JSON object" in str(exc_info.value)

    def test_convert_jsonl_to_sqlite_column_name_cleaning(self, test_db):
        # Test that column names are cleaned
        jsonl_data = b'{"User Name": "Alice", "Email-Address": "alice@example.com"}'

        table_name = "test_table"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify columns were cleaned
        assert 'user_name' in result['schema']
        assert 'email_address' in result['schema']