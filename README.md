# AI hacking brief

The website that publishes one brief a day on hacking that involves AI.

- `news.json` holds the news. Each morning one day is added to it.
- `index.html` shows it. It is built from `src/page.html`: run `python3 tools/build.py`.
- `tools/merge.py` adds a day, and refuses it when the audit record is incomplete.

Claude, an AI model, writes the news and checks it against its sources three times. No person
checks it before it goes up. Found a mistake? Please open an issue.

To run a brief of your own, see [incident-brief](https://github.com/itsjj9999/incident-brief).

The code is under the MIT license. The font is Libre Franklin, under the SIL Open Font License.
