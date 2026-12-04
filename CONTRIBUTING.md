# Contributing

Place images anywhere below `fixtures/images/`. Discovery is recursive.

Keep parser sidecars such as Fooocus `log.html` next to the images that use them. Do not add unrelated local files.

Regenerate the single JSON:

```powershell
python -m iib_parser_fixtures `
  --iib-root <clean-iib-main> `
  --ref origin/main `
  --output baseline/iib-main.json
```

Review it manually:

```powershell
git diff -- baseline/iib-main.json
```

Do not add secondary JSON manifests or per-version snapshots.
