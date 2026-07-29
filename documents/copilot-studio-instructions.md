# Writing agent instructions in Microsoft Copilot Studio

Source:
https://learn.microsoft.com/en-us/microsoft-copilot-studio/authoring-instructions

Instructions are the central directions an agent follows. They help the
orchestrator decide which configured knowledge source, topic, tool, or other agent
to use, how to fill tool inputs, and how to present a response.

## Ground instructions in configured capabilities

An instruction cannot make an unavailable capability work. Before telling an
agent to use a source or tool, add and configure that source or tool in the agent.
Names and descriptions should be clear because the orchestrator uses them when
selecting what to call.

## Authoring approach

- State the agent's role, audience, and boundaries clearly.
- Describe the tasks it should handle and when each capability should be used.
- Reference configured objects through the Copilot Studio authoring experience.
- Avoid contradictory rules.
- Test instruction changes in the test pane.
- Republish an already published agent after changing its instructions.

## Citations

Do not use instructions to suppress, replace, or interfere with the citation
behavior defined by Copilot Studio. Citation behavior is managed by the
orchestrator and is important for grounded answers.

This note is a concise, derived reference. Follow the linked Microsoft Learn page
for the current authoring guidance.
