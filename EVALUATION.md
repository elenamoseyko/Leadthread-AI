# Does a language model catch missed sales promises?

[Compare predictions](https://elenamoseyko.github.io/Leadthread-AI/#compare) · [Call review](https://elenamoseyko.github.io/Leadthread-AI/) · [Pilot plan](PILOT.md)

**Recommendation.** Keep people responsible for ambiguous contacts and outbound decisions. Try the updated rules as a review aid. Evaluate any second model behind the scenes before allowing its suggestions into a rep’s queue.

## What was tested

The [synthetic set](docs/evaluation.json) contains 120 turns from 20 fictional accounts and 101 labeled action–topic pairs. The first 60 examples informed the rules. A further 30 exposed additional errors and also became development data. The last 30 turns, from five other accounts, were written after fixing the prompt and rules. They are the default **Challenge** sample in the demo. No one independently adjudicated the labels. These examples test a narrow English vocabulary, with no evidence of performance on real calls.

Each extractor receives one statement at a time. The model sees the prompt, output constraints and statement text. Account, speaker role, group, example ID and expected labels stay outside the prompt. Both methods map promises to action and topic. A promise to deliver a quote maps to `send:pricing`, for example. The six actions are send, review, sign, prepare, schedule and confirm. The 16 topics appear in [the comparison script](tools/compare.py). Unrecognized outputs from the rules count as extras.

The comparison scores each action–topic pair in the same turn once. A mismatched pair creates a miss and an extra. Duplicate predictions cannot claim the same match twice. The rules collapse duplicate action–topic codes within a turn. The model is instructed to return each distinct promise once. Extra model repetitions count against precision. A turn with no promises contributes only its false positives. No true negatives enter these metrics.

- Precision = matches divided by predictions.
- Recall = matches divided by reference commitments.
- F1 = twice the matches divided by predictions plus reference commitments.
- A zero denominator displays a dash.

Deadline interpretation, contact resolution, evidence of fulfillment and follow-up status are separate checks on [eight editable scenarios](tests/eval_dataset.json). A correct extraction alone never authorizes an action.

## Results on the 30 challenge turns

| Method | Matches | Extra | Missed | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Original rules](docs/original-rules.json) | 15 | 2 | 10 | 88.2% | 60.0% | 71.4% |
| [Updated rules](docs/grammar.json) | 21 | 1 | 4 | 95.5% | 84.0% | 89.4% |
| [Qwen 1.5B replay](docs/qwen-run.json) | 14 | 26 | 11 | 35.0% | 56.0% | 43.1% |

Qwen recovered the offer to review a proposal (T95) and the promise to deliver slides (T102). The rules missed both. The model also missed an agreement to sign a DPA (T113) and an offer to send a roadmap (T120). On T96, the rules treated an uncertain pricing statement as a firm offer. The model correctly returned no action.

The 26 extra predictions count action–topic mismatches and unwarranted actions. No emails were sent. This one small quantized model, prompt and constrained decoder cannot establish which approach works best in general. A larger pilot should compare reviewers with and without suggestions, include ambiguous negatives and record both missed commitments and review time.

## Reproduce the results

Use Python 3.10+ from the repository root. The default command scores the original predictions, the current extractor and the recorded model outputs. It uses only the Python standard library.

```bash
python -m tools.compare
python -m unittest discover -s tests
npm test
```

The archived baseline uses the parser and vocabulary at [93a4005](https://github.com/elenamoseyko/Leadthread-AI/tree/93a4005a66098b532673ca3980c31471cc030cf1) with the same action aliases as the current rules. The browser recomputes the current rules. A fingerprint check prevents mixing the wrong evaluation inputs and replay.

### Optional local model run

The recorded run used Python 3.12 and [llama-cpp-python](https://llama-cpp-python.readthedocs.io/) on CPU with six threads. The [model weights](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9) are an optional download of about 1.12 GB. Keep them outside this repository. In a virtual environment, run the following commands from the project root.

```bash
python -m pip install --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu -r requirements-llm.txt
curl -fL "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q4_k_m.gguf" -o ../leadthread-qwen.gguf
python -m tools.compare --model ../leadthread-qwen.gguf --output ../leadthread-replay.json
python -m tools.compare --model ../leadthread-qwen.gguf --text "I'll get you the slide deck tomorrow."
```

Use a new output path for each run. The runner checks the weights against the SHA-256 in the recorded run. It uses ChatML, temperature 0, seed 17, a 1,536-token context and at most 96 output tokens per turn. The saved run includes the exact prompt, constrained grammar, raw predictions, token counts and local generation times. Inference speed depends on hardware, prompt caching and run order. Use synthetic text only.

The demo sends no text to a model service. Reruns write separate output and do not alter the public replay, account state or CRM. The [ROI calculator](https://elenamoseyko.github.io/Leadthread-AI/#roi) prices hypothetical hosted usage for whole calls. Its example rates and times are editable assumptions.

