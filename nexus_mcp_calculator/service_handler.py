"""Calculator service handler implementation with MCP integration."""

import ast
import operator
import logging
import nexusrpc
from nexusmcp import MCPServiceHandler
from nexus_mcp_calculator.service import (
    CalculatorService,
    CalculateRequest,
    CalculateResponse,
    AddRequest,
    SubtractRequest,
    MultiplyRequest,
    DivideRequest,
    PowerRequest,
    SumListRequest,
    BasicOperationResponse,
)

# Set up logging
logger = logging.getLogger(__name__)

# Create the MCP service handler registry
mcp_service_handler = MCPServiceHandler()


class SafeExpressionEvaluator:
    """Safe mathematical expression evaluator using AST parsing."""
    
    # Allowed operators for safe evaluation
    ALLOWED_OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.Mod: operator.mod,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }
    
    # Allowed functions
    ALLOWED_FUNCTIONS = {
        "abs": abs,
        "round": round,
        "max": max,
        "min": min,
        "sum": sum,
    }
    
    def evaluate(self, expression: str) -> float:
        """Safely evaluate a mathematical expression."""
        try:
            # Parse the expression into an AST
            tree = ast.parse(expression.strip(), mode="eval")
            return self._eval_node(tree.body)
        except Exception as e:
            raise ValueError(f"Invalid expression '{expression}': {e}")
    
    def _eval_node(self, node: ast.AST) -> float:
        """Recursively evaluate an AST node."""
        if isinstance(node, ast.Constant):
            # Handle numeric constants
            if isinstance(node.value, (int, float)):
                return float(node.value)
            else:
                raise ValueError(f"Unsupported constant type: {type(node.value)}")
        
        elif isinstance(node, ast.BinOp):
            # Handle binary operations (e.g., +, -, *, /)
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)
            op = type(node.op)
            
            if op not in self.ALLOWED_OPERATORS:
                raise ValueError(f"Unsupported operator: {op.__name__}")
            
            if op == ast.Div and right == 0:
                raise ValueError("Division by zero")
            
            return self.ALLOWED_OPERATORS[op](left, right)
        
        elif isinstance(node, ast.UnaryOp):
            # Handle unary operations (e.g., -x, +x)
            operand = self._eval_node(node.operand)
            op = type(node.op)
            
            if op not in self.ALLOWED_OPERATORS:
                raise ValueError(f"Unsupported unary operator: {op.__name__}")
            
            return self.ALLOWED_OPERATORS[op](operand)
        
        elif isinstance(node, ast.Call):
            # Handle function calls
            if not isinstance(node.func, ast.Name):
                raise ValueError("Complex function calls not supported")
            
            func_name = node.func.id
            if func_name not in self.ALLOWED_FUNCTIONS:
                raise ValueError(f"Function '{func_name}' not allowed")
            
            # Evaluate arguments
            args = [self._eval_node(arg) for arg in node.args]
            
            try:
                # Special handling for round function - second argument must be int
                if func_name == "round" and len(args) > 1:
                    args[1] = int(args[1])
                
                return float(self.ALLOWED_FUNCTIONS[func_name](*args))
            except Exception as e:
                raise ValueError(f"Error calling function '{func_name}': {e}")
        
        else:
            raise ValueError(f"Unsupported AST node type: {type(node)}")


