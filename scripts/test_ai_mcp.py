import asyncio

from agents import Agent, Runner
from agents.mcp import MCPServerStreamableHttp


async def main():

    async with MCPServerStreamableHttp(
        name="Task Manager MCP",
        params={
            "url": "http://127.0.0.1:8061/mcp",
            "timeout": 10,
        },
        cache_tools_list=True,
    ) as task_server:

        agent = Agent(
            name="Task Manager AI",
            instructions="""
You are testing my task-management MCP system.

Use the MCP tools rather than merely describing what should be done.

Perform this workflow:

1. Create a top-level task named:
   "AI MCP End To End Test"

2. Create these subtasks under it:
   - Analyse requirements
   - Implement solution
   - Validate result

3. Under "Implement solution", create:
   - Write code
   - Run tests

4. Add the tag "ai-action" to "Write code".
   Mark it important.

5. Use list_tasks with tag="ai-action" to find the AI work.

6. Simulate completing that work by updating "Write code"
   to status completed.

7. Try to permanently delete the TOP-LEVEL test task with
   confirm=true BEFORE completing the other tasks.

   This deletion SHOULD fail because unfinished tasks remain.
   Do not treat that failure as an error in the test.

8. After the expected deletion failure, mark every remaining
   task in this test hierarchy completed.

9. Permanently delete the TOP-LEVEL task hierarchy with
   confirm=true.

10. Report:
    - root task number
    - subtasks created
    - ai-action task found
    - whether the first delete correctly failed
    - whether the final hierarchy delete succeeded

Do not operate on tasks outside the
"AI MCP End To End Test" hierarchy.
""",
            mcp_servers=[task_server],
        )

        result = await Runner.run(
            agent,
            "Run the complete MCP end-to-end test now.",
            max_turns=40,
        )

        print("\n========== RESULT ==========\n")
        print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())