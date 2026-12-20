---
this_file: PLAN.md
---

# Dimjournal improvement plan

Use the official OpenCLI adapter for account, history and media operations.
Extend Vexy only for missing capabilities. Keep PNG handling local.
The remaining proposals are tracked in TODO.md.

### Code quality

#### 2.2 Implement Proper Exception Hierarchy

- **Create custom exceptions**:
  - `DimjournalError` (base)
  - `AuthenticationError`
  - `NetworkError`
  - `ParseError`
  - `StorageError`
- **Benefits**: More precise error handling, better debugging

#### 2.3 Add Type Hints Throughout

- Use proper type hints for all functions and methods
- Add `py.typed` marker file
- Run mypy for type checking
- **Benefits**: Better IDE support, catch type errors early

#### 2.4 Implement Retry Logic

- Add configurable retry mechanism for network operations
- Use exponential backoff
- Make retries configurable via CLI/environment
- **Benefits**: More robust against transient failures

### Phase 3: Configuration & Deployment (Medium-term)

#### 3.1 Configuration Management

- **Implement configuration system**:
  - Support for config files (YAML/TOML)
  - Environment variable overrides
  - CLI argument overrides
- **Configuration options**:
  - OpenCLI profile selection
  - Timeouts and retry settings
  - Archive folder structure preferences
  - Logging configuration
- **Benefits**: Flexibility for different deployment scenarios

#### 3.2 Docker Support

- Create Dockerfile with a connection to the OpenCLI bridge
- Add docker-compose.yml for easy deployment
- Document Docker usage
- **Benefits**: Consistent environment, easier deployment

#### CLI improvements

- Improve progress reporting for long-running browser operations.
- Consider configuration and authentication checks through the existing backends.

### Phase 4: Advanced Features (Long-term)

#### 4.1 Parallel Downloads

- Implement concurrent image downloads
- Use asyncio or threading with proper rate limiting
- **Benefits**: Faster downloads for large archives

#### 4.3 Export Formats

- Support exporting metadata to different formats:
  - CSV for spreadsheet analysis
  - JSON Lines for streaming
  - SQLite for querying
- **Benefits**: Better data accessibility

#### 4.4 Web Interface

- Optional Flask/FastAPI web interface
- Browse downloaded images
- Search by prompt/date
- Batch operations
- **Benefits**: User-friendly access to archive

### Phase 5: Quality Assurance

#### 5.1 Comprehensive Testing

- Unit tests for all modules (>80% coverage)
- Integration tests with OpenCLI command fixtures
- End-to-end tests with real browser (optional)
- Property-based testing for data parsing

#### 5.2 Documentation

- Generate API documentation with Sphinx
- Add architecture diagrams
- Create troubleshooting guide
- Video tutorials for setup

#### 5.3 Performance Optimization

- Profile code to identify bottlenecks
- Optimize image processing pipeline
- Add caching where appropriate
- Benchmark different configurations
