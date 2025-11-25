import sys
from contextlib import AsyncExitStack
from pathlib import Path
from typing import Any, Awaitable, Callable, ClassVar, Self

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client 

class MCPClient:  
    """MCP client to interact with MCP server.  
    
    Usage:
        async with MCPClient (server_path) as client:
            # Call client methods here...
            # 
    """

    client_session: ClassVar[ClientSession]

    def __init__(self, server_path: str):
        self.server_path = server_path
        self._exit_stack = AsyncExitStack()

    async def __aenter__(self) -> Self:
        try:
            cls = type(self)
            cls.client_session = await self._connect_to_server()
            return self
        except Exception:
            # If connection fails, clean up the exit stack
            await self._exit_stack.aclose()
            raise
    
    async def __aexit__(self, *_) -> None:
        await self._exit_stack.aclose()

    async def _connect_to_server(self) -> ClientSession:
        # Verify server file exists
        if not Path(self.server_path).exists():
            raise FileNotFoundError(f"Server file not found: {self.server_path}")
        
        read, write = await self._exit_stack.enter_async_context(
            stdio_client(
                server=StdioServerParameters(
                    command=sys.executable,
                    args=[self.server_path],
                    env=None,
                )
            )
        )
        client_session = await self._exit_stack.enter_async_context(
            ClientSession(read, write)
        )
        await client_session.initialize()
        return client_session
        
    async def list_all_members(self) -> None:
        """List all available tools, prompts, and resources."""
        print("MCP Server Members")
        print("=" * 50)
        
        sections = {
            "tools": self.client_session.list_tools,
            "prompts": self.client_session.list_prompts,
            "resources": self.client_session.list_resources
        }
        for section, listing_method in sections.items():
            await self._list_section(section, listing_method)

        print("\n" + "=" * 50)

    async def _list_section(
            self,
            section: str,
            list_method: Callable[[], Awaitable[Any]],
    ) -> None:
        try:
            items = getattr(await list_method(), section)
            if items:
                print(f"\n{section.upper()} ({len(items)}):")
                print("-" * 30)
                for item in items:
                    description = item.description or "No description"
                    print(f" > {item.name} - {description}")
            else:
                print(f"\n{section.upper()}: None available")
        except Exception as e:
            print(f"\n{section.upper()}: Error - {e}")
