# Sitemap Path Contract

A local build assertion for generated XML sitemap leaves. Fail CI if archive
paths appear or if a required route group drops out. No page crawling, network
requests, third-party packages, or changes to the sitemap.

```bash
python sitemap_path_contract.py dist/sitemap-0.xml \
  --deny '/docs/v[0-9]+\.[0-9]+(/.*)?' \
  --require '/docs/latest/.*' --require '/'
```

Patterns are Python regular expressions and must match the **whole path**.
Query strings and fragments are ignored; percent-encoding is left unchanged.
Pass multiple leaf files when the generator splits the output. Each required
pattern needs at least one matching URL across **all** input files. Sitemap
indexes, gzip input and robots/canonical tags are outside scope. A URL missing
from a sitemap can still be crawled and indexed.

Exit codes: **0** passes, **1** contract mismatch, **2** invalid input/options.
Requires Python 3.9+. Run the tests with `python -B -m unittest -v`.


## Verified example

On Dec 20, 2026 UTC, the [published Autark8s sitemap](https://autark8s.org/sitemap-0.xml)
contained 167 URLs. The rule above flagged 70 archived paths while the root,
latest docs, and the three required marketing routes were present. The same
check passed with 97 URLs on a local copy with the archive entries removed.
That local control does not change the deployed site or its indexing policy.

Original report: [autark8s.org #56](https://github.com/a-h-i/autark8s.org/issues/56).

## Check emitted HTML as well as the sitemap

A sitemap rule can pass even when an expected page is absent from the
build artifact. Provide explicitly selected routes for an offline check:

```sh
python sitemap_path_contract.py build/sitemap.xml --html-root build --html-route /docs/adr --html-route /docs/adr/adr-005
```

A slash-terminated route expects `index.html`; an extensionless route without
a trailing slash accepts either a directory index or a sibling `.html` file.
Checks use exact case on all platforms and require nonempty files. Use paths
relative to the build root (omit the deployment prefix). HTML routes are
independent of sitemap assertions; add `--require` if the route must also
be listed. Only ASCII slugs with letters, digits, underscore and hyphen
are supported. This does not start a server or verify redirects, links,
or HTML contents. See [Docusaurus routing](https://docusaurus.io/docs/advanced/routing).
