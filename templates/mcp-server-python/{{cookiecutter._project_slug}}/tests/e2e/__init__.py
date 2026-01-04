"""End-to-end tests package.

This package contains end-to-end tests that verify complete MCP workflows
from client connection to result verification.

E2E tests are designed to:
- Test the server as a whole, not individual components
- Verify MCP protocol communication works correctly
- Test tool discovery, invocation, and response handling
- Test resource access and prompt generation
- Verify error handling across the protocol boundary

Test Categories:
- E001: Tool Discovery Workflow
- E002: Hello Tool Workflow
- E003: Add Numbers Tool Workflow
- E004: Echo Tool Workflow
- E005: Resource Access Workflow
- E006: Prompt Workflow
- E007: Error Handling Workflow
- E008: Multiple Tool Calls Workflow

Running E2E Tests:
    poetry run pytest tests/e2e/ -v -m e2e

Note:
    E2E tests may take longer than unit tests as they involve
    full MCP protocol communication.
"""
