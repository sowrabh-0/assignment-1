# Tools and actions in Microsoft Copilot Studio

Source:
https://learn.microsoft.com/en-us/microsoft-copilot-studio/library-add-actions

Tools let an agent perform work beyond answering from instructions and knowledge.
They can call APIs, run flows, use connectors, execute prompts, and interact with
external services. Some older Copilot Studio experiences and documentation refer
to tools as actions.

## Create a tool

1. In Copilot Studio, select **Tools** in the left navigation.
2. Select **New tool**.
3. Choose the tool type that fits the task:
   - Prompt
   - Agent flow
   - Computer use
   - Model Context Protocol
   - Custom connector
   - REST API
4. Complete the selected creation experience.
5. Confirm that the new tool appears on the Tools page.

## Add a tool to an agent

1. On the Tools page, select the menu next to the tool.
2. Select **Add to agent**.
3. Choose the target agent.
4. Select the tool and configure a connection if Copilot Studio requests one.
5. Select **Add to agent**.
6. Review the tool's name, description, inputs, outputs, and any connection
   settings in the agent.
7. Test the agent with requests that should and should not invoke the tool.

The tool description is important because orchestration uses the conversation
context and description to decide when the tool should run. Adding a tool to
multiple agents keeps the underlying component shared while allowing
agent-specific input, output, and configuration wrappers.

This note is a concise, derived reference. Follow the linked Microsoft Learn page
for the current interface, supported tool types, and limitations.
