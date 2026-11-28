# Contributing

Thanks for helping. Useful contributions include:

- **New models**: add a block to `configs/models.yaml` and a row to `docs/MODELS.md`. Include the license, and
  test that it generates on your hardware. Say which GPU you used in the PR.
- **New style presets**: add them to `configs/styles.yaml`. Please include an example image in the PR description.
- **Bug reports**: paste the full output of `python scripts/doctor.py` along with the error.

Ground rules
- Keep the environment conda-forge only. Use pip only for something that does not exist on conda-forge, and say why.
- No API keys, tokens or model weights in commits.
- Don't add models whose license forbids redistribution of outputs without labelling them clearly.
