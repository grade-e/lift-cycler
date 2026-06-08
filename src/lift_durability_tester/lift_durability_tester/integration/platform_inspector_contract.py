"""External worker contract metadata for platform-inspector integration."""

REQUIRED_ARTIFACTS = ["result.json", "events.jsonl", "cycles.csv", "summary.txt"]

RESULT_SCHEMA_VERSION = "1.0"

EXIT_CODE_SUCCESS = 0
EXIT_CODE_TEST_FAILED = 2
EXIT_CODE_CONFIG_ERROR = 3
EXIT_CODE_INTERNAL_ERROR = 10
