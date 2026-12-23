# User input in Codex

Ask only for choices the workflow needs and the user has not already made. Keep the workflow's options, order of decisions and approval boundaries.

- For a single choice, prefer the available Codex question tool. With `request_user_input_async`, give each question a self-contained `title` and its suggested `options`. The first suggestion is preselected. Only the user's reply counts.
- For multiple selections, use a multi-select control only if supported. Otherwise list numbered choices in chat and invite a reply with several numbers or free text. If no question tool is available, ask in chat.
- Send each round once. An asynchronous call returns before the user answers. If a reply is still needed, leave the decision pending and end the turn. Do not sleep, poll, repeat the question or proceed on an assumed answer. Resume from the answered step. If only part was answered, ask only for what remains.
