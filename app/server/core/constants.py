"""
Configuration constants for file processing.

This module defines constants used throughout the file processing pipeline,
particularly for handling nested structures in JSON and JSONL files.
"""

# Delimiter used to concatenate nested field names when flattening JSON objects
# Example: {"user": {"name": "John"}} becomes {"user__name": "John"}
NESTED_FIELD_DELIMITER = "__"

# Prefix pattern used for array indexing when flattening arrays
# Example: {"tags": ["python", "fastapi"]} becomes {"tags_0": "python", "tags_1": "fastapi"}
# Example: {"items": [{"id": 1}, {"id": 2}]} becomes {"items_0__id": 1, "items_1__id": 2}
ARRAY_INDEX_PREFIX = "_"
