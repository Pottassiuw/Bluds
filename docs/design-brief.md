# Bluds design brief

## Gothic Engineering

Bluds should feel like a persistent team working in a gothic engineering workshop inside the owner's infrastructure. Amber task lights catch engraved metal, blackened steel and Victorian tailoring. Modern developer equipment anchors the setting. Deep crimson liquid behaves like ink or a seal. Compact, expressive characters add mystery and mischief. Dense operational views use familiar developer controls.

This brief revises the earlier branding draft's vinyl-toy characters, prohibition on blood imagery and landing-page WebAssembly assumption. It carries forward terminal sprites, warm lighting, role silhouettes, red/black/white identity and restrained application chrome. The [roadmap](roadmap.md) records current capabilities.

Study Castlevania for atmosphere and tailored silhouettes, Blasphemous for limited color and engraving, Bloodborne for the scale of gothic environments, Hades for dimensional illustration, Hollow Knight for silhouette economy and Persona 5 for decisive motion. Design original costumes, faces, symbols, poses and compositions. Use abstract crimson fluid and ink. Keep gore, graphic injury and disturbing imagery out of the visual language.

### Visual intensity

| Surface | Guideline |
|---|---:|
| Landing page | 100% |
| Onboarding | 85% |
| Startup experience | 80% |
| Bot customization | 75% |
| Workshop Home | 55% |
| Workflow canvas | 40% |
| Chat | 25% |
| Issue management | 20% |
| Code review | 10% |
| Terminal and logs | 5% |

For operational views use roughly 70% modern developer tooling, 20% gothic atmosphere and 10% expressive motion. These are art-direction cues. Give code, evidence and controls quiet backgrounds, clear hierarchy and readable type. Avoid decorative borders around every region, constant red backgrounds, glass panels, neon glows, generic gradients, repetitive card grids, fantasy lettering in controls and fake terminal output. See the [design system](design/system.md).

## Character system

**Vesper** is the proposed brand mascot. Vesper belongs to the Hood family and appears in branding, onboarding, documentation, marketing and selected empty states. Use a deep burgundy hood, featureless dark face, two amber eyes, gothic black overcoat with crimson lining, short asymmetric cape, high collar, antique clasp, small boots and oversized sleeves. Add fine gold embroidery and an original droplet emblem. Vesper has no Bot identity, access or place in the operational Crew. Validate the name and silhouette before production.

The **Hood** is the initial operational base anatomy. Keep Robot and Drop as possible future cosmetic families. Give the first four Roles distinct silhouettes with neutral-pose, monochrome and small-icon checks.

| Role | Proposed identity fill | Silhouette |
|---|---|---|
| Orchestrator | Crimson `#FF4D4D` | Headset, high-collared elegant coat |
| Implementer | Orange `#FF8A3D` | Broad artisan apron and a wrench |
| Reviewer | Amber `#FFC145` | Round glasses and scholar clothing |
| Bug Investigator | Magenta `#F0569A` | Lantern and short detective cape |

Owner customization includes body color, clothing, eyes, accessories and appearance, with previews in both client representations. User-selected cosmetics do not alter the Bot ID, permissions, provider or runtime state. Use stable names and shapes where customization makes colors similar.

### Three representations

- **CLI and TUI.** Native 16×16 for lists and 32×32 for previews, two stacked pixels per terminal cell (16×8 or 32×16 cells, respectively). Use at most eight flat colors plus transparency, a one-pixel dark outline, and no blur, gradients, glow or antialiasing. Keep silhouettes readable on black and white backgrounds and export PNGs at real size with enlarged previews. Use text when the terminal lacks half-block glyphs or colors. Always keep the name and state in text.
- **Desktop.** Scalable hand-crafted 2.5D with matte materials, two or three cel-shading levels, clean contours, stylized fabric folds, subtle ambient occlusion and restrained directional light. Keep compact proportions and discreet poses. A raised hand uses an elbow bend and a credible arm length inside the same rig. Compare silhouette and reach at small sizes. Avoid plastic, clay, glossy reflections, photorealism and simulated fabric.
- **Marketing.** Higher-detail 2.5D using the same anatomy, face, proportions and recognizable role shapes. Use engraved detail and stronger lighting where composition can support it. Package assets on the client side. Evaluate vectors, raster layers or frame sequences after content and performance tests.

