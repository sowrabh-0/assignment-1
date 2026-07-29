# Agent flows in Microsoft Copilot Studio

Source:
https://learn.microsoft.com/en-us/microsoft-copilot-studio/flows-overview

Agent flows automate repeatable work and integrate applications and services.
An agent flow has a trigger and at least one action. A trigger starts the flow;
an action is a task performed after the flow starts.

## Types of actions

- AI capabilities can generate text, process documents, run prompts, call an
  agent, or create a reply.
- Human-in-the-loop actions can request approval or other human input.
- Built-in operations provide conditions, loops, data operations, date and time
  functions, and child flows.
- Connectors interact with Microsoft 365, third-party services, and custom
  systems.

## Create an agent flow

In the classic experience, open **Workflows** and select **New agent flow**. You
can create the flow in either of these ways:

1. Describe the required automation in natural language, then refine the
   generated flow.
2. Use the visual designer to add and configure triggers, actions, conditions,
   and loops.

An agent flow with the **When an agent calls the flow** trigger can be added to
an agent as a tool. Test runs from the flow designer or the agent's embedded test
chat do not consume Copilot Studio capacity, while production actions can consume
the environment's allocated capacity.

This note is a concise, derived reference. Follow the linked Microsoft Learn page
for the current authoring experience, capacity rules, and limitations.
