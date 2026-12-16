# 0002. Local models: one interface, Ollama by default, built for modest hardware

- Status: Accepted
- Date: 2026-12-15

## Context

Wink must run well on weaker PCs: this is a hard requirement, not a nice to
have. The maintainer's machine (Intel i7-14700KF, 32 GB RAM, RTX 4070) is far
above that, so measuring only there would hide exactly the problems that
matter.

## Options

- **Ollama.** Simple install on Windows and a large model library, but users
  install it separately and we do not control its version.
- **LM Studio.** A friendly app, but closed source: an open project should not
  depend on it by default.
- **llama.cpp bundled with Wink.** Full control and a one-step install, but
  much more work: model downloads, process management, GPU builds on Windows.

## Decision

- **One interface.** Every model call goes through a single interface that
  follows the OpenAI-compatible API. Ollama is the default and documented
  runtime; LM Studio and the llama.cpp server work through the same interface.
  Bundling llama.cpp is reconsidered in block 10, only if the installer needs it.
- **Modest reference profile, the minimum Wink supports:** 8 GB RAM, a 4-core
  CPU, no dedicated GPU, 10 GB of free disk, Windows 10 or 11.
- **Every feature works on the modest profile.** A GPU only makes Wink faster.
- **AI is an enhancement, not a requirement.** If no model is available, or the
  machine cannot run one, Wink still works with ranking that needs no model.
- **Models are chosen by the evaluation** in block 3, within the modest
  profile's budget.
- **Every measurement is reported for two profiles:** modest and GPU. How the
  modest profile was produced is written next to the numbers.

## Consequences

- The practical ceiling is small quantized models, about 1 to 4 billion
  parameters. Larger models are opt-in.
- Heavy processing runs in the background, never while the user waits.
- The interface's motion must stay smooth on integrated graphics. The tooling
  and visual identity decisions set that budget.
- We need a way to test the modest profile: a real weaker machine, or a
  memory-capped environment such as Windows Sandbox.
