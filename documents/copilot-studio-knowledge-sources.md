# Knowledge sources in Microsoft Copilot Studio

Source:
https://learn.microsoft.com/en-us/microsoft-copilot-studio/knowledge-copilot-studio

Knowledge sources give a Copilot Studio agent trusted information it can use when
forming generative answers. Sources can be configured when an agent is created,
added later on the Knowledge page, or selected inside a generative answers node
for a particular topic.

## How knowledge is used

Agent-level knowledge is available to the agent's orchestration process.
Topic-level knowledge can be used for a specific intent. Generative answers can
serve as a primary response mechanism or as a fallback when authored topics do
not answer the user's question.

## Source types

Supported options include public websites, uploaded files, SharePoint,
Dataverse, Azure AI Search, and other configured enterprise or external sources.
Availability, limits, and authentication requirements vary by source type and
agent experience.

## Quality considerations

- Add only sources that are relevant to the agent's purpose.
- Give sources clear names and descriptions so orchestration can select them.
- Keep source content accurate and current.
- Test questions against individual sources as well as the complete agent.
- Review source-level analytics where available.
- Apply authentication and data policies to restricted organizational content.

This note is a concise, derived reference. Follow the linked Microsoft Learn page
for the current source types, limits, and authentication requirements.
