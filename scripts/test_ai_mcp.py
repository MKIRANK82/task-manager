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
            
            instructions = """
You are testing task dependency behavior.

Perform the following test using the task management MCP tools.

1. Create a top-level task named:
   "AI Dependency Test"

2. Create two subtasks:
   - "Prepare requirements"
   - "Build implementation"

3. Make "Build implementation" depend on
   "Prepare requirements".

4. Read the dependency information for
   "Build implementation".

5. Do NOT complete "Build implementation" while its
   dependency is unsatisfied.

6. Add a comment to "Build implementation" saying:
   "Waiting for prerequisite task to be completed."

7. Complete "Prepare requirements" with progress 100.

8. Read the dependency information for
   "Build implementation" again.

9. Verify that its dependency is now satisfied and that
   the task is ready.

10. Add a comment to "Build implementation" saying:
    "Prerequisite completed. Work can now proceed."

11. Complete "Build implementation" with progress 100.

12. Complete the parent task with progress 100.

13. Report:
    - parent task number
    - both subtask numbers
    - dependency relationship
    - dependency state before prerequisite completion
    - dependency state after prerequisite completion
    - final status of all three tasks

Do not delete any tasks.
Do not modify unrelated tasks.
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