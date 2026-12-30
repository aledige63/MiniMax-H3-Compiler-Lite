# Using Stage exports with Compiler

**Local addition, 11 December 2026:** **Import from Stage** reads v1 ZIP packages with preview, Subject mappings and a review before saving. See [Stage import](IMPORTAZIONE-STAGE-EN.md). Under testing, not included in public release 1.5.0; the manual workflow below remains available.

Available in Compiler **1.1.0** with output from **Stage 0.9.0** and later
versions retaining this format. [Italiano](STAGE-IT.md).
Stage: https://github.com/aledige63/Stage/releases/tag/v0.9.0.

From release 1.1.1: guide prompts accept up to **10,000 characters**.
This is a Compiler limit, not a MiniMax requirement; the schema and live counter
read the shared options. The published 1.1.0 release keeps its original limit.

1. Export the MP4 and **Prompt for MiniMax Compiler** (`_compiler.txt`) in Stage.
2. Define the final Subjects and their Pictures in Compiler. For a vehicle sheet
   containing multiple views, select **Object sheet · multiple views**.
3. Add the MP4 under Video, choose **Camera + Subject guide** for combined motion
   and enable the guide. Use **Camera-only guide** when Subject placement/motion
   should not be transferred.
4. Map each figure separately: for example `the red mannequin` to the person
   and `the white box` to the vehicle. Use the actual Subject/Video numbers in
   the cut; they do not need to be 1 and 2.
5. Paste only the `_compiler.txt` narrative into **Guide prompt · English**, up
   to 10,000 characters from version 1.1.1. Do not paste the sections from
   the Ref2VA example.
6. Confirm description, role, duration, mappings and H3 connection. Set a matching
   cut duration. Each active Video must be 2–15 s; all active Videos total at
   most 15 s.
7. Leave the Direction menu’s camera movement unspecified when the Video guides
   it. Write the narrative request, compile and review the proposal.
8. Connect Pictures and MP4 to the matching slots in the external MiniMax H3
   workflow and use Compiler’s complete six-section prompt.

Subject Pictures provide appearance and identity. The mapped guide proxy
provides placement, orientation, trajectory and timing. The Subject replaces
the proxy rather than adding its shape as a separate object. Figure descriptions,
colours or shapes must distinguish the mappings.
A third Picture can define an **Environment** Subject. It needs no Video mapping
when the guide does not contain a separate figure for that environment.

Guide text stays verbatim and appears once. Its declared opening governs mapped
Subject presence, placement and timing. Faithful summaries and additional
environments remain available. Duplicate-opening checks target direct actions
about mapped Subjects, without repairs or automatic retries. The model may ask
a question when the request conflicts with the guide.
Review H3 fidelity and trajectories: prompts are not certified geometry constraints.

Compiler archives the MP4 for review but does not send it to the chat model,
or run H3. Import from Stage reads ZIP packages with explicit preview and mappings, or the autonomous description when present. Uploads and menu
changes do not run inference. Saved versions stay intact; a fresh proposal
requires Compile/Recompile.

When active guides total more than 2,500 characters, Compiler requests 16,384
Ollama context tokens instead of 8,192 without increasing the response budget:
the program assembles the verbatim guide rather than regenerating it. The
selected model's capacity and any downstream H3 workflow limits are separate;
this does not promise unlimited prompts. The
[official Ref2VA guide](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/docs/VIDEO_PROMPT_WRITING_GUIDE_ref_en.md)
describes prompt content and organization without the 2,500-character constraint
previously imposed by Compiler.

After replacing a Video, review every figure name in its mapping. Guide text
does not rename mapping labels automatically. Use consistent names such as
`blue vehicle blockout` without changing the final Subject.
