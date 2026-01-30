# Feature: JSONL File Upload Support

## Feature Description
Add support for uploading JSONL (JSON Lines) files to the natural language SQL interface application. JSONL files contain one JSON object per line, making them ideal for streaming and processing large datasets. The feature will parse JSONL files, flatten nested structures, handle nested arrays with indexed naming, and create SQLite tables just like the existing CSV and JSON upload functionality.

## User Story
As a data analyst
I want to upload JSONL files containing structured data
So that I can query line-delimited JSON data using natural language without manual conversion

## Problem Statement
Currently, the application only supports CSV and JSON array uploads. Many data pipelines and APIs output data in JSONL format (newline-delimited JSON), which is a common format for streaming data, log files, and large datasets. Users cannot directly upload these files and must manually convert them to JSON arrays, which is cumbersome and inefficient for large files.

## Solution Statement
Implement JSONL file processing that:
1. Reads JSONL files line-by-line and parses each JSON object
2. Scans the entire file to discover all possible fields across all objects (since different lines may have different keys)
3. Flattens nested objects by concatenating field names with a configurable delimiter (stored in constants)
4. Handles nested arrays by using indexed notation with the delimiter (e.g., `items_0`, `items_1`)
5. Creates a single SQLite table with all discovered columns
6. Updates the UI to indicate JSONL support alongside CSV and JSON
7. Provides test JSONL files for validation

## Relevant Files
Use these files to implement the feature:

- **app/server/core/file_processor.py** - Contains `convert_csv_to_sqlite()` and `convert_json_to_sqlite()`. Will add new `convert_jsonl_to_sqlite()` function here that implements the JSONL parsing logic with flattening and array indexing.

- **app/server/server.py** - Contains the `/api/upload` endpoint (lines 72-109). Will update to accept `.jsonl` file extension and route to the new conversion function.

- **app/server/tests/core/test_file_processor.py** - Contains tests for file processors. Will add comprehensive test cases for JSONL processing including nested objects, arrays, and schema discovery.

- **app/client/src/main.ts** - Contains file upload handling and UI logic (lines 54-106). Will update the UI text and validation to indicate JSONL support.

- **README.md** - Documents supported file types (line 8). Will update to mention JSONL support.

### New Files

- **app/server/core/constants.py** - New file to store configuration constants including the nested field delimiter (`NESTED_FIELD_DELIMITER = "__"`) and array index delimiter pattern.

- **app/server/tests/assets/test_events.jsonl** - Test file with simple flat JSONL objects for basic validation.

- **app/server/tests/assets/test_nested_data.jsonl** - Test file with nested objects and arrays to validate flattening logic and indexed array handling.

## Implementation Plan

### Phase 1: Foundation
Create the constants file to store the delimiter configuration that will be used for flattening nested structures. This ensures consistency across the codebase and makes it easy to update the delimiter if needed.

### Phase 2: Core Implementation
Implement the JSONL parsing logic in the file processor module. This includes:
- Reading and parsing JSONL line-by-line
- Scanning all lines to discover all possible fields
- Flattening nested objects and arrays using the delimiter
- Converting to pandas DataFrame and SQLite table
- Proper error handling for malformed JSONL

### Phase 3: Integration
Update the API endpoint to accept JSONL files, update the frontend UI to indicate JSONL support, create comprehensive test files, and update documentation.

## Step by Step Tasks

### 1. Create Constants Configuration File
- Create `app/server/core/constants.py`
- Define `NESTED_FIELD_DELIMITER = "__"` constant for concatenating nested field names
- Define `ARRAY_INDEX_PREFIX = "_"` constant for array indexing (e.g., `items_0`, `items_1`)
- Add docstrings explaining the purpose of each constant

### 2. Implement JSONL Flattening Utility Function
- In `app/server/core/file_processor.py`, add a helper function `flatten_json_object(obj: dict, parent_key: str = "", delimiter: str = "__") -> dict`
- Function should recursively flatten nested dictionaries by concatenating keys with the delimiter
- Handle nested lists by creating indexed fields (e.g., `users_0_name`, `users_1_name`)
- Handle edge cases: empty dicts, null values, primitive arrays
- Use the constants from `constants.py` for delimiter values

