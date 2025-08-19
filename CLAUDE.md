# Nexus MCP Calculator - Developer Guide

## Project Overview

This is a comprehensive sample implementation of a calculator service that bridges MCP (Model Context Protocol) with Temporal's Nexus RPC framework. It demonstrates the complete development workflow for creating MCP-enabled tools backed by Temporal's reliable execution engine.

## Architecture Components

### Core Service Layer

#### `service.py`
Contains all Pydantic model definitions and the main `CalculatorService` class:
- **Request Models**: `CalculateRequest`, `AddRequest`, `SubtractRequest`, etc.
- **Response Models**: `CalculateResponse`, `BasicOperationResponse`
- **Service Definition**: `@nexusrpc.service` decorated class with operation definitions
- **Type Safety**: All operations use strict type hints and Pydantic validation

#### `service_handler.py`
The implementation layer that handles actual business logic:
- **`SafeExpressionEvaluator`**: AST-based mathematical expression parser for security
- **`CalculatorHandler`**: Nexus service handler with `@mcp_service_handler.register` decorator
- **Operations**: Implements all calculator functions with proper error handling
- **MCP Integration**: Automatically exposes operations as MCP tools via the registry

### Infrastructure Layer

#### `worker.py`
Temporal worker that runs the calculator service handlers:
- **`CalculatorWorker`**: Worker class with connection management
- **Service Registration**: Registers both `CalculatorHandler` and `mcp_service_handler`
- **Configuration**: Command-line arguments for host, namespace, task queue
- **Monitoring**: Comprehensive logging and status reporting

#### `mcp_server.py`
MCP server that bridges clients to Temporal:
- **`CalculatorMCPServer`**: MCP server implementation
- **Gateway Setup**: Creates and configures `InboundGateway`
- **Transport**: Uses stdio transport for MCP communication
- **Tool Discovery**: Automatically discovers and exposes Nexus operations

#### `demo_workflow.py`
Demonstration workflow showing MCP usage from Temporal:
- **`CalculatorDemoWorkflow`**: Unsandboxed workflow that calls MCP tools
- **Tool Discovery**: Shows how workflows can discover available MCP tools
- **Operation Calls**: Demonstrates various calculator operations
- **Result Handling**: Proper parsing and aggregation of results

## Key Implementation Patterns

### Security-First Expression Evaluation

```python
class SafeExpressionEvaluator:
    """Uses AST parsing to safely evaluate mathematical expressions."""
    
    ALLOWED_OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        # ... only mathematical operators
    }
    
    ALLOWED_FUNCTIONS = {
        "abs": abs,
        "round": round,
        # ... only safe functions
    }
```

This prevents code injection while allowing complex mathematical expressions.

### MCP Service Registration Pattern

```python
mcp_service_handler = MCPServiceHandler()

@mcp_service_handler.register
@nexusrpc.handler.service_handler(service=CalculatorService)
class CalculatorHandler:
    # All operations automatically become MCP tools
```

The registration pattern automatically exposes Nexus operations as MCP tools with proper metadata.

### Error Handling Pattern

```python
@nexusrpc.handler.sync_operation
async def divide(self, _ctx, input: DivideRequest) -> BasicOperationResponse:
    if input.b == 0:
        raise nexusrpc.HandlerError(
            failure_message="Division by zero is not allowed",
            failure_code="DIVISION_BY_ZERO"
        )
```

All operations use structured error handling with meaningful error codes.

### Workflow Transport Pattern

```python
# In workflows, use WorkflowTransport to call MCP tools
transport = WorkflowTransport(endpoint_name)
async with transport.connect() as (read_stream, write_stream):
    async with ClientSession(read_stream, write_stream) as session:
        result = await session.call_tool(name="calculate", arguments={...})
```

This allows workflows to consume MCP tools through Nexus endpoints.

## Development Workflow

### 1. Service Definition
Define your service operations with proper Pydantic models and type hints.

### 2. Handler Implementation  
Implement the actual business logic with comprehensive error handling.

### 3. Registration
Register handlers with the MCP service handler to auto-expose as tools.

### 4. Infrastructure Setup
Use the setup scripts to create required Temporal namespaces and endpoints.

### 5. Testing
Run the demo workflow to validate end-to-end functionality.

## Testing Strategy

### Unit Testing
Test individual calculator operations and expression evaluation:
```python
def test_safe_evaluator():
    evaluator = SafeExpressionEvaluator()
    assert evaluator.evaluate("2 + 3 * 4") == 14.0
```

### Integration Testing
Test MCP tool discovery and execution:
```python
async def test_mcp_tools():
    # Test that all expected tools are discovered
    # Test tool execution with various inputs
    # Test error handling
```

### End-to-End Testing
Use the demo workflow to test the complete system integration.

## Configuration Management

### Environment Variables
- `TEMPORAL_HOST`: Temporal server address
- `TEMPORAL_NAMESPACE`: Target namespace
- `NEXUS_ENDPOINT`: Endpoint name

### Command Line Arguments
All components support configurable hosts, namespaces, and endpoints for different environments.

### Setup Scripts
Parameterized scripts handle infrastructure creation and cleanup.

## Monitoring and Observability

### Temporal UI Integration
- View workflow executions at http://localhost:8233
- Monitor Nexus endpoint health
- Track operation success/failure rates

### Logging Strategy
- Structured logging with appropriate levels
- Operation-specific context
- Performance metrics

### Error Tracking
- Nexus error codes for categorization
- Detailed error messages for debugging
- Stack traces in development mode

## Extending the Calculator

### Adding New Operations

1. **Define Models** in `service.py`:
   ```python
   class NewOpRequest(BaseModel):
       # Define request structure
       
   class NewOpResponse(BaseModel):
       # Define response structure
   ```

2. **Add to Service**:
   ```python
   @nexusrpc.service(name="Calculator")
   class CalculatorService:
       new_op: nexusrpc.Operation[NewOpRequest, NewOpResponse]
   ```

3. **Implement Handler**:
   ```python
   @nexusrpc.handler.sync_operation
   async def new_op(self, _ctx, input: NewOpRequest) -> NewOpResponse:
       # Implementation
   ```

The operation automatically becomes available as an MCP tool.

### Excluding Operations

Use the `@exclude` decorator to prevent operations from being exposed:
```python
@exclude
@nexusrpc.handler.sync_operation
async def internal_op(self, _ctx, input):
    # Not available to MCP clients
```

## Production Considerations

### Performance
- Connection pooling for Temporal clients
- Worker scaling based on load
- Operation timeout configuration

### Reliability
- Circuit breaker patterns for external calls
- Retry policies for transient failures
- Health check endpoints

### Security
- Input validation and sanitization
- Rate limiting for operations
- Audit logging for sensitive operations

## Dependencies

### Core Dependencies
- `nexus-mcp`: The bridge library (local editable install)
- `temporalio`: Temporal Python SDK
- `nexus-rpc`: Nexus RPC framework
- `mcp`: Model Context Protocol implementation
- `pydantic`: Type validation and serialization

### Development Dependencies
- `pytest`: Testing framework
- `mypy`: Static type checking
- `ruff`: Code formatting and linting

The project uses `uv` for fast, reliable package management and virtual environment handling.