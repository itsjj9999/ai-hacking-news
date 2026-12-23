# AI hacking brief

The website that publishes one brief a day on hacking that involves AI.

- `news.json` holds the news. Each morning one day is added to it.
- `src/page.html` holds the design and the fixed text.
- `python3 tools/build.py` turns those two into the website: the front page, one page per day in
  `brief/`, the sitemap and the feed. Run it after every change, and do not edit those files by hand.
- `tools/merge.py` adds a day, and refuses it when the audit record is incomplete.

The news is automated by AI and can contain mistakes, so check the linked sources before you act on
it. Found one? Please open an issue.

To run a brief of your own, see [incident-brief](https://github.com/itsjj9999/incident-brief).

The code is under the MIT license. The font is Libre Franklin, under the SIL Open Font License.
