# Long requests and response space — 1.5.0

Text compilation requests **16,384 context tokens** from Ollama even without
long guides. Maximum output stays 1,200 tokens. Internal instructions, references
and direction may occupy much of the context: an interrupted response does not
prove refusal to describe a requested movement. Requests and notes are never
shortened. This is a per-call option, not a global setting or model change.
No downloads or automatic retries.

Where token counts prove context exhaustion, diagnostics distinguish it from
the response limit. Missing counts cannot establish exhaustion. Incomplete
responses never become partial proposals. Actual capacity still depends on
the configured model/service.

Continuous travel from feet to face can use one Direction block: initial
framing, path along the body, arrival and stop in the notes; pose and action in
the request. No additional Shot is needed. When notes define the whole path,
leave standard movement unspecified and do not select a fixed camera. Truck
right followed by truck left requests a reversal; the correct direction depends
on shot geometry, not anatomical direction alone.

Notes are translated in the same call and inserted by the program. Review the
translation and verify actual results in the external H3 workflow.

Italiano: [SPAZIO DI RISPOSTA](CONTESTO-TESTO-IT.md).
