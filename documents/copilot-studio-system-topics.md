# System topics in Microsoft Copilot Studio

Source:
https://learn.microsoft.com/en-us/microsoft-copilot-studio/authoring-system-topics

Copilot Studio agents contain custom topics created by makers and system topics
added automatically by Copilot Studio. System topics implement common
conversation events and essential behavior. They can't be deleted, but system
topics that aren't needed can be turned off.

## Common system topics

- **Conversation Start** greets a user when the agent first engages.
- **Conversational boosting** generates an answer from connected data when no
  matching authored response is found.
- **End of Conversation** confirms that the user's question was answered.
- **Escalate** handles requests to speak with a human.
- **Fallback** responds when the agent can't match the user's request.
- **Multiple Topics Matched** asks the user to choose when several topics are
  close matches.
- **On Error** provides conversation and error information after a user-facing
  conversation error.
- **Reset Conversation** clears variables and begins again with the current
  published agent.
- **Sign in** asks a user to authenticate when authentication is required.

Classic agents can also include built-in topics such as Greeting, Thank you,
Goodbye, Start over, Confirmed Success, and Confirmed Failure.

System topics trigger from relevant events, trigger phrases, or an explicit
redirect from another topic. Microsoft recommends becoming comfortable with
end-to-end topic authoring before heavily customizing system topics.

This note is a concise, derived reference. Follow the linked Microsoft Learn page
for the current list, trigger behavior, channel differences, and limitations.
