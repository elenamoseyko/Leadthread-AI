# LeadThread AI project background

**Agents for Business** · [Interactive demo](https://elenamoseyko.github.io/Leadthread-AI/) · [Implementation](ARCHITECTURE.md)

LeadThread began as a course project about coordinating five agent roles around a single business decision. The seller promised two deliverables. One was recorded in a follow-up email. The reviewer needs to decide what to do about the other one.

The [original brief](PROJECT_SPEC.md) describes the target workflow and course concepts. The current implementation uses deterministic Python modules, shared workflow state and a local tool layer. ADK and MCP informed the design. There is no Google ADK runtime, networked MCP server or model dependency for the sales workflow. The separate [LLM evaluation](EVALUATION.md) can optionally run a local model.

## Reproduce the review

1. Run `python run.py --preview`. Defer the identity decision and confirm the run stops.
2. Run `python run.py`. Select a candidate, inspect the citations and type `REJECT`. The local business records stay unchanged. Approving the email copy is an independent decision.
3. Open the browser demo. Remove the promises in the last two lines of the Aether call under **Edit inputs**. Reanalyze and check that no commitments remain.
4. Run `python -m unittest discover -s tests` and `npm test` to exercise the labeled examples and changed-input tests.

See the [evaluation plan](PILOT.md) for a proposed path from a synthetic demonstration to a controlled pilot.
