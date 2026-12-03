# Keyboard Themes

Animated, game and show inspired themes for a **full-size Razer keyboard**. Each theme has a few animations, and a random one takes over every 30 to 60 minutes.

**[Preview all 100+ themes in your browser](https://beegbenzo.github.io/keyboard-themes/)** (nothing to install)

## You need
- A Windows PC
- A **full-size Razer keyboard** (with a number pad) that has per-key RGB. Made on a Huntsman Elite; other models are untested.
- **Razer Synapse** installed and running, with **Chroma** turned on
- **Python**, free from the Microsoft Store (step 1)

## Set it up
1. **Get Python.** Open the **Microsoft Store**, search **Python**, pick the newest **Python 3** and press **Get**. (Already have Python? Skip this.)
2. **Download this project.** Press the green **Code** button near the top of this page, then **Download ZIP**.
3. **Unzip it.** Right-click the ZIP and choose **Extract All**. (Running it from inside the ZIP will not work.)
4. **Double-click `start.bat`.** If Windows asks whether you trust the file, you can read every line of it and of `run.py` first; they are plain text.
5. A black window says *Keyboard Themes is running*. **Leave it open** (minimising is fine). Closing it stops the themes.
6. **Pick a theme.** The preview page opens in your browser by itself (or go to http://127.0.0.1:8790/preview).

## Start it with Windows (optional)
Press `Win + R`, type `shell:startup`, press Enter. Right-click `start.bat`, **Copy**, then in the Startup folder right-click and **Paste shortcut**.

## If something is wrong
| Problem | Try this |
|---|---|
| It says you need Python | Do step 1, then run `start.bat` again. |
| "Razer software not reachable" | Open Razer Synapse and turn Chroma on, then wait a few seconds. |
| Window runs but the keys do not change | In Synapse, check that Chroma apps are allowed to control the keyboard, and close other lighting programs. |
| The preview page does not open | The black window must still be open. |

## Pick one or shuffle
By default a random theme takes over every 30 to 60 minutes. On the preview page press **Always use this one** to stick with a favourite, or **Shuffle** to go back.

## Settings (config.json, restart after editing)
| Setting | What it does |
|---|---|
| `city` | Your city name, e.g. `"Denver"`. Rain, snow, storms, wind, sunrise and sunset then visit your themes. Empty = off. |
| `brightness` | 0.1 to 1.0 |

## Privacy
- Weather: only the city name and its rough position are sent to [Open-Meteo](https://open-meteo.com/).
- It never reads your keystrokes.
- The preview page is only reachable from your own computer.

## Disclaimer
Unofficial fan art. Games, shows and brands belong to their owners; this project is not affiliated with or endorsed by any of them, or by Razer.
Animations are designed without hard flashes, but if you are light sensitive, take care.