### 3. Implement JSONL to SQLite Conversion Function
- In `app/server/core/file_processor.py`, add `convert_jsonl_to_sqlite(jsonl_content: bytes, table_name: str) -> Dict[str, Any]`
- Parse JSONL content line-by-line, handling UTF-8 decoding
- First pass: scan entire file to collect all possible field names across all objects (since JSONL objects may have different schemas)
- Second pass: flatten each JSON object using the flattening utility
- Convert flattened data to pandas DataFrame with all discovered columns
- Handle missing fields by filling with None/NULL values
- Clean column names (lowercase, replace spaces/hyphens with underscores)
- Use existing security functions (`sanitize_table_name`, `execute_query_safely`) to create SQLite table
- Return the same structure as other conversion functions: `table_name`, `schema`, `row_count`, `sample_data`
- Add comprehensive error handling with descriptive messages

### 4. Update API Upload Endpoint
- In `app/server/server.py`, update the `/api/upload` endpoint (line 77)
- Modify file validation to accept `.jsonl` extension: `if not file.filename.endswith(('.csv', '.json', '.jsonl'))`
- Add routing logic to call `convert_jsonl_to_sqlite()` when file extension is `.jsonl`
- Ensure error responses are consistent with existing file types

### 5. Create Test JSONL Files
- Create `app/server/tests/assets/test_events.jsonl` with 5-6 simple flat JSON objects
- Example content: event logs with fields like `timestamp`, `event_type`, `user_id`, `message`
- Create `app/server/tests/assets/test_nested_data.jsonl` with 4-5 complex nested objects
- Include nested objects (e.g., `user: {name: "John", address: {city: "NYC"}}`)
- Include nested arrays (e.g., `tags: ["python", "fastapi"]`, `items: [{id: 1, name: "A"}, {id: 2, name: "B"}]`)
- Include objects with different field sets to test schema discovery

### 6. Write Unit Tests for Flattening Logic
- In `app/server/tests/core/test_file_processor.py`, add `test_flatten_json_object_simple()`
- Test basic nested object flattening: `{"user": {"name": "John"}}` → `{"user__name": "John"}`
- Add `test_flatten_json_object_with_arrays()`
- Test array flattening: `{"tags": ["a", "b"]}` → `{"tags_0": "a", "tags_1": "b"}`
- Add `test_flatten_json_object_complex()`
- Test deeply nested structures with both objects and arrays

### 7. Write Unit Tests for JSONL Conversion
- Add `test_convert_jsonl_to_sqlite_success()` using `test_events.jsonl`
- Verify correct table creation, schema, row count, and sample data
- Add `test_convert_jsonl_to_sqlite_nested_data()` using `test_nested_data.jsonl`
- Verify nested fields are properly flattened with the delimiter
- Verify arrays are properly indexed
- Add `test_convert_jsonl_to_sqlite_schema_discovery()`
- Test that all fields are discovered even when not present in all objects
- Add `test_convert_jsonl_to_sqlite_invalid_jsonl()`
- Test error handling for malformed JSONL (invalid JSON on a line)
- Add `test_convert_jsonl_to_sqlite_empty_file()`
- Test error handling for empty files

### 8. Update Frontend UI to Indicate JSONL Support
- In `app/client/src/main.ts`, update the drop zone text (likely in the HTML or dynamically set)
- Find where file type validation or messaging occurs
- Update messages to mention `.jsonl` files alongside `.csv` and `.json`
- Example: "Drag and drop your .csv, .json, or .jsonl files"
- Update any tooltips or help text that lists supported file formats

### 9. Update Documentation
- In `README.md`, update line 8 to: `- 📁 Drag-and-drop file upload (.csv, .json, and .jsonl)`
- In `README.md`, update line 86 to mention JSONL: `Or drag and drop your own .csv, .json, or .jsonl files`
- Add a brief note in the Usage section explaining JSONL support and nested field handling
- Document the delimiter convention for nested fields (`__`) and array indexing (`_0`, `_1`, etc.)