@mcp_service_handler.register
@nexusrpc.handler.service_handler(service=CalculatorService)
class CalculatorHandler:
    """Nexus service handler for calculator operations."""
    
    def __init__(self) -> None:
        self.evaluator = SafeExpressionEvaluator()
    
    @nexusrpc.handler.sync_operation
    async def calculate(
        self, 
        _ctx: nexusrpc.handler.StartOperationContext, 
        input: CalculateRequest
    ) -> CalculateResponse:
        """Evaluate a mathematical expression and return the result.
        
        Safely evaluates mathematical expressions using AST parsing.
        Supports basic arithmetic operators (+, -, *, /, %, **) and
        common functions (abs, round, max, min, sum).
        """
        logger.info(f"🧮 Calculator.calculate called with expression: '{input.expression}'")
        try:
            result = self.evaluator.evaluate(input.expression)
            response = CalculateResponse(result=result, expression=input.expression)
            logger.info(f"🧮 Calculator.calculate result: {result}")
            return response
        except ValueError as e:
            logger.error(f"🧮 Calculator.calculate error: {e}")
            raise nexusrpc.HandlerError(
                str(e),
                type=nexusrpc.HandlerErrorType.BAD_REQUEST
            )
    
    @nexusrpc.handler.sync_operation
    async def add(
        self, 
        _ctx: nexusrpc.handler.StartOperationContext, 
        input: AddRequest
    ) -> BasicOperationResponse:
        """Add two numbers together."""
        logger.info(f"➕ Calculator.add called: {input.a} + {input.b}")
        result = input.a + input.b
        operation = f"{input.a} + {input.b} = {result}"
        response = BasicOperationResponse(result=result, operation=operation)
        logger.info(f"➕ Calculator.add result: {result}")
        return response
    
    @nexusrpc.handler.sync_operation
    async def subtract(
        self, 
        _ctx: nexusrpc.handler.StartOperationContext, 
        input: SubtractRequest
    ) -> BasicOperationResponse:
        """Subtract the second number from the first."""
        result = input.a - input.b
        operation = f"{input.a} - {input.b} = {result}"
        return BasicOperationResponse(result=result, operation=operation)
    
    @nexusrpc.handler.sync_operation
    async def multiply(
        self, 
        _ctx: nexusrpc.handler.StartOperationContext, 
        input: MultiplyRequest
    ) -> BasicOperationResponse:
        """Multiply two numbers together."""
        logger.info(f"✖️ Calculator.multiply called: {input.a} * {input.b}")
        result = input.a * input.b
        operation = f"{input.a} * {input.b} = {result}"
        response = BasicOperationResponse(result=result, operation=operation)
        logger.info(f"✖️ Calculator.multiply result: {result}")
        return response
    
    @nexusrpc.handler.sync_operation
    async def divide(
        self, 
        _ctx: nexusrpc.handler.StartOperationContext, 
        input: DivideRequest
    ) -> BasicOperationResponse:
        """Divide the first number by the second."""
        if input.b == 0:
            raise nexusrpc.HandlerError(
                "Division by zero is not allowed",
                type=nexusrpc.HandlerErrorType.BAD_REQUEST
            )
        
        result = input.a / input.b
        operation = f"{input.a} / {input.b} = {result}"
        return BasicOperationResponse(result=result, operation=operation)
    
    @nexusrpc.handler.sync_operation
    async def power(
        self, 
        _ctx: nexusrpc.handler.StartOperationContext, 
        input: PowerRequest
    ) -> BasicOperationResponse:
        """Raise the base to the power of the exponent."""
        try:
            result = input.base ** input.exponent
            operation = f"{input.base} ^ {input.exponent} = {result}"
            return BasicOperationResponse(result=result, operation=operation)
        except OverflowError:
            raise nexusrpc.HandlerError(
                "Result too large to compute",
                type=nexusrpc.HandlerErrorType.BAD_REQUEST
            )
    
    @nexusrpc.handler.sync_operation
    async def sum_list(
        self, 
        _ctx: nexusrpc.handler.StartOperationContext, 
        input: SumListRequest
    ) -> BasicOperationResponse:
        """Sum all numbers in the provided list."""
        logger.info(f"🔢 Calculator.sum_list called with {len(input.numbers)} numbers")
        if not input.numbers:
            logger.error("🔢 Calculator.sum_list error: empty list")
            raise nexusrpc.HandlerError(
                "Cannot sum an empty list",
                type=nexusrpc.HandlerErrorType.BAD_REQUEST
            )
        
        result = sum(input.numbers)
        numbers_str = ", ".join(str(n) for n in input.numbers)
        operation = f"sum([{numbers_str}]) = {result}"
        response = BasicOperationResponse(result=result, operation=operation)
        logger.info(f"🔢 Calculator.sum_list result: {result}")
        return response