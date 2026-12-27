# Releasing

**A new version of this package**

1. Pick the number: `0.1.1` if it only fixes, `0.2.0` if it adds something or changes what people's code relies on.
2. Set `version` in `package.blood`, the date and the changes in `CHANGELOG.md`, and the version table and the install line in `README.md`.
3. Wait until the tests on GitHub are green.
4. Tag that commit `v` + the number, make a GitHub release with the text of the changelog, and submit the tag at [blood.supply](https://blood.supply).

A published tag is never moved or deleted. A mistake is fixed by the next version.

**A new version of Blood**

1. The run "newest Blood" tries it the night after it comes out.
2. Green: add it to the list in `.github/workflows/test.yml` and to the table in `README.md`, and raise the pin with `blood toolchain use X.Y.Z` and `blood pkg update`.
3. Red: fix it so that the older versions still pass. If that cannot be done, drop them in a `0.x.0` version, and say so in the changelog.
