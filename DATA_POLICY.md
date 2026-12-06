# Data Policy

Fixtures were collected from public GitHub issue reports.

The images are included only as parser test inputs. This repository does not claim ownership or grant a separate reuse license for images, prompts, model names, characters, or other third-party material.

Source files are retained unchanged because rewriting can destroy metadata required by the parser. A maintainer should review files before reusing them outside this test set.

Some fixtures may contain sensitive prompts, adult terminology, or third-party references.

Images in `parser-cases/civitai-workflows/` were generated for this repository with public workflows from Civitai (they allow derivatives and use without credit):

* Basic and Advanced V40 workflows of [ComfyUI Image Workflows](https://civitai.com/models/1386234) by Legendaer, using Illustrious-XL v0.1 and a simple prompt. Their `workflow` chunk holds the author's workflow; apart from the prompt, the checkpoint name, the save paths, and a few node titles and detector labels that were emptied, nothing was edited.

* [Blink's AIO SDXL workflow v6](https://civitai.com/models/1621455), using NoobAI-XL (NAI-XL) V-Pred 1.0 and a simple prompt. Its `workflow` chunk holds the workflow author's graph; apart from the prompt, the checkpoint folder and the save paths, nothing was edited.