# Dataset Card

## Purpose

Regression fixtures for Infinite Image Browsing metadata parsing.

## Contents

- 51 images under `fixtures/images/`
- PNG: 26, JPEG: 14, WebP: 6, AVIF: 5
- 49 unique image binaries; two duplicate pairs preserve distinct original paths
- Two `.txt` generation-info sidecars
- `test-error/log.html`, required by IIB's `FooocusParser`

## Source coverage

| Source | Fixtures |
| --- | ---: |
| ComfyUI | 22 |
| Stable Diffusion WebUI | 17 |
| StableSwarmUI | 4 |
| Fooocus | 2 |
| NovelAI | 1 |
| InvokeAI | 1 |
| Z-Image-Turbo API | 1 |
| No source identified | 3 |

## New parser cases

- Dynamic Prompts `Template` and `Negative Template`
- `.txt` generation-info fallback
- LyCORIS `<lyco:...>` extraction
- `extraJsonMetaInfo` fields
- Postprocess-only metadata
- Z-Image-Turbo API metadata
- Large ComfyUI workflows from Civitai (`parser-cases/civitai-workflows/`): Legendaer's "ComfyUI Image Workflows" V40, Basic (hires fix, detailer pipes, wildcards, Power Lora Loader) and Advanced (Image Saver with LoRA Manager, detailer pipes, switches; PNG with an A1111 `parameters` chunk next to the graph)
- Blink's AIO SDXL workflow v6 (Civitai 1621455) (`parser-cases/civitai-workflows/`): `Ryuu_TokenCountTextBox` nodes act as unknown text nodes feeding a `StringConcatenate`, so graphwalk extracts no prompt from them; PNG with an A1111 `parameters` chunk next to the graph

Existing coverage includes ComfyUI workflows, custom samplers, Image Saver, wildcard nodes, Fooocus HTML logs, LoRA extraction, PNG text chunks, EXIF/XMP, WebP, and AVIF.

## JSON

`baseline/iib-main.json` is the direct output of IIB's parser against a clean `origin/main` checkout.

## Limitations

- This is a regression snapshot, not a correctness specification.
- The original corpus is not exhaustively content-rated.
- Some prompts reference third-party material or contain sensitive terms.
