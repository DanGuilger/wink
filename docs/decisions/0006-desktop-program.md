# 0006. Wink is an installed program, in its own window

- Status: Accepted
- Date: 2026-12-16

## Context

[Decision 0001](0001-app-stack.md) had the interface running in the browser and
left a desktop package for later. Opening a browser tab from a terminal made
Wink look like a website, which is the opposite of what it promises: a program
that lives on your computer. Running in the background, planned for block 8, also
asks for a program and not for a tab.

## Options

All three keep the interface and the back end exactly as they are.

- **pywebview.** A window around the web engine the system already has. Light and
  in Python, which the project already uses. Automatic updates and an icon next
  to the clock are left for us to build.
- **Tauri.** As light, with those extras included, but it adds Rust as a third
  language and still needs the Python side packaged apart.
- **Electron.** The best known, but it ships a whole browser with every app, too
  heavy for the modest profile of
  [decision 0002](0002-local-models-and-modest-hardware.md).

## Decision

- Wink opens in its own window, with **pywebview**.
- On Windows it uses WebView2, the engine of Edge. It never uses Internet
  Explorer's engine, which pywebview would otherwise fall back to.
- **The window can reach only this computer.** Anything from the internet, such
  as news and their pictures, comes through the back end.
- Where there is no engine to use, Wink opens in the browser.
- The first Windows installer comes with `0.1`. Automatic updates, a first-run
  guide and a signed installer come with `1.0`.

## Consequences

- People open Wink like any other program, and never see a terminal.
- Left alone, WebView2 contacted Google and Microsoft even when all it showed was
  a local page. A rule now blocks it and a test guards the rule. Check it again
  whenever the window's engine or library changes.
- Until the installer is signed, Windows warns about an unknown publisher.
- On Linux the window needs GTK or Qt with a web engine, which people install
  themselves.
