# Automatic DevFlow mode

Read `devflow-mode` in the host's user configuration directory, alongside `devflow-models.md`. The current setting is Off if the file's value is `off` and On otherwise. For a status-only request, report the current setting and finish.

Show the current setting and, when a choice is needed, offer **On** or **Off** independently of models and budgets. On gives new sessions guidance to enter DevFlow mode for substantial engineering tasks. Off lets the user enter mode explicitly. An explicit choice in the user's request is sufficient confirmation.

When the user chooses a setting, save one UTF-8 line containing `on` or `off` to `devflow-mode`. Write a temporary file without a byte order mark in the same directory and replace `devflow-mode` with it. Report the saved setting and that it applies to new sessions. For requests about automatic mode alone, finish here.
