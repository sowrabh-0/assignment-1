# Topics in Microsoft Copilot Studio

Source:
https://learn.microsoft.com/en-us/microsoft-copilot-studio/authoring-create-edit-topics

A topic defines a portion of the conversation between a user and an agent.
Topics are appropriate for interactions that need authored questions, messages,
conditions, variables, or other deterministic conversation behavior.

## Topic selection

With generative orchestration, descriptions help the agent select an appropriate
combination of topics, tools, and knowledge. With classic orchestration, trigger
phrases and natural-language understanding are central to choosing a topic.

## Authoring

A maker can create a topic manually or describe the desired behavior and let
Copilot generate supported nodes. Common node types include messages, questions,
conditions, variable operations, tool calls, and transitions to another topic.

## Testing and publishing

- Give the topic a clear purpose and description.
- Test expected trigger phrases and ambiguous user wording.
- Verify each branch and variable value.
- Resolve topic-checker errors before publishing.
- Test how the topic interacts with generative answers and other topics.
- Publish again after making changes that should reach users.

This note is a concise, derived reference. Follow the linked Microsoft Learn page
for the current authoring experience, node types, and limits.
