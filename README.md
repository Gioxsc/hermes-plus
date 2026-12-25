# Hermes+

A calm dark look for the [Hermes](https://github.com/NousResearch/hermes-agent) desktop app on Windows, macOS and Linux.
It is a plugin: nothing in Hermes itself is changed, and switching it off brings the original look back.

## What it changes

- **Colors:** near-black surfaces, neutral white instead of Hermes blue, round white send button (dark mode only)
- **Icons:** one set of line icons in the rail, the sidebar and the chat box
- **Model logos:** in front of every chat, in the chat box, in the model menu and on subagent rows
- **Agents:** faces in 10 shapes and any color, calm rows, "Working now" or "Last active ..." as the second line
- **Sidebar:** 5 chats per agent at first with "Show more"; a click on an agent folds its chats (Ctrl+click, on a Mac Cmd+click, opens its Bot Chat); the "New chat" row is hidden, the + on an agent and the shortcut still work
- **Rail:** starts at the top, search sits above the bell, usage rings for Claude, ChatGPT and Gemini
- **Empty chat:** shows the agent's face and name
- **Wallpaper (off by default):** a picture of your choice behind Hermes, with a darkness slider

## Install

You need the Hermes desktop app with the current layout (icon rail on the far left). The command is the same on all three systems:

```bash
hermes plugins install Gioxsc/hermes-plus --enable
```

Then:

1. Restart Hermes.
2. Open the Plugins page in the app and switch **Hermes+** on, if it is not on yet. Hermes keeps the desktop part of a new plugin off until you allow it.
3. Set Hermes to **dark mode**. The colors and the wallpaper are made for dark mode only.

Most parts have a switch on the plugin's settings page. The wallpaper picture is chosen there too.

### Update and remove

```bash
hermes plugins update hermes-plus
hermes plugins remove hermes-plus
```

## Privacy

Hermes+ has no tracking and contacts no server of its own. Settings, faces and the wallpaper stay on your computer.
The usage rings ask Hermes for the plan limits of the accounts you are signed in to, the same numbers as `/usage`.

## Good to know

- Hermes+ is used daily on Windows. The macOS and Linux behavior was checked against the Hermes source code, not on real machines. Please open an issue if something looks off.
- It styles parts of the app that have no official plugin hook, so a Hermes update can break single details until Hermes+ is updated.
- This is a community plugin, not made or endorsed by Nous Research. The model logos belong to their owners.

## License

MIT, see [LICENSE](LICENSE). Icons and logos: see [THIRD_PARTY.md](THIRD_PARTY.md).
