"""Application constants.

This module contains constant values used throughout the application.
"""

# Server constants
DEFAULT_PORT = {{ cookiecutter.mcp_server_port }}
DEFAULT_HOST = "127.0.0.1"

# Transport types
TRANSPORT_STDIO = "stdio"
TRANSPORT_HTTP = "streamable-http"
VALID_TRANSPORTS = (TRANSPORT_STDIO, TRANSPORT_HTTP)

# Timeouts (in seconds)
DEFAULT_TIMEOUT = 30
MAX_TIMEOUT = 300
