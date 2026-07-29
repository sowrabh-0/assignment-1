# Publishing and authentication in Microsoft Copilot Studio

Sources:

- https://learn.microsoft.com/en-us/microsoft-copilot-studio/publication-fundamentals-publish-channels
- https://learn.microsoft.com/en-us/microsoft-copilot-studio/configuration-authentication-azure-ad

An agent must be published before users can interact with it through a configured
channel. Publishing updates all connected channels. After changing an agent,
publish it again so new sessions receive the current content.

## Publishing workflow

1. Complete configuration and testing in the authoring experience.
2. Publish the agent.
3. Test the published version with a limited audience.
4. Configure the required channels.
5. Expand availability only after authentication, dependencies, and behavior have
   been verified.

Channel capabilities differ. Test formatting, suggested actions, attachments, and
other interaction features in every target channel.

## Authentication

Microsoft authentication is enabled by default for several Microsoft channels.
Manual authentication can be configured when an agent needs another supported
channel or access pattern. Microsoft Entra ID configuration can require an app
registration, scopes, API permissions, and tenant-administrator involvement.

Selecting no authentication allows anyone with access to the agent link to
interact with it. Microsoft recommends authentication for organizational or
restricted scenarios. An unauthenticated agent cannot use tools that require an
individual user's credentials.

This note is a concise, derived reference. Follow the linked Microsoft Learn pages
for current channel behavior and authentication configuration.
