# Contributing

Bug reports, ideas and pull requests are welcome.

## Report a mistake

[Open an issue](https://github.com/Ftoy99/osm_xml/issues/new/choose), best with a few lines of `.osm` that show it. For a security problem, see [SECURITY.md](SECURITY.md).

## Change something

For a new feature, open an issue first, so that nobody works for nothing.

1. Install the Blood version that `workspace.blood` names: `blood toolchain install X.Y.Z`.
2. Make a branch. One pull request is one topic.
3. Run what GitHub runs too:

   ```sh
   blood check
   blood lint
   blood test
   blood run town.main -- examples/town.osm
   ```
4. Add a line to `CHANGELOG.md` if people who use the package will notice the change. If it breaks their code, say what they have to change.
5. Open the pull request. It can be merged when `tests passed` is green, and becomes one commit on `master`.

## What fits

- **No files, no network.** The package takes bytes and gives data (`caps: []`). Downloading and drawing belong in packages of their own.
- **No new dependencies** other than Blood's own.
- **Files are not trusted.** Bad input gives an `Error` or an `Option`, never a crash, an endless loop or endless memory.
- **Never a guess.** What cannot be read is counted or reported.
- **Units are in the names:** `metres`, `seconds`, `kmh`.
- **Every public name has a comment** that says what it does and where its limits are.
- **Tests** show the case that was wrong or is new. Where there is a slow, simple way to the same result, compare with it on random maps.
- **No copied code** from projects with another licence, and no real map data in the repository: it is under the ODbL. Invent a small map.

How the parts fit together: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). What is planned: [docs/ROADMAP.md](docs/ROADMAP.md).