### 10. Run Validation Commands
- Execute all validation commands listed below to ensure zero regressions
- Fix any issues that arise from the tests
- Verify that existing CSV and JSON upload functionality still works correctly
- Test JSONL upload end-to-end through the UI

## Testing Strategy

### Unit Tests
- Test the flattening utility function with various nested structures
- Test JSONL parsing with different object schemas per line
- Test schema discovery across heterogeneous JSONL objects
- Test column name sanitization and validation
- Test error handling for invalid JSONL, empty files, and malformed JSON lines

### Integration Tests
- Test the full upload flow for JSONL files through the API endpoint
- Verify SQLite table creation with correct schema
- Verify data integrity after flattening and conversion
- Test that JSONL uploads integrate with existing query functionality
- Test concurrent uploads of different file types

### Edge Cases
- JSONL file with empty lines (should skip gracefully)
- JSONL with a single object
- JSONL with inconsistent schemas (different fields per line)
- Deeply nested objects (3+ levels)
- Arrays of primitives vs arrays of objects
- Very long field names after flattening
- Special characters in field names
- Large JSONL files (memory efficiency)
- Mixed data types for the same field across lines

## Acceptance Criteria
- JSONL files can be uploaded through the drag-and-drop interface
- The file upload endpoint accepts and validates `.jsonl` extensions
- JSONL files are parsed correctly line-by-line
- All fields across all JSON objects are discovered and included in the schema
- Nested objects are flattened using the `__` delimiter (e.g., `user__name`)
- Nested arrays are flattened using indexed notation (e.g., `items_0`, `items_1`)
- The delimiter is stored as a constant in `constants.py` and can be easily updated
- Created SQLite tables can be queried using natural language just like CSV/JSON tables
- Sample JSONL test files are included in `tests/assets/`
- All existing CSV and JSON upload functionality continues to work without regression
- Comprehensive unit tests cover flattening logic, schema discovery, and error handling
- The UI clearly indicates that JSONL files are supported
- Documentation is updated to reflect JSONL support
- All validation commands pass without errors

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

- `cd app/server && uv run pytest tests/core/test_file_processor.py -v` - Run file processor tests including new JSONL tests
- `cd app/server && uv run pytest` - Run all server tests to validate zero regressions
- `cd app/server && uv run pytest tests/test_sql_injection.py -v` - Ensure security tests still pass
- `cd app/server && uv run python -c "from core.constants import NESTED_FIELD_DELIMITER; print(f'Delimiter: {NESTED_FIELD_DELIMITER}')"` - Verify constants file is importable
- `./scripts/start.sh` - Start the application and manually test JSONL upload through the UI
  - Upload `test_events.jsonl` and verify table creation
  - Upload `test_nested_data.jsonl` and verify nested field flattening
  - Query the uploaded tables using natural language
  - Verify existing CSV and JSON uploads still work

## Notes
- Use Python's standard library `json` module for parsing JSONL - no additional dependencies needed
- Ensure memory efficiency by processing JSONL line-by-line rather than loading entire file into memory at once
- The two-pass approach (first to discover schema, second to process data) is necessary because JSONL objects can have different schemas
- For very large JSONL files, consider streaming processing in the future, but initial implementation can load all lines
- Pandas will handle type inference and NULL values for missing fields automatically
- The flattening delimiter `__` (double underscore) is chosen to be unlikely to conflict with existing field names, but can be changed in constants
- Array indexing uses `_0`, `_1` format for consistency with the delimiter approach
- If an array contains objects, each object's fields are flattened individually (e.g., `items_0__name`, `items_0__price`)
- Maximum array size should be reasonable (e.g., <100 items) to avoid creating too many columns; consider logging a warning for very large arrays
- Future enhancement: allow users to configure the delimiter or choose different flattening strategies
