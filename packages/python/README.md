# open-helplines (Python)

Crisis and support helplines by country, from the
[open-helplines](https://github.com/mpatel-playground/open-helplines) dataset.
No dependencies; Python 3.9+.

**Not an emergency service.** If someone is in immediate danger, call the local
emergency number. Entries marked `provisional` have a single source: check them
before relying on them.

```python
import open_helplines as helplines

helplines.for_country("GB", category="suicide")           # list of helpline dicts
helplines.for_country("US", verified_only=True)
helplines.emergency("GB")                                 # emergency numbers
helplines.country("IE")                                   # the full entry, or None
helplines.countries()                                     # ["AU", "CA", ...]

helplines.refresh()   # optional: load the live API instead of the bundled snapshot
```

Each helpline is a dict with the fields described in the dataset's
[field reference](https://github.com/mpatel-playground/open-helplines/blob/main/CONTRIBUTING.md#field-reference)
(`name`, `categories`, `contacts`, `availability`, `status`, `sources`, ...).

The package bundles a snapshot of the data, so lookups work offline. Nothing
touches the network unless you call `refresh()`, which replaces the snapshot in
memory with `https://mpatel-playground.github.io/open-helplines/v1/all.json`.

## Building

```sh
python3 packages/python/build_snapshot.py            # writes src/open_helplines/snapshot.json
python3 -m build packages/python
```

From a source checkout without a snapshot, the package reads `data/countries/`
directly. Tests: `python3 -m unittest discover -s packages/python/tests`.

The code is MIT; the data is CC0 (`DATA_LICENSE.md` in the repository).
