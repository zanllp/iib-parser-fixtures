# IIB Parser Fixtures

Regression image fixtures for Infinite Image Browsing.

The repository contains one JSON file: `baseline/iib-main.json`.

## CLI

The CLI only:

1. recursively scans `fixtures/images/`
2. imports IIB's `parse_image_info()`
3. parses every image
4. writes the result to the JSON file

It does not compare output, run a verifier, use the service, or use the database.

## Generate

```powershell
python -m iib_parser_fixtures `
  --iib-root .upstream `
  --ref origin/main `
  --fixtures fixtures/images `
  --output baseline/iib-main.json
```

Use a clean IIB `origin/main` checkout. `--allow-dirty` is only for local investigation.

## Fixtures

The image directory is recursive. Original paths and names are preserved.

`test-error/log.html` is kept because IIB's `FooocusParser` reads it from the image directory.

## Review

```powershell
git diff -- baseline/iib-main.json
```

Fixtures originate from public GitHub issues and may contain sensitive prompts or third-party references.