### Seven presentation states

| State | Text and icon cue | Character cue |
|---|---|---|
| Idle | “Idle”, resting dot | Relaxed pose |
| Working | “Working”, tool icon and task | Typing, reading, thinking or reviewing |
| Waiting for you | “Waiting for you”, raised-hand icon and due action | Short bent-arm gesture |
| Waiting | “Waiting”, clock and reason | Settled pose near a clock or tool |
| Done | “Done”, checkmark and result | Brief satisfied gesture |
| Failed | “Failed”, error icon and next step | Puzzled slump |
| Offline | “Offline”, disconnected icon and last seen where known | Dimmed, seated or asleep |

These labels project operational evidence. Approval due gets priority, then current activity and the selected result, with counts for simultaneous Runs. Offline needs a confirmed availability signal. Stale client snapshots have a separate connection notice. Thinking, reading and reviewing are variations of Working. The runtime Task and Run states follow [ADR 0009](adr/0009-durable-task-and-run-recovery.md). Provide static versions for every state and use two to six frames for short terminal poses where animated sprites are appropriate.

## Exploration and handoff

Prototype with an explicit fixture for each wait reason and with a disconnected client. Compare composition, layout, spacing, hierarchy, label clarity and type at the intended sizes. Record visual review alongside measured checks.

1. In Claude Design, explore two treatments of the selected Hood anatomy, Vesper, the droplet mark and original gothic wordmark, plus one-color and 16-pixel mark studies. Record the chosen composition, anatomy and light/dark silhouettes in versioned exports. Claude Design now works inside Claude and its artifact workflow. Anthropic documents no design version history, so save milestone exports with the brief and provenance. [Claude Design help](https://support.claude.com/en/articles/14604416-get-started-with-claude-design)
2. Prototype the landing hero at 1440 and 390 CSS pixels, then Workshop, Compact, chat with plan or approval, Task evidence, accounts, Bot customization and canvas Edit/Observe. Use authored fixtures showing real state relationships and mark planned surfaces. Prototype TUI Home, chat/approval and onboarding at 120×36 and 80×24. CLI prototypes use monospace cells, text and box drawing. Direct commands stay readable over SSH and provide machine-readable audit output under [ADR 0010](adr/0010-cli-audit-trail.md).
3. Use Impeccable's Operate guidance for desktop and TUI, Experience for Workshop and Persuade for landing. The documentation pass applied its emphasis on alignment, spacing, readable type, responsive hierarchy, explicit interaction states and removal of generic decoration. In a visual pass use `critique` for hierarchy and interaction clarity and `audit` for theming, responsiveness, accessibility and performance. Review at shipped sizes in both density modes. Treat a detector finding as a review prompt and judge it against this brief. [Impeccable documentation](https://impeccable.style/docs/)
4. After concept review, commission final art and icons. Deliver editable sources and exports, role sheets, original symbol and wordmark, one-color lockup, app icon/favicons, clean contours at small sizes, and icons on a 24-unit grid for work objects and states. Provide motion timing, static fallbacks, palette roles, asset licenses and fixture scenarios. Use Codex in a later implementation task to build from this handoff and verify native accessibility, keyboard operation and measured budgets. Keep the product specs and this brief as the reference for intended behavior.

Before approving a visual exploration, confirm the four roles are distinguishable at 16×16 in grayscale, the character reads consistently across all representations, and a returning owner can find who needs attention in a two-second unprompted scan. The [acceptance criteria](design/system.md#acceptance-and-performance) apply to production.
